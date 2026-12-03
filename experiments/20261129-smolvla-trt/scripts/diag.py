"""Diagnostics for SmolVLA export: dtypes, sequence lengths, KV-cache layout, timings, fixtures."""
import json
import os
import statistics
import time

os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_HUB_OFFLINE", "1")

import torch  # noqa: E402
from lerobot.datasets.lerobot_dataset import LeRobotDataset  # noqa: E402
from lerobot.policies.smolvla import SmolVLAPolicy  # noqa: E402
from lerobot.policies.smolvla.processor_smolvla import (  # noqa: E402
    make_smolvla_pre_post_processors,
)
from lerobot.utils.constants import (  # noqa: E402
    OBS_LANGUAGE_ATTENTION_MASK,
    OBS_LANGUAGE_TOKENS,
)

OUT = os.path.expanduser("~/smolvla-trt/fixtures")
os.makedirs(OUT, exist_ok=True)
ROOT = os.path.expanduser(
    "~/Areas/robotics-lab/piper_datasets/training/piper_20261129_085556_train_20261129_094353"
)


def sync_time(fn, n=3):
    ts = []
    for _ in range(n):
        torch.cuda.synchronize()
        t = time.perf_counter()
        out = fn()
        torch.cuda.synchronize()
        ts.append((time.perf_counter() - t) * 1000)
    return out, ts


