#!/usr/bin/env python3
"""Generate frame-aligned, human-irregular performance timelines for realistic portrait I2V prompts.

Key principles from the Muse portrait realism methodology:
1. Every timestamp lands on an exact integer frame (frame / fps, formatted to 2 decimals).
2. Blink intervals are non-metronomic (varied gaps, never evenly spaced).
3. Mixes distinct blink archetypes: short blink, shallow slit blink, and slow lingering blink.
4. Enforces biomechanical lag chains: gaze -> head -> hair/accessories -> residual settle.
5. Ends mid-blink / in the tail of a blink so the clip feels cut from real footage.
"""

from __future__ import annotations

import argparse
import json
import random
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class FrameClock:
    fps: int
    total_frames: int

    def fmt(self, frame: int) -> str:
        clamped = max(0, min(self.total_frames, frame))
        return f"{clamped / self.fps:.2f}"


def pick_frame(rng: random.Random, lo: int, hi: int) -> int:
    if hi <= lo:
        return lo
    return rng.randint(lo, hi)


def dir_labels(direction: str) -> tuple[str, str]:
    dir_cn = {
        "left": "画面左侧",
        "right": "画面右侧",
        "subtle": "原朝向极微幅偏移",
    }[direction]
    gaze_cn = {
        "left": "画面左下方",
        "right": "画面右下方",
        "subtle": "镜头略偏下方",
    }[direction]
    return dir_cn, gaze_cn


