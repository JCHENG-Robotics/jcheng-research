# PyRUA-PiPER-X · 桌面彩色木块抓取与叠放

**2026-12-22 · Frozen case study · Physical demonstration**

“把绿色木块放到红色木块上。” 这条指令中，绿色是要移动的木块，红色是支撑物。现场视频中，PiPER X 右臂夹起绿块，将其放到红块上，松爪并退出。蓝块留在一旁。

The archived clip shows a green cube placed on a red cube. The camera view establishes the visible outcome. It cannot identify the instruction source or establish a success rate.

| Stage | Project implementation | Evidence boundary |
|---|---|---|
| Select | PyRUA-Coder selection and local color-order checks in live/stack_nl.py | The proposed top and bottom colors are separate from execution. |
| Observe | Two D435i views of 30 mm cubes | A missing post-placement view can prevent verification. |
| Act | Operator-triggered right-arm pick and placement | Only the physical action is visible in the supplied clip. |
| Check | Compare post-action observations with the requested colors and geometry | Preserve success, failure and uncertainty separately. |

[Review protocol](design.md) · [Video timeline and findings](result.md) · [Six verifier records](data/verdicts.csv) · [Dependency revisions](logs/revisions.txt)

This retrospective entry documents a standalone prototype. It adds no robot runtime, control endpoint or deployment to the ecosystem. The original recording and project snapshot are retained privately.