def main():
    torch.manual_seed(0)
    policy = SmolVLAPolicy.from_pretrained("lerobot/smolvla_base")
    policy.eval()
    m = policy.model
    cfg = policy.config
    print("policy device", next(m.parameters()).device)
    if next(m.parameters()).device.type != "cuda":
        policy.to("cuda")

    dtypes = sorted({str(p.dtype) for p in m.parameters()})
    devices = sorted({str(p.device) for p in m.parameters()})
    print("param dtypes", dtypes, "devices", devices)
    for key in (
        "num_steps",
        "chunk_size",
        "max_state_dim",
        "max_action_dim",
        "tokenizer_max_length",
        "prefix_length",
        "attention_mode",
        "num_vlm_layers",
        "num_expert_layers",
        "self_attn_every_n_layers",
        "expert_width_multiplier",
        "use_cache",
        "add_image_special_tokens",
        "empty_cameras",
        "resize_imgs_with_padding",
        "vlm_model_name",
    ):
        print("cfg", key, getattr(cfg, key))
    print("n_image_features", len(cfg.image_features), list(cfg.image_features))
    print("n_action_feature", tuple(cfg.action_feature.shape))

    ds = LeRobotDataset(repo_id=None, root=ROOT)
    item = ds[100]
    st = json.load(open(os.path.join(ROOT, "meta", "stats.json")))
    n = cfg.input_features["observation.state"].shape[0]
    t32 = lambda v: torch.tensor(v, dtype=torch.float32)  # noqa: E731
    stats = {
        "observation.state": {
            "mean": t32(st["observation.state"]["mean"][:n]),
            "std": t32(st["observation.state"]["std"][:n]),
        },
        "action": {
            "mean": t32(st["action"]["mean"][:n]),
            "std": t32(st["action"]["std"][:n]),
        },
    }
    pre, post = make_smolvla_pre_post_processors(cfg, stats)
    raw = {
        "observation.state": item["observation.state"][:n],
        "observation.images.camera1": item["observation.images.top"],
        "observation.images.camera2": item["observation.images.left_wrist"],
        "observation.images.camera3": item["observation.images.top"],
        "task": item["task"],
    }
    batch = pre(raw)
    print(
        "batch keys",
        {
            k: (tuple(v.shape), str(v.dtype)) if hasattr(v, "shape") else type(v).__name__
            for k, v in batch.items()
        },
    )

    images, img_masks = policy.prepare_images(batch)
    state = policy.prepare_state(batch)
    lang_tokens = batch[OBS_LANGUAGE_TOKENS]
    lang_masks = batch[OBS_LANGUAGE_ATTENTION_MASK]
    print("images", [(tuple(i.shape), str(i.dtype)) for i in images])
    print("img_masks", [(tuple(i.shape), str(i.dtype)) for i in img_masks])
    print("lang", tuple(lang_tokens.shape), str(lang_tokens.dtype),
          "mask", tuple(lang_masks.shape), str(lang_masks.dtype), "sum", int(lang_masks.sum()))
    print("state", tuple(state.shape), str(state.dtype))

    with torch.no_grad():
        prefix_embs, prefix_pad, prefix_att = m.embed_prefix(
            images, img_masks, lang_tokens, lang_masks, state=state
        )
        print("prefix_embs", tuple(prefix_embs.shape), str(prefix_embs.dtype))
        print("prefix_pad", tuple(prefix_pad.shape), "sum", int(prefix_pad.sum()))
        print("prefix_att", tuple(prefix_att.shape), "sum", int(prefix_att.sum()))

        # prefix prefill exactly like sample_actions
        from lerobot.policies.smolvla.modeling_smolvla import make_att_2d_masks

        p2d = make_att_2d_masks(prefix_pad, prefix_att)
        pos = torch.cumsum(prefix_pad, dim=1) - 1
        _, pref_ms = sync_time(
            lambda: m.vlm_with_expert.forward(
                attention_mask=p2d,
                position_ids=pos,
                past_key_values=None,
                inputs_embeds=[prefix_embs, None],
                use_cache=True,
            )
        )
        print("prefix forward ms", [round(x, 2) for x in pref_ms])
        _, past = m.vlm_with_expert.forward(
            attention_mask=p2d, position_ids=pos, past_key_values=None,
            inputs_embeds=[prefix_embs, None], use_cache=True,
        )
        print("cache layers", len(past.layers), "layer0 keys", tuple(past.layers[0].keys.shape),
              str(past.layers[0].keys.dtype), "values", tuple(past.layers[0].values.shape))
        print("cache layer seq lens", {len({l.get_seq_length() for l in past.layers})})
        print("cache layer key shapes distinct", len({tuple(l.keys.shape) for l in past.layers}))

        noise = torch.randn(1, cfg.chunk_size, cfg.max_action_dim, device=state.device)
        # eager single denoise step at t=1.0
        v, step_ms = sync_time(
            lambda: m.denoise_step(
                prefix_pad_masks=prefix_pad,
                past_key_values=past,
                x_t=noise,
                timestep=torch.ones(1, device=state.device),
            )
        )
        print("denoise_step out", tuple(v.shape), str(v.dtype), "ms", [round(x, 2) for x in step_ms])
        # NOTE: denoise_step mutates cache via crop; cache still valid for prefix length.

        acts, total_ms = sync_time(
            lambda: m.sample_actions(
                images, img_masks, lang_tokens, lang_masks, state, noise=noise
            ), n=3
        )
        print("sample_actions out", tuple(acts.shape), str(acts.dtype),
              "ms", [round(x, 2) for x in total_ms])
        print("acts absmax", float(acts.abs().max()), "finite", bool(torch.isfinite(acts).all()))

        torch.save(
            {
                "images": images,
                "img_masks": img_masks,
                "lang_tokens": lang_tokens,
                "lang_masks": lang_masks,
                "state": state,
                "noise": noise,
                "eager_actions": acts,
                "prefix_embs": prefix_embs,
                "prefix_pad_masks": prefix_pad,
                "prefix_att_masks": prefix_att,
                "cache_keys": [l.keys for l in past.layers],
                "cache_values": [l.values for l in past.layers],
                "config": {
                    "num_steps": cfg.num_steps,
                    "chunk_size": cfg.chunk_size,
                    "max_action_dim": cfg.max_action_dim,
                    "max_state_dim": cfg.max_state_dim,
                },
            },
            os.path.join(OUT, "fixture.pt"),
        )
        print("saved", os.path.join(OUT, "fixture.pt"))


if __name__ == "__main__":
    with torch.inference_mode():
        main()
