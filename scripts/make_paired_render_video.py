#!/usr/bin/env python3
"""Build a side-by-side input/render video from matching frame filenames."""

import argparse
import subprocess
import tempfile
from pathlib import Path

import cv2
from PIL import Image, ImageDraw, ImageFont


def frame_key(path: Path) -> str:
    # Render files are named `<frame>_<metric>.png`; inputs use `<frame>.png`.
    stem = path.stem
    if stem.startswith("frame_"):
        return "_".join(stem.split("_")[:2])
    return stem.split("_", 1)[0]


def indexed(directory: Path, extensions: set[str]) -> dict[str, Path]:
    files = {}
    for path in directory.iterdir():
        if path.is_file() and path.suffix.lower() in extensions:
            files[frame_key(path)] = path
    return files


def add_labels(image, font_path: Path):
    height, width = image.shape[:2]
    canvas = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(canvas, "RGBA")
    font = ImageFont.truetype(str(font_path), max(22, height // 13))
    labels = (("Input", "left"), ("GCD-SLAM", "right"))
    edge_gap = 10
    for label, alignment in labels:
        box = draw.textbbox((0, 0), label, font=font, stroke_width=0)
        text_width = box[2] - box[0]
        x = edge_gap - box[0] if alignment == "left" else width - edge_gap - text_width - box[0]
        y = edge_gap - box[1]
        draw.text((x, y), label, font=font, fill=(255, 255, 255, 255),
                  stroke_width=2, stroke_fill=(0, 0, 0, 210))
    return cv2.cvtColor(__import__("numpy").array(canvas), cv2.COLOR_RGB2BGR)


def build(input_dir: Path, render_dir: Path, output: Path, font: Path, fps: int):
    inputs = indexed(input_dir, {".png", ".jpg", ".jpeg"})
    renders = indexed(render_dir, {".png", ".jpg", ".jpeg"})
    pairs = [(key, inputs[key], renders[key]) for key in sorted(inputs.keys() & renders.keys())]
    if not pairs:
        raise RuntimeError(f"No matching frames between {input_dir} and {render_dir}")

    first = cv2.imread(str(pairs[0][1]), cv2.IMREAD_COLOR)
    if first is None:
        raise RuntimeError(f"Cannot read {pairs[0][1]}")
    h, w = first.shape[:2]
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="gcd_video_") as temp_dir:
        temp_video = Path(temp_dir) / "paired.mp4"
        writer = cv2.VideoWriter(str(temp_video), cv2.VideoWriter_fourcc(*"mp4v"),
                                 fps, (2 * w, h))
        if not writer.isOpened():
            raise RuntimeError("OpenCV could not initialize the temporary video writer")
        for _, input_path, render_path in pairs:
            left = cv2.imread(str(input_path), cv2.IMREAD_COLOR)
            right = cv2.imread(str(render_path), cv2.IMREAD_COLOR)
            if left is None or right is None:
                continue
            left = cv2.resize(left, (w, h), interpolation=cv2.INTER_AREA)
            right = cv2.resize(right, (w, h), interpolation=cv2.INTER_AREA)
            writer.write(add_labels(cv2.hconcat((left, right)), font))
        writer.release()
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-i", str(temp_video),
            "-c:v", "libx264", "-crf", "19", "-preset", "medium",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
        ], check=True)
    print(f"{output}: {len(pairs)} matched frames, {w * 2}x{h}, {fps} fps")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--render-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--font", type=Path, default=Path(
        "/usr/share/fonts/opentype/urw-base35/NimbusRoman-Regular.otf"))
    parser.add_argument("--fps", type=int, default=5)
    args = parser.parse_args()
    build(args.input_dir, args.render_dir, args.output, args.font, args.fps)


if __name__ == "__main__":
    main()
