#!/usr/bin/env python3
"""多镜头段落规划器（模式 C：分镜短片）。

给一支 15 秒、含多个镜头段落的短视频规划时间轴：
每段景别必须变化，段落边界落在整帧上，台词段自动留出说话时长。

与 generate_timeline.py 的分工：
  generate_timeline.py       → 单条图生视频的眨眼/微动时间点（模式 A/B）
  generate_storyboard_plan.py → 一支短片的镜头段落划分（模式 C）

示例：
  # 5 段，15 秒，24fps
  python generate_storyboard_plan.py --duration 15 --shots 5

  # 4 段，12 秒，并指定景别顺序
  python generate_storyboard_plan.py --duration 12 --shots 4 \
      --shots-order "中景,近景,特写,全景"

  # 输出 JSON（便于脚本消费）
  python generate_storyboard_plan.py --duration 15 --shots 5 --json
"""

from __future__ import annotations

import argparse
import json
import random

# 相邻段落景别不能相同：默认顺序按"建立→推进→强调→收束"排列
DEFAULT_ORDER = ["中景", "近景", "特写", "近景", "全景"]

# 每段的画面内容引导语（Agent 需在此基础上写具体动作，不是照抄）
BEAT_HINTS = {
    "中景": "建立环境与人物处境",
    "近景": "推进动作，交代关键事件",
    "特写": "强调情绪与生理细节",
    "全景": "拉开空间，收束并留钩",
}


def frame_align(t: float, fps: int) -> int:
    """把秒数对齐到整帧。"""
    return int(round(t * fps))


def plan_shots(duration: float, shots: int, fps: int, rng: random.Random):
    """把总时长切成 shots 段，边界落在整帧，段长不完全均等（避免节拍器感）。"""
    total_frames = frame_align(duration, fps)

    # 先按"中间段略短、首尾略长"分配权重，再随机扰动，避免机械均分
    weights = []
    for i in range(shots):
        if i == 0 or i == shots - 1:
            w = 1.15
        else:
            w = 1.0
        weights.append(w * rng.uniform(0.85, 1.15))

    # 台词段需要更多时间说话（15 秒约 30–50 字，念白约 2.5–3.5 秒）
    # 规划器不预判台词位置，Agent 用 --dialogue-shot 指定哪一段有台词
    total_w = sum(weights)
    raw = [total_frames * w / total_w for w in weights]

    frames = [int(round(x)) for x in raw]
    # 修正取整误差，保证总和精确
    diff = total_frames - sum(frames)
    frames[-1] += diff

    # 兜底：任何一段不得短于 1.5 秒（模型执行不了过短的段落）
    min_frames = int(1.5 * fps)
    while min(frames) < min_frames and shots > 1:
        longest = frames.index(max(frames))
        donor = frames.index(min(frames))
        if frames[donor] - 1 < min_frames:
            break
        frames[longest] -= 1
        frames[donor] += 1

    out = []
    start = 0
    for i, n in enumerate(frames):
        end = start + n
        out.append((start / fps, end / fps, start, end))
        start = end
    return out, total_frames


def main() -> None:
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--duration", type=float, default=15.0, help="总时长（秒），默认 15")
    p.add_argument("--shots", type=int, default=5, help="镜头段落数，默认 5")
    p.add_argument("--fps", type=int, default=24, help="帧率，默认 24")
    p.add_argument("--shots-order", default=None,
                   help="逗号分隔的景别顺序，如 中景,近景,特写,全景")
    p.add_argument("--dialogue-shot", type=int, default=None,
                   help="第几段有台词（从 1 开始），该段会被提示留出说话时长")
    p.add_argument("--seed", type=int, default=None, help="随机种子（可复现）")
    p.add_argument("--json", action="store_true", help="输出 JSON")
    args = p.parse_args()

    rng = random.Random(args.seed)
    shots = max(1, args.shots)

    if args.shots_order:
        order = [s.strip() for s in args.shots_order.split(",") if s.strip()]
        if len(order) < shots:
            order += (DEFAULT_ORDER * shots)[: shots - len(order)]
        order = order[:shots]
    else:
        order = (DEFAULT_ORDER * shots)[:shots]

    segs, total_frames = plan_shots(args.duration, shots, args.fps, rng)

    if args.json:
        print(json.dumps({
            "duration": args.duration,
            "fps": args.fps,
            "totalFrames": total_frames,
            "shots": [
                {
                    "index": i + 1,
                    "startSec": round(s, 2),
                    "endSec": round(e, 2),
                    "startFrame": sf,
                    "endFrame": ef,
                    "shotSize": order[i],
                    "beat": BEAT_HINTS.get(order[i], ""),
                    "hasDialogue": args.dialogue_shot == i + 1,
                }
                for i, (s, e, sf, ef) in enumerate(segs)
            ],
        }, ensure_ascii=False, indent=2))
        return

    print(f"时长：{args.duration:.2f} 秒 | 帧率：{args.fps} fps | 总帧数：{total_frames} 帧 | 段落数：{shots}")
    print()
    for i, (s, e, sf, ef) in enumerate(segs):
        mark = "  ← 有台词" if args.dialogue_shot == i + 1 else ""
        print(f"### [{s:05.2f}-{e:05.2f}s] 第 {sf}–{ef} 帧 | {order[i]}{mark}")
        print(f"    画面任务：{BEAT_HINTS.get(order[i], '按弧线推进')}")
        if args.dialogue_shot == i + 1:
            print("    台词要求：在这段内某一刻写明「他/她[语气]说：\"逐字台词\"，嘴部清晰可见」；")
            print("              台词只写一次，【声音】段不重复抄；15 秒内总台词约 30–50 字。")
        print()
    print("--- 写后自检 ---")
    print("相邻段景别是否有变化：是 / 否")
    print("每段是否只有一到两个动作：")
    print("台词是否只写在说话那一刻、且【声音】段未重复：")
    print("段首是否承接上一段结束时的状态：")
    print("收尾是否写清镜头怎么动、最后停在什么画面（不用「切空镜」）：")
    print("参考图清单是否留在正文之外（走 --ref res:<id>）：是 / 否")


if __name__ == "__main__":
    main()