def build_classic_9s_timeline(direction: str) -> Dict:
    """Proven 9.00s / 24fps rhythm derived from the reference real-footage cadence."""
    clock = FrameClock(fps=24, total_frames=216)
    dir_cn, gaze_cn = dir_labels(direction)

    segments = [
        {
            "range": f"{clock.fmt(0)}-{clock.fmt(37)} 秒",
            "title": "建立首帧姿态与极静微息",
            "events": [
                {"time": clock.fmt(0), "frame": 0, "type": "start", "detail": "从首帧静止姿态切入，眼睛睁在放松开度，表情平静，全程闭口"},
                {"time": clock.fmt(21), "frame": 21, "type": "micro_life", "detail": "边缘细碎散发极轻飘动，锁骨/领口随呼吸有极轻起伏，衣料光泽缓慢流动"},
            ],
        },
        {
            "range": f"{clock.fmt(37)}-{clock.fmt(62)} 秒",
            "title": f"眼神先移向{gaze_cn}并顺带短眨",
            "events": [
                {"time": clock.fmt(37), "frame": 37, "type": "gaze_move", "detail": f"眼珠先向{gaze_cn}移动，头部暂不动"},
                {"time": clock.fmt(39), "frame": 39, "type": "short_blink_start", "detail": "顺带一次短眨：上睑下落"},
                {"time": clock.fmt(40), "frame": 40, "type": "short_blink_closed", "detail": "两睑轻合，睫毛压成细线"},
                {"time": clock.fmt(44), "frame": 44, "type": "short_blink_open", "detail": f"回到自然开度，视线落稳在{gaze_cn}，到位后有极细微稳定调整，上睑比开场略低"},
            ],
        },
        {
            "range": f"{clock.fmt(62)}-{clock.fmt(100)} 秒",
            "title": f"头向{dir_cn}微转、下巴略收（含浅眨）",
            "events": [
                {"time": clock.fmt(62), "frame": 62, "type": "gaze_lead", "detail": f"眼神再向{gaze_cn}轻轻走一点"},
                {"time": clock.fmt(67), "frame": 67, "type": "head_follow", "detail": f"头部滞后 0.21 秒开始跟随，向{dir_cn}缓慢微转、下巴略收，起步柔和"},
                {"time": clock.fmt(73), "frame": 73, "type": "hair_lag", "detail": "脸侧发丝晚半拍（滞后 0.25 秒）滑动，可见配饰极轻一晃"},
                {"time": clock.fmt(86), "frame": 86, "type": "shallow_blink_start", "detail": "开始一次浅眨"},
                {"time": clock.fmt(88), "frame": 88, "type": "shallow_blink_min", "detail": "收到很窄的眼缝，瞳色仍能从缝里看见"},
                {"time": clock.fmt(94), "frame": 94, "type": "shallow_blink_open", "detail": "从低位逐步张开"},
                {"time": clock.fmt(96), "frame": 96, "type": "head_peak_stop", "detail": "头部减速停在最深微转处（转动角度极小，不超出首帧可见范围）"},
            ],
        },
        {
            "range": f"{clock.fmt(100)}-{clock.fmt(147)} 秒",
            "title": "在低垂视线里慢闭眼再重睁",
            "events": [
                {"time": clock.fmt(108), "frame": 108, "type": "residual_settle", "detail": "发梢与配饰的惯性余势滞后停稳"},
                {"time": clock.fmt(118), "frame": 118, "type": "slow_blink_start", "detail": "上睑逐步压低，开始慢闭眼"},
                {"time": clock.fmt(123), "frame": 123, "type": "slow_blink_closed", "detail": "两眼完全合上，两睑之间留有厚度暗边，睫毛合成细线，上睑褶皱展平"},
                {"time": clock.fmt(124), "frame": 124, "type": "breath_hold", "detail": "闭眼停顿中仅呼吸带动锁骨与领口极轻起伏，边缘散发缓慢飘动"},
                {"time": clock.fmt(129), "frame": 129, "type": "slow_blink_reopen_start", "detail": "上睑离开下睑，第一瞬先露出靠下的一小部分虹膜"},
                {"time": clock.fmt(133), "frame": 133, "type": "slow_blink_open", "detail": "睑缘继续上升到低垂的自然开度，上睑褶皱重新折起"},
            ],
        },
        {
            "range": f"{clock.fmt(147)}-{clock.fmt(189)} 秒",
            "title": "眼神先抬回镜头，头随后回到开场角度",
            "events": [
                {"time": clock.fmt(147), "frame": 147, "type": "gaze_return", "detail": "眼珠先从低垂方向抬起转向镜头，头还停在原处"},
                {"time": clock.fmt(151), "frame": 151, "type": "short_blink_start", "detail": "一次短眨：上睑下落"},
                {"time": clock.fmt(152), "frame": 152, "type": "short_blink_closed", "detail": "合闭，睫毛压成细线"},
                {"time": clock.fmt(153), "frame": 153, "type": "head_return_start", "detail": "头部开始跟随转回，下巴回到原来的高度，起步柔和"},
                {"time": clock.fmt(157), "frame": 157, "type": "short_blink_open", "detail": "回到原开度，睁开时眼神已经回到镜头"},
                {"time": clock.fmt(160), "frame": 160, "type": "hair_return_lag", "detail": "脸前的长发和耳环晚半拍回摆"},
                {"time": "7.67", "frame": 184, "type": "head_return_stop", "detail": "头部停住，脸回到与首帧基本相同的角度和位置"},
            ],
        },
        {
            "range": f"{clock.fmt(189)}-{clock.fmt(216)} 秒",
            "title": "侧眼看着镜头（回到开场姿态）",
            "events": [
                {"time": clock.fmt(194), "frame": 194, "type": "final_settle", "detail": "发梢和耳环的余势停稳"},
                {"time": clock.fmt(198), "frame": 198, "type": "breath_only", "detail": "只有呼吸和一侧散发的极缓飘动"},
                {"time": clock.fmt(213), "frame": 213, "type": "cut_blink_start", "detail": "上睑再次下落"},
                {"time": clock.fmt(214), "frame": 214, "type": "cut_blink_closed", "detail": "合闭，睫毛压成细线"},
                {"time": clock.fmt(216), "frame": 216, "type": "end_cut", "detail": "在这次眨眼回升的途中准时结束，留出真实实拍片段的未完感"},
            ],
        },
    ]

    blink_frames = [39, 86, 118, 151, 213]
    blink_gaps = [round((blink_frames[i] - blink_frames[i - 1]) / 24, 2) for i in range(1, len(blink_frames))]

    return {
        "preset": "classic9s",
        "duration_sec": 9.0,
        "fps": 24,
        "total_frames": 216,
        "direction": direction,
        "turn_peak_time": clock.fmt(100),
        "return_home_time": "7.67",
        "blink_start_times": [clock.fmt(f) for f in blink_frames],
        "blink_intervals_sec": blink_gaps,
        "segments": segments,
    }


