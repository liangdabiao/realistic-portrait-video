#!/usr/bin/env python3
"""realistic-portrait-video-studio 一键管线（小云雀 CLI）。

确定性编排：生图 → 水印修补 → 时间轴 →（提示词由 Agent 按 skill 撰写）→ 生视频 → 下载验证。

子命令：
  image     Seedream 文生图首帧（提交+轮询+下载）
  patch     ImageMagick 修补首帧左上角「AI生成」水印（克隆同图下方干净区域）
  timeline  调用 skill 的 generate_timeline.py 生成整帧对齐时间轴
  video     小云雀图生视频（提交+轮询+下载+ffprobe 验证）
  full      image → patch → timeline → video（--prompt-file 必须已存在）

提示词文件（--prompt-file）：若为 .md 且含 ```text 围栏则自动提取围栏内容，否则取全文。

示例：
  python pipeline.py full --prompt "唐宫女电影级胸像特写…" --dir outputs/demo
  python pipeline.py video --model Seedance_2.5_flash --generate-type 1 \
      --image outputs/demo/firstframe_clean.png --prompt-file outputs/demo/prompt.md \
      --duration 9 --resolution 720p --dir outputs/demo-flash
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

# 可移植：优先 PATH 查找，其次常见 npm 全局安装位置；仍可用 --cli 显式覆盖
DEFAULT_CLI = (
    shutil.which("pippit-tool-cli")
    or shutil.which("C:\\Program Files\\nodejs\\node_modules\\@pippit-dev\\cli\\bin\\pippit-tool-cli.exe")
    or "pippit-tool-cli"
)
# 两种布局都能用：
#   ① 本文件在 skill 的 scripts/ 下 → generate_timeline.py 就在同目录
#   ② 本文件在项目的 scripts/ 下 → 时间轴脚本在项目 .agents/skills/<skill>/scripts/
_SCRIPT_DIR = Path(__file__).resolve().parent
TIMELINE_SCRIPT = (
    _SCRIPT_DIR / "generate_timeline.py"
    if (_SCRIPT_DIR / "generate_timeline.py").exists()
    else _SCRIPT_DIR.parent / ".agents" / "skills" / "realistic-portrait-video" / "scripts" / "generate_timeline.py"
)


def run(cmd: list[str]) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode not in (0, None):
        print(out, file=sys.stderr)
        raise SystemExit(f"[pipeline] 命令失败（exit {proc.returncode}）：{' '.join(map(str, cmd))}")
    return out


def parse_json_tail(raw: str) -> dict:
    """小云雀 CLI 输出首行是「本次空间…」中文头；找到第一个 '{' 后用 raw_decode 解析（容忍尾随文本）。"""
    idx = raw.find("{")
    if idx < 0:
        raise SystemExit(f"[pipeline] 无法解析 JSON 输出：\n{raw[:500]}")
    data, end = json.JSONDecoder().raw_decode(raw[idx:])
    trailing = raw[idx + end:].strip()
    if trailing:
        print(f"[cli] 附加输出：{trailing[:300]}")
    return data


def poll_result(cli: str, thread_id: str, run_id: str, download_dir: Path, kind: str, interval: int, timeout: int) -> list[dict]:
    download_dir.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + timeout
    while time.time() < deadline:
        time.sleep(interval)
        raw = run([cli, "query-result", "--thread-id", thread_id, "--run-id", run_id, "--download-dir", str(download_dir)])
        try:
            data = parse_json_tail(raw)
        except json.JSONDecodeError:
            print(f"[poll] 输出暂不可解析，继续等待…")
            continue
        if data.get("error_message"):
            raise SystemExit(f"[pipeline] 任务失败：{data['error_message']}\nthread={thread_id} run={run_id}")
        items = data.get(kind) or []
        if data.get("completed") and items:
            paths = [it.get("output_path", "") for it in items]
            print(f"[poll] 完成，共 {len(paths)} 个产物：")
            for p in paths:
                print(f"  - {p}")
            return items
        print(f"[poll] 未完成，继续等待（剩余 {int(deadline - time.time())}s）…")
    raise SystemExit(f"[pipeline] 轮询超时（{timeout}s）：thread={thread_id} run={run_id}，可稍后手动 query-result")


def cmd_image(args: argparse.Namespace) -> list[dict]:
    cli = args.cli
    out_dir = Path(args.dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = run([
        cli, "generate-image",
        "--prompt", args.prompt,
        "--model", args.model,
        "--ratio", args.ratio,
        "--resolution", args.resolution,
        "--generate-image-count", str(args.generate_image_count),
        "--source", "codex",
    ])
    data = parse_json_tail(raw)
    print(f"[image] 已提交：thread={data['thread_id']} run={data['run_id']}")
    print(f"[image] 任务链接：{data.get('web_thread_link', '(无)')}")
    return poll_result(cli, data["thread_id"], data["run_id"], out_dir, "images", args.interval, args.timeout)


def cmd_patch(args: argparse.Namespace) -> Path:
    src = Path(args.image)
    dst = Path(args.out) if args.out else src.with_name(src.stem + "_clean" + src.suffix)
    # 默认修补坐标按旧 2K 的 1600px 宽标定；1.5K/3K 等分辨率按图宽等比缩放，否则会补错位置
    try:
        width = int(run(["magick", "identify", "-format", "%w", str(src)]).strip().split()[0])
    except (ValueError, IndexError):
        width = 1600
    scale = width / 1600
    box_w, box_h = round(args.box_w * scale), round(args.box_h * scale)
    x, y, src_y = round(args.x * scale), round(args.y * scale), round(args.src_y * scale)
    print(f"[patch] 图宽 {width}px，修补坐标缩放系数 {scale:.3f}")
    run([
        "magick", str(src),
        "(", "+clone", "-crop", f"{box_w}x{box_h}+{x}+{src_y}", "+repage", ")",
        "-geometry", f"+{x}+{y}", "-composite", str(dst),
    ])
    print(f"[patch] 水印修补完成：{dst}")
    return dst


def cmd_timeline(args: argparse.Namespace) -> None:
    if not TIMELINE_SCRIPT.exists():
        raise SystemExit(f"[pipeline] 找不到时间轴脚本：{TIMELINE_SCRIPT}（请确认 skill 已安装）")
    cmd = ["python", str(TIMELINE_SCRIPT), "--preset", args.preset, "--direction", args.direction]
    if args.duration is not None:
        cmd += ["--duration", str(args.duration)]
    if args.fps is not None:
        cmd += ["--fps", str(args.fps)]
    print(run(cmd))


def extract_prompt(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    m = re.search(r"```text\n(.*?)\n```", text, re.S)
    return (m.group(1) if m else text).strip()


def cmd_video(args: argparse.Namespace) -> list[dict]:
    cli = args.cli
    out_dir = Path(args.dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    prompt = extract_prompt(Path(args.prompt_file)) if args.prompt_file else args.prompt
    if not prompt:
        raise SystemExit("[pipeline] 提示词为空：--prompt 或 --prompt-file 必填")

    # 用户默认偏好（2026-12-03 实测确认）：视频首选 Seedance 2.5 Flash 480p + 首帧模式
    if args.model.startswith("Seedance_2.5"):
        if args.resolution is None:
            args.resolution = "480p"
        if args.generate_type is None and args.image:
            args.generate_type = 1
    elif args.model.startswith("Seedance_2.0") and not args.ratio:
        args.ratio = "9:16"

    flags = [
        cli, "generate-video",
        "--prompt", prompt,
        "--model", args.model,
        "--duration", str(args.duration),
        "--source", "codex",
    ]
    if args.image:
        flags += ["--image", str(Path(args.image))]
    if args.generate_type is not None:
        flags += ["--generate-type", str(args.generate_type)]
    if args.ratio:
        flags += ["--ratio", args.ratio]
    if args.resolution:
        flags += ["--resolution", args.resolution]

    data = parse_json_tail(run(flags))
    print(f"[video] 已提交：thread={data['thread_id']} run={data['run_id']}")
    print(f"[video] 任务链接：{data.get('web_thread_link', '(无)')}")
    items = poll_result(cli, data["thread_id"], data["run_id"], out_dir, "videos", args.interval, args.timeout)
    for it in items:
        p = it.get("output_path", "")
        if p and Path(p).exists():
            probe = run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                         "-show_entries", "stream=width,height,r_frame_rate:format=duration,size",
                         "-of", "default=noprint_wrappers=1", p])
            print(f"[verify] {Path(p).name}\n{probe}")
    return items


def cmd_full(args: argparse.Namespace) -> None:
    ns = argparse.Namespace(**vars(args))
    ns.kind = "images"
    items = cmd_image(ns)
    first = sorted(Path(it["output_path"]) for it in items if it.get("output_path"))[0] if not args.pick else Path(args.pick)
    if args.pick:
        first = Path(args.pick)
    print(f"[full] 选用首帧候选：{first}")
    ns.image, ns.out = str(first), None
    clean = cmd_patch(ns)
    print(f"[full] 生成时间轴（direction={args.direction}）…")
    cmd_timeline(ns)
    if not args.prompt_file:
        print("[full] 时间轴已生成。请按 skill 撰写 prompt.md 后执行：")
        print(f"       python pipeline.py video --image \"{clean}\" --prompt-file <prompt.md> "
              f"--model {args.video_model} --duration {args.duration} --dir {args.dir}")
        return
    ns.model, ns.prompt_file, ns.generate_type = args.video_model, args.prompt_file, args.video_generate_type
    ns.ratio, ns.resolution = args.ratio, args.resolution
    ns.prompt = None
    cmd_video(ns)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp, with_dir=True):
        sp.add_argument("--cli", default=DEFAULT_CLI, help="小云雀 CLI 路径")
        sp.add_argument("--interval", type=int, default=10, help="轮询间隔秒数")
        sp.add_argument("--timeout", type=int, default=480, help="轮询超时秒数")
        if with_dir:
            sp.add_argument("--dir", required=True, help="产物输出目录")

    sp = sub.add_parser("image", help="Seedream 文生图")
    common(sp)
    sp.add_argument("--prompt", required=True)
    sp.add_argument("--model", default="Seedream 5.5")
    sp.add_argument("--ratio", default="3", help="数字枚举，3=9:16")
    sp.add_argument("--resolution", default="1.5K")
    sp.add_argument("--generate-image-count", type=int, default=1, help="CLI 默认 4 张按张计费，显式限 1 张")

    sp = sub.add_parser("patch", help="修补首帧左上角水印")
    sp.add_argument("--image", required=True)
    sp.add_argument("--out", default=None)
    sp.add_argument("--box-w", type=int, default=185)
    sp.add_argument("--box-h", type=int, default=120)
    sp.add_argument("--x", type=int, default=20)
    sp.add_argument("--y", type=int, default=20)
    sp.add_argument("--src-y", type=int, default=160, help="克隆源区域 Y 坐标")

    sp = sub.add_parser("timeline", help="生成整帧对齐时间轴")
    sp.add_argument("--preset", default="classic9s", choices=["classic9s", "dynamic"])
    sp.add_argument("--direction", default="left", choices=["left", "right", "subtle"])
    sp.add_argument("--duration", type=float, default=None)
    sp.add_argument("--fps", type=int, default=None)

    sp = sub.add_parser("video", help="小云雀图生视频（默认 Seedance 2.5 Flash 480p 首帧模式）")
    common(sp)
    sp.add_argument("--prompt", default=None)
    sp.add_argument("--prompt-file", default=None)
    sp.add_argument("--model", default="Seedance_2.5_flash")
    sp.add_argument("--image", default=None, help="首帧图路径")
    sp.add_argument("--duration", type=int, default=9)
    sp.add_argument("--ratio", default=None, help="如 9:16；2.5 首尾帧模式留空")
    sp.add_argument("--resolution", default=None, help="如 720p；2.5 flash 需显式提供")
    sp.add_argument("--generate-type", type=int, default=None, help="首尾帧任务传 1")

    sp = sub.add_parser("full", help="生图→修补→时间轴→视频")
    common(sp)
    sp.add_argument("--prompt", default=None, help="生图提示词")
    sp.add_argument("--prompt-file", default=None, help="视频提示词文件（Agent 按 skill 撰写）")
    sp.add_argument("--model", default="Seedream 5.5")
    sp.add_argument("--ratio", default="3")
    sp.add_argument("--resolution", default="1.5K")
    sp.add_argument("--generate-image-count", type=int, default=1, help="CLI 默认 4 张按张计费，显式限 1 张")
    sp.add_argument("--pick", default=None, help="人工指定首帧候选文件路径")
    sp.add_argument("--video-model", default="Seedance_2.5_flash")
    sp.add_argument("--video-generate-type", type=int, default=None)
    sp.add_argument("--direction", default="left", choices=["left", "right", "subtle"])
    sp.add_argument("--duration", type=int, default=9)

    args = p.parse_args()
    {"image": cmd_image, "patch": cmd_patch, "timeline": cmd_timeline,
     "video": cmd_video, "full": cmd_full}[args.cmd](args)


if __name__ == "__main__":
    main()
