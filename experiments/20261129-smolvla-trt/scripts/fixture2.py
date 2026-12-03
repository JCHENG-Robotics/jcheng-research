"""Second fixture (different frame, shorter instruction) + fp16-mixed eager reference."""
import json
import os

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

WORK = os.path.expanduser("~/smolvla-trt")
ROOT = os.path.expanduser(
    "~/Areas/robotics-lab/piper_datasets/training/piper_20261129_085556_train_20261129_094353"
)


class FullPolicy(torch.nn.Module):
    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, image0, image1, image2, lang_tokens, lang_masks, state, noise):
        return self.model.sample_actions(
            [image0, image1, image2],
            [torch.ones((image0.shape[0],), dtype=torch.bool, device=image0.device)] * 3,
            lang_tokens, lang_masks, state, noise=noise,
        )


def main():
    torch.manual_seed(7)
    policy = SmolVLAPolicy.from_pretrained("lerobot/smolvla_base")
    policy.eval()
    m = policy.model
    for p in m.parameters():
        if p.dtype == torch.bfloat16:
            p.data = p.data.half()
    for b in m.buffers():
        if b.dtype == torch.bfloat16:
            b.data = b.data.half()
    cfg = policy.config

    ds = LeRobotDataset(repo_id=None, root=ROOT)
    item = ds[500]
    st = json.load(open(os.path.join(ROOT, "meta", "stats.json")))
    n = cfg.input_features["observation.state"].shape[0]
    t32 = lambda v: torch.tensor(v, dtype=torch.float32)  # noqa: E731
    stats = {
        "observation.state": {"mean": t32(st["observation.state"]["mean"][:n]),
                              "std": t32(st["observation.state"]["std"][:n])},
        "action": {"mean": t32(st["action"]["mean"][:n]), "std": t32(st["action"]["std"][:n])},
    }
    pre, _ = make_smolvla_pre_post_processors(cfg, stats)
    raw = {
        "observation.state": item["observation.state"][:n],
        "observation.images.camera1": item["observation.images.top"],
        "observation.images.camera2": item["observation.images.left_wrist"],
        "observation.images.camera3": item["observation.images.top"],
        "task": "整理",
    }
    batch = pre(raw)
    images, _ = policy.prepare_images(batch)
    state = policy.prepare_state(batch)
    lang_tokens = batch[OBS_LANGUAGE_TOKENS]
    lang_masks = batch[OBS_LANGUAGE_ATTENTION_MASK]
    images = [t.half() for t in images]
    noise = torch.randn(1, cfg.chunk_size, cfg.max_action_dim, device=state.device)

    with torch.inference_mode():
        ref = FullPolicy(m).eval()(
            images[0], images[1], images[2], lang_tokens, lang_masks, state, noise
        ).clone()
    print("ref2", tuple(ref.shape), ref.dtype, "absmax", float(ref.abs().max()),
          "lang_mask_sum", int(lang_masks.sum()))
    torch.save(ref.cpu(), os.path.join(WORK, "onnx", "ref2_fp16.pt"))
    torch.save(
        {
            "images": images, "lang_tokens": lang_tokens, "lang_masks": lang_masks,
            "state": state, "noise": noise, "eager_actions": ref,
        },
        os.path.join(WORK, "fixtures", "fixture2.pt"),
    )
    print("saved fixture2")


if __name__ == "__main__":
    main()