def build_short_timeline(duration: float, fps: int, direction: str, rng: random.Random, seed: int | None) -> Dict:
    """Compact 4-segment frame-aligned timeline for short clips (3.5s–6.9s, e.g., 5.0s)."""
    total_frames = round(duration * fps)
    clock = FrameClock(fps=fps, total_frames=total_frames)
    dir_cn, gaze_cn = dir_labels(direction)

    def at(frac: float, jitter_frac: float = 0.018) -> int:
        lo = max(2, round(total_frames * (frac - jitter_frac)))
        hi = min(total_frames - 2, round(total_frames * (frac + jitter_frac)))
        return pick_frame(rng, lo, hi)

    f_micro = at(0.10, 0.015)
    f_s2 = max(f_micro + 3, at(0.20, 0.02))
    f_b1 = f_s2 + pick_frame(rng, 2, max(2, round(0.10 * fps)))
    f_b1_close = f_b1 + max(1, round(0.05 * fps))
    f_b1_open = f_b1_close + max(2, round(0.14 * fps))
    f_head_start = f_s2 + pick_frame(rng, max(3, round(0.17 * fps)), max(4, round(0.25 * fps)))
    f_hair_lag = f_head_start + pick_frame(rng, max(3, round(0.17 * fps)), max(4, round(0.25 * fps)))

    f_head_peak = max(f_hair_lag + 4, at(0.48, 0.02))
    f_s3 = f_head_peak + max(2, round(0.08 * fps))
    f_settle1 = f_head_peak + pick_frame(rng, max(5, round(0.25 * fps)), max(6, round(0.35 * fps)))

    # Slow or shallow blink in mid hold
    f_b2 = max(f_settle1 + 2, at(0.57, 0.015))
    f_b2_close = f_b2 + max(3, round(0.15 * fps))
    f_b2_reopen = f_b2_close + max(3, round(0.16 * fps))
    f_b2_open = f_b2_reopen + max(3, round(0.14 * fps))

    # Return gaze -> head -> cut mid-blink
    f_s4 = max(f_b2_open + 3, at(0.73, 0.015))
    f_head_ret = f_s4 + pick_frame(rng, max(3, round(0.16 * fps)), max(4, round(0.22 * fps)))
    f_hair_ret = f_head_ret + pick_frame(rng, max(3, round(0.16 * fps)), max(4, round(0.22 * fps)))
    f_home = min(total_frames - max(7, round(0.32 * fps)), max(f_hair_ret + 3, at(0.89, 0.015)))

    f_cut_blink = min(total_frames - 2, max(f_home + 2, total_frames - max(2, round(0.12 * fps))))
    f_cut_close = min(total_frames - 1, f_cut_blink + max(1, round(0.04 * fps)))

    # Ensure strictly ordered display inside segment 2
    s2_events = sorted(
        [
            {"time": clock.fmt(f_s2), "frame": f_s2, "type": "gaze_move", "detail": f"眼珠先移向{gaze_cn}，头部暂不动"},
            {"time": clock.fmt(f_b1), "frame": f_b1, "type": "short_blink_start", "detail": "顺带一次短眨：上睑下落"},
            {"time": clock.fmt(f_b1_close), "frame": f_b1_close, "type": "short_blink_closed", "detail": "两睑轻合，睫毛压成细线"},
            {"time": clock.fmt(f_b1_open), "frame": f_b1_open, "type": "short_blink_open", "detail": f"自然睁开，视线落稳在{gaze_cn}"},
            {"time": clock.fmt(f_head_start), "frame": f_head_start, "type": "head_follow", "detail": f"头部滞后跟随，向{dir_cn}缓慢微转、下巴略收"},
            {"time": clock.fmt(f_hair_lag), "frame": f_hair_lag, "type": "hair_lag", "detail": "脸侧发丝晚半拍滑动，可见配饰极轻晃动"},
            {"time": clock.fmt(f_head_peak), "frame": f_head_peak, "type": "head_peak_stop", "detail": "头部减速停在最深微转处（幅度极小，不超出首帧可见范围）"},
        ],
        key=lambda x: x["frame"],
    )

    segments = [
        {
            "range": f"{clock.fmt(0)}-{clock.fmt(f_s2)} 秒",
            "title": "建立首帧姿态与极静微息",
            "events": [
                {"time": clock.fmt(0), "frame": 0, "type": "start", "detail": "从首帧开始，眼睛睁在放松开度，表情平静，全程闭口"},
                {"time": clock.fmt(f_micro), "frame": f_micro, "type": "micro_life", "detail": "边缘细碎发丝极轻飘动，锁骨/领口随呼吸有极轻起伏"},
            ],
        },
        {
            "range": f"{clock.fmt(f_s2)}-{clock.fmt(f_s3)} 秒",
            "title": f"眼神先移向{gaze_cn}，头向{dir_cn}滞后微转",
            "events": s2_events,
        },
        {
            "range": f"{clock.fmt(f_s3)}-{clock.fmt(f_s4)} 秒",
            "title": "余势停稳并在低垂视线里慢闭眼再重睁",
            "events": [
                {"time": clock.fmt(f_settle1), "frame": f_settle1, "type": "residual_settle", "detail": "发梢与配饰惯性余势停稳"},
                {"time": clock.fmt(f_b2), "frame": f_b2, "type": "slow_blink_start", "detail": "上睑逐步压低，开始慢闭眼"},
                {"time": clock.fmt(f_b2_close), "frame": f_b2_close, "type": "slow_blink_closed", "detail": "两眼合上，两睑间留有厚度暗边，睫毛合成细线，上睑褶皱展平"},
                {"time": clock.fmt(f_b2_reopen), "frame": f_b2_reopen, "type": "slow_blink_reopen_start", "detail": "上睑离开下睑，先露出靠下的一小部分虹膜"},
                {"time": clock.fmt(f_b2_open), "frame": f_b2_open, "type": "slow_blink_open", "detail": "回到低垂自然开度，上睑褶皱重新折起"},
            ],
        },
        {
            "range": f"{clock.fmt(f_s4)}-{clock.fmt(total_frames)} 秒",
            "title": "眼神先抬回镜头，头随后回位并在眨眼中途切断",
            "events": [
                {"time": clock.fmt(f_s4), "frame": f_s4, "type": "gaze_return", "detail": "眼神先抬回镜头，眼神光沿虹膜小幅移动"},
                {"time": clock.fmt(f_head_ret), "frame": f_head_ret, "type": "head_return_start", "detail": "头部滞后开始缓慢回转，下巴微微回抬"},
                {"time": clock.fmt(f_hair_ret), "frame": f_hair_ret, "type": "hair_return_lag", "detail": "发丝与配饰晚半拍滑回原侧"},
                {"time": clock.fmt(f_home), "frame": f_home, "type": "head_return_stop", "detail": "脸回到与首帧基本相同的角度和位置"},
                {"time": clock.fmt(f_cut_blink), "frame": f_cut_blink, "type": "cut_blink_start", "detail": "最后一次眨眼启动，上睑自然下落"},
                {"time": clock.fmt(f_cut_close), "frame": f_cut_close, "type": "cut_blink_closed", "detail": "合闭，睫毛压成细线"},
                {"time": clock.fmt(total_frames), "frame": total_frames, "type": "end_cut", "detail": f"在这次眨眼回升的途中、{clock.fmt(total_frames)} 秒准时结束"},
            ],
        },
    ]

    blink_frames = [f_b1, f_b2, f_cut_blink]
    blink_gaps = [round((blink_frames[i] - blink_frames[i - 1]) / fps, 2) for i in range(1, len(blink_frames))]

    return {
        "preset": "dynamic_short",
        "duration_sec": round(duration, 2),
        "fps": fps,
        "total_frames": total_frames,
        "direction": direction,
        "seed": seed,
        "turn_peak_time": clock.fmt(f_head_peak),
        "return_home_time": clock.fmt(f_home),
        "blink_start_times": [clock.fmt(f) for f in blink_frames],
        "blink_intervals_sec": blink_gaps,
        "segments": segments,
    }


