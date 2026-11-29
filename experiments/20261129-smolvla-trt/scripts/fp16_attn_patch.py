"""Export-time monkeypatch: keep SmolVLA attention/RoPE in fp16.

Enable with SMOLVLA_FP16_ATTN=1 and call apply() before the policy forward
(importing this module is not enough). Scoped to the export process, so the
root-owned lerobot install at /opt/jcheng/lerobot is left untouched.

What changes vs. lerobot 0.7.1:
  * SmolVLMWithExpertModel.eager_attention_forward: drop the explicit
    fp32 casts on q/k and on the QK^T scores; softmax runs in fp16 with
    finfo(fp16).min as the masked value.
  * module-level apply_rope: keep sin/cos in fp32 (trig on positions only),
    cast them to the tensor dtype and do the rotation in fp16.
  * SmolVLMVisionAttention.forward: replace the SDPA math fallback (fp32
    softmax + nan_to_num over 3x12x1024x1024) with an fp16 matmul/softmax
    path.

Untouched on purpose: LlamaRMSNorm stays fp32 (variance in fp32), and the
state/action projections + flow-matching arithmetic stay fp32.
"""
import os

import torch
from torch import nn

ENABLED = os.environ.get("SMOLVLA_FP16_ATTN", "0") == "1"


def _apply_rope_fp16(x, positions, max_wavelength=10_000):
    """Same math as lerobot's apply_rope, but the rotation runs in x.dtype."""
    d_half = x.shape[-1] // 2
    device = x.device
    dtype = x.dtype

    freq_exponents = (2.0 / x.shape[-1]) * torch.arange(d_half, dtype=torch.float32, device=device)
    timescale = max_wavelength**freq_exponents
    radians = positions[..., None].to(torch.float32) / timescale[None, None, :].to(torch.float32)
    radians = radians[..., None, :]

    sin = torch.sin(radians).to(dtype=dtype)
    cos = torch.cos(radians).to(dtype=dtype)

    x1, x2 = x.split(d_half, dim=-1)
    res = torch.empty_like(x)
    res[..., :d_half] = x1 * cos - x2 * sin
    res[..., d_half:] = x2 * cos + x1 * sin
    return res.to(dtype)


def _expert_attention_fp16(self, attention_mask, batch_size, head_dim, query_states, key_states, value_states):
    num_att_heads = self.num_attention_heads
    num_key_value_heads = self.num_key_value_heads
    num_key_value_groups = num_att_heads // num_key_value_heads
    sequence_length = key_states.shape[1]

    key_states = key_states[:, :, :, None, :].expand(
        batch_size, sequence_length, num_key_value_heads, num_key_value_groups, head_dim
    )
    key_states = key_states.reshape(
        batch_size, sequence_length, num_key_value_heads * num_key_value_groups, head_dim
    )
    value_states = value_states[:, :, :, None, :].expand(
        batch_size, sequence_length, num_key_value_heads, num_key_value_groups, head_dim
    )
    value_states = value_states.reshape(
        batch_size, sequence_length, num_key_value_heads * num_key_value_groups, head_dim
    )

    query_states = query_states.transpose(1, 2)
    key_states = key_states.transpose(1, 2)

    att_weights = torch.matmul(query_states, key_states.transpose(2, 3)) * (head_dim**-0.5)
    big_neg = torch.finfo(att_weights.dtype).min
    masked_att_weights = torch.where(attention_mask[:, None, :, :], att_weights, big_neg)
    probs = nn.functional.softmax(masked_att_weights, dim=-1)
    probs = probs.to(dtype=value_states.dtype)

    att_output = torch.matmul(probs, value_states.permute(0, 2, 1, 3))
    att_output = att_output.permute(0, 2, 1, 3)
    return att_output.reshape(batch_size, -1, num_key_value_heads * num_key_value_groups * head_dim)


def _vision_attention_fp16(self, hidden_states, attention_mask=None, **kwargs):
    """SmolVLMVisionAttention.forward without the SDPA math fp32 softmax."""
    input_shape = hidden_states.shape[:-1]
    hidden_shape = (*input_shape, -1, self.head_dim)
    queries = self.q_proj(hidden_states).view(hidden_shape).transpose(1, 2)
    keys = self.k_proj(hidden_states).view(hidden_shape).transpose(1, 2)
    values = self.v_proj(hidden_states).view(hidden_shape).transpose(1, 2)

    attn_weights = torch.matmul(queries, keys.transpose(-1, -2)) * self.scale
    if attention_mask is not None:
        if attention_mask.dtype == torch.bool:
            attn_weights = attn_weights.masked_fill(~attention_mask, torch.finfo(attn_weights.dtype).min)
        else:
            attn_weights = attn_weights + attention_mask
    attn_weights = nn.functional.softmax(attn_weights, dim=-1)

    attn_output = torch.matmul(attn_weights, values)
    attn_output = attn_output.transpose(1, 2).reshape(*input_shape, -1).contiguous()
    attn_output = self.out_proj(attn_output)
    return attn_output, None


# The five action/state heads are fp32 by design (flow-matching arithmetic).
# Everything else is bf16 in the checkpoint; the expert cross-attn k/v projections
# were rebuilt in fp32 after the bf16 VLM load, so their fp32 params hold bf16
# values -- casting them to fp16 is lossless and lets the expert attention run
# on fp16 tensor cores.
FP32_KEEP = ("state_proj.", "action_in_proj.", "action_out_proj.",
             "action_time_mlp_in.", "action_time_mlp_out.")


def cast_model_fp16(model):
    n = 0
    for name, p in model.named_parameters():
        if any(k in name for k in FP32_KEEP):
            continue
        if p.dtype in (torch.bfloat16, torch.float32):
            p.data = p.data.half()
            n += 1
    for b in model.buffers():
        if b.dtype == torch.bfloat16:
            b.data = b.data.half()
            n += 1
    return n


def apply():
    if not ENABLED:
        print("[fp16-attn] disabled (SMOLVLA_FP16_ATTN!=1)", flush=True)
        return False
    import lerobot.policies.smolvla.smolvlm_with_expert as se
    from transformers.models.smolvlm.modeling_smolvlm import SmolVLMVisionAttention

    se.apply_rope = _apply_rope_fp16
    se.SmolVLMWithExpertModel.eager_attention_forward = _expert_attention_fp16
    SmolVLMVisionAttention.forward = _vision_attention_fp16
    print("[fp16-attn] patched expert attention, RoPE, and vision attention", flush=True)
    return True