def build_long_timeline(duration: float, fps: int, direction: str, rng: random.Random, seed: int | None) -> Dict:
    """Full 6-segment frame-aligned timeline for clips >= 7.0s (e.g., 8s, 9s, 10s, 12s)."""
    total_frames = round(duration * fps)
    clock = FrameClock(fps=fps, total_frames=total_frames)
    dir_cn, gaze_cn = dir_labels(direction)

    def at(frac: float, jitter_frac: float = 0.015) -> int:
        lo = max(2, round(total_frames * (frac - jitter_frac)))
        hi = min(total_frames - 2, round(total_frames * (frac + jitter_frac)))
        return pick_frame(rng, lo, hi)

    f_micro = at(0.095, 0.012)
    f_s2 = max(f_micro + 4, at(0.17, 0.015))
    f_b1 = f_s2 + pick_frame(rng, 2, max(2, round(0.10 * fps)))
    f_b1_close = f_b1 + max(1, round(0.05 * fps))
    f_b1_open = f_b1_close + pick_frame(rng, max(3, round(0.13 * fps)), max(4, round(0.18 * fps)))

    f_s3 = max(f_b1_open + round(0.45 * fps), at(0.29, 0.015))
    f_head_start = f_s3 + pick_frame(rng, round(0.17 * fps), round(0.25 * fps))
    f_hair_lag = f_head_start + pick_frame(rng, round(0.20 * fps), round(0.27 * fps))

    f_b2 = max(f_hair_lag + round(0.28 * fps), at(0.395, 0.015))
    f_b2_min = f_b2 + max(2, round(0.09 * fps))
    f_b2_open = f_b2_min + pick_frame(rng, round(0.18 * fps), round(0.25 * fps))
    f_head_peak = max(f_b2_open + max(2, round(0.08 * fps)), at(0.45, 0.012))
    f_s4 = f_head_peak + pick_frame(rng, max(3, round(0.12 * fps)), max(4, round(0.18 * fps)))

    f_settle1 = f_head_peak + pick_frame(rng, round(0.36 * fps), round(0.50 * fps))
    f_b3 = max(f_settle1 + max(4, round(0.22 * fps)), at(0.55, 0.015))
    f_b3_close = f_b3 + pick_frame(rng, round(0.17 * fps), round(0.22 * fps))
    f_b3_hold_mid = f_b3_close + max(1, round(0.05 * fps))
    f_b3_reopen = f_b3_close + pick_frame(rng, round(0.21 * fps), round(0.28 * fps))
    f_b3_open = f_b3_reopen + pick_frame(rng, round(0.14 * fps), round(0.18 * fps))

    f_s5 = max(f_b3_open + round(0.32 * fps), at(0.68, 0.015))
    f_head_ret = f_s5 + pick_frame(rng, round(0.18 * fps), round(0.26 * fps))
    f_hair_ret = f_head_ret + pick_frame(rng, round(0.20 * fps), round(0.26 * fps))

    f_b4 = max(f_hair_ret + max(3, round(0.16 * fps)), at(0.76, 0.012))
    f_b4_close = f_b4 + max(2, round(0.08 * fps))
    f_b4_open = f_b4_close + pick_frame(rng, round(0.14 * fps), round(0.18 * fps))

    f_home = min(total_frames - round(0.85 * fps), max(f_b4_open + round(0.25 * fps), at(0.87, 0.012)))
    f_final_settle = min(total_frames - round(0.32 * fps), f_home + pick_frame(rng, round(0.32 * fps), round(0.44 * fps)))
    f_cut_blink = min(total_frames - 2, max(f_final_settle + 2, total_frames - max(2, round(0.12 * fps))))
    f_cut_close = min(total_frames - 1, f_cut_blink + max(1, round(0.04 * fps)))

    segments = [
        {
            "range": f"{clock.fmt(0)}-{clock.fmt(f_s2)} 秒",
            "title": "建立首帧姿态与极静微息",
            "events": [
                {"time": clock.fmt(0), "frame": 0, "type": "start", "detail": "从首帧开始，眼睛睁在放松开度，表情平静，全程闭口"},
                {"time": clock.fmt(f_micro), "frame": f_micro, "type": "micro_life", "detail": "边缘细碎散发极轻飘动，锁骨/领口随呼吸有极轻起伏，其他部位静止"},
            ],
        },
        {
            "range": f"{clock.fmt(f_s2)}-{clock.fmt(f_s3)} 秒",
            "title": f"视线先移向{gaze_cn}并顺带短眨",
            "events": [
                {"time": clock.fmt(f_s2), "frame": f_s2, "type": "gaze_move", "detail": f"眼珠先向{gaze_cn}移动，头还没动"},
                {"time": clock.fmt(f_b1), "frame": f_b1, "type": "short_blink_start", "detail": "顺带一次短眨：上睑下落"},
                {"time": clock.fmt(f_b1_close), "frame": f_b1_close, "type": "short_blink_closed", "detail": "合闭，睫毛压成细线"},
                {"time": clock.fmt(f_b1_open), "frame": f_b1_open, "type": "short_blink_open", "detail": f"回到原开度，视线落稳在{gaze_cn}，到位后有极细微调整"},
            ],
        },
        {
            "range": f"{clock.fmt(f_s3)}-{clock.fmt(f_s4)} 秒",
            "title": f"头向{dir_cn}微转、下巴略收（含浅眨）",
            "events": [
                {"time": clock.fmt(f_s3), "frame": f_s3, "type": "gaze_lead", "detail": f"眼神再向{gaze_cn}轻走一点"},
                {"time": clock.fmt(f_head_start), "frame": f_head_start, "type": "head_follow", "detail": f"头部滞后跟随，向{dir_cn}缓慢微转、下巴略收，起步柔和"},
                {"time": clock.fmt(f_hair_lag), "frame": f_hair_lag, "type": "hair_lag", "detail": "脸侧发丝晚半拍滑动，可见配饰极轻晃动"},
                {"time": clock.fmt(f_b2), "frame": f_b2, "type": "shallow_blink_start", "detail": "一次浅眨开始"},
                {"time": clock.fmt(f_b2_min), "frame": f_b2_min, "type": "shallow_blink_min", "detail": "收到很窄的眼缝，瞳色仍可见"},
                {"time": clock.fmt(f_b2_open), "frame": f_b2_open, "type": "shallow_blink_open", "detail": "从低位逐步张开"},
                {"time": clock.fmt(f_head_peak), "frame": f_head_peak, "type": "head_peak_stop", "detail": "头部减速停住，转动角度极小，不超出首帧可见范围"},
            ],
        },
        {
            "range": f"{clock.fmt(f_s4)}-{clock.fmt(f_s5)} 秒",
            "title": "在低垂视线里慢慢闭眼再重睁",
            "events": [
                {"time": clock.fmt(f_settle1), "frame": f_settle1, "type": "residual_settle", "detail": "发梢与配饰余势停稳"},
                {"time": clock.fmt(f_b3), "frame": f_b3, "type": "slow_blink_start", "detail": "上睑逐步压低，进入慢闭眼"},
                {"time": clock.fmt(f_b3_close), "frame": f_b3_close, "type": "slow_blink_closed", "detail": "两眼合上，两睑间留有厚度暗边，睫毛合成细线，上睑褶皱展平"},
                {"time": clock.fmt(f_b3_hold_mid), "frame": f_b3_hold_mid, "type": "breath_hold", "detail": "闭眼中仅呼吸带动锁骨与领口极轻起伏，边缘散发缓慢飘动"},
                {"time": clock.fmt(f_b3_reopen), "frame": f_b3_reopen, "type": "slow_blink_reopen_start", "detail": "上睑离开下睑，第一瞬先露出细眼缝和靠下的一小块虹膜"},
                {"time": clock.fmt(f_b3_open), "frame": f_b3_open, "type": "slow_blink_open", "detail": "回到低垂的自然开度，上睑褶皱重新折起"},
            ],
        },
        {
            "range": f"{clock.fmt(f_s5)}-{clock.fmt(f_home)} 秒",
            "title": "眼神先抬回镜头，头随后回到开场角度",
            "events": [
                {"time": clock.fmt(f_s5), "frame": f_s5, "type": "gaze_return", "detail": "眼神先抬回镜头，眼神光沿虹膜小幅随动"},
                {"time": clock.fmt(f_head_ret), "frame": f_head_ret, "type": "head_return_start", "detail": "头部滞后开始缓慢回转，下巴微微回抬"},
                {"time": clock.fmt(f_hair_ret), "frame": f_hair_ret, "type": "hair_return_lag", "detail": "发丝与配饰晚半拍滑回"},
                {"time": clock.fmt(f_b4), "frame": f_b4, "type": "short_blink_start", "detail": "回转途中自然一次短眨"},
                {"time": clock.fmt(f_b4_close), "frame": f_b4_close, "type": "short_blink_closed", "detail": "两睑轻合，眼神光被上眼睑连续遮住"},
                {"time": clock.fmt(f_b4_open), "frame": f_b4_open, "type": "short_blink_open", "detail": "自然睁开，双眼收敛于镜头"},
                {"time": clock.fmt(f_home), "frame": f_home, "type": "head_return_stop", "detail": "脸回到与首帧基本相同的角度和位置"},
            ],
        },
        {
            "range": f"{clock.fmt(f_home)}-{clock.fmt(total_frames)} 秒",
            "title": "余势停稳并在一次眨眼的余势里切断",
            "events": [
                {"time": clock.fmt(f_final_settle), "frame": f_final_settle, "type": "final_settle", "detail": "发梢与配饰余势停稳，极静呼吸"},
                {"time": clock.fmt(f_cut_blink), "frame": f_cut_blink, "type": "cut_blink_start", "detail": "最后一次眨眼启动，上睑自然下落"},
                {"time": clock.fmt(f_cut_close), "frame": f_cut_close, "type": "cut_blink_closed", "detail": "合闭，睫毛压成细线"},
                {"time": clock.fmt(total_frames), "frame": total_frames, "type": "end_cut", "detail": f"在这次眨眼回升的途中、{clock.fmt(total_frames)} 秒准时结束，避免机械演完感"},
            ],
        },
    ]

    blink_frames = [f_b1, f_b2, f_b3, f_b4, f_cut_blink]
    blink_gaps = [round((blink_frames[i] - blink_frames[i - 1]) / fps, 2) for i in range(1, len(blink_frames))]

    return {
        "preset": "dynamic_long",
        "duration_sec": round(duration, 2),
        "fps": fps,
        "total_frames": total_frames,
        "direction": direction,
        "seed": seed,
        "turn_peak_time": clock.fmt(f_s4),
        "return_home_time": clock.fmt(f_home),
        "blink_start_times": [clock.fmt(f) for f in blink_frames],
        "blink_intervals_sec": blink_gaps,
        "segments": segments,
    }


def format_markdown(data: Dict) -> str:
    lines: List[str] = [
        f"时长：{data['duration_sec']:.2f} 秒 | 帧率：{data['fps']} fps | 总帧数：{data['total_frames']} 帧 | 转向：{data['direction']}",
        f"最深微转参考点：约 {data['turn_peak_time']} 秒 | 回到首帧角度参考点：约 {data['return_home_time']} 秒",
        f"眨眼起始点：{', '.join(data['blink_start_times'])} 秒（间隔：{', '.join(f'{g:.2f}' for g in data['blink_intervals_sec'])} 秒）",
        "",
    ]
    for seg in data["segments"]:
        lines.append(f"### {seg['range']} | {seg['title']}")
        for ev in seg["events"]:
            lines.append(f"- 约 {ev['time']} 秒（第 {ev['frame']} 帧）：{ev['detail']}")
        lines.append("")
    return "\n".join(lines).strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate frame-aligned realistic portrait video timelines.")
    parser.add_argument("--duration", type=float, default=9.0, help="Video duration in seconds (default: 9.0)")
    parser.add_argument("--fps", type=int, default=24, help="Frames per second (default: 24)")
    parser.add_argument(
        "--direction",
        choices=["left", "right", "subtle"],
        default="left",
        help="Safe micro-turn direction in frame coordinates (left / right / subtle)",
    )
    parser.add_argument(
        "--preset",
        choices=["classic9s", "dynamic"],
        default="classic9s",
        help="Use classic9s proven rhythm (9.00s@24fps) or dynamic randomized frame-aligned rhythm",
    )
    parser.add_argument("--seed", type=int, default=None, help="Optional RNG seed for dynamic mode")
    parser.add_argument("--json", action="store_true", help="Output raw JSON instead of Markdown summary")
    args = parser.parse_args()

    if args.preset == "classic9s" and abs(args.duration - 9.0) < 1e-6 and args.fps == 24:
        data = build_classic_9s_timeline(args.direction)
    else:
        rng = random.Random(args.seed)
        if args.duration < 7.0:
            data = build_short_timeline(args.duration, args.fps, args.direction, rng, args.seed)
        else:
            data = build_long_timeline(args.duration, args.fps, args.direction, rng, args.seed)

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(data))


if __name__ == "__main__":
    main()
