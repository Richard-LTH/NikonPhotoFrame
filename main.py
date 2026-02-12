import argparse
import os
from dataclasses import dataclass
from typing import Optional, Tuple

import exifread
import rawpy
from PIL import Image, ImageDraw, ImageFilter, ImageFont


@dataclass
class ExifInfo:
    iso: Optional[str] = None
    aperture: Optional[str] = None
    lens: Optional[str] = None
    focal: Optional[str] = None
    shutter: Optional[str] = None
    model: Optional[str] = None


RAW_EXTS = {".nef", ".cr2", ".cr3", ".arw", ".dng", ".rw2", ".orf", ".raf"}


def _to_float(value) -> Optional[float]:
    try:
        return float(value.values[0]) if hasattr(value, "values") else float(value)
    except Exception:
        return None


def _format_aperture(value) -> Optional[str]:
    fnum = _to_float(value)
    if fnum is None:
        return None
    return f"f/{fnum:.1f}".rstrip("0").rstrip(".") if fnum % 1 else f"f/{int(fnum)}"


def _format_focal(value) -> Optional[str]:
    fl = _to_float(value)
    if fl is None:
        return None
    return f"{fl:.0f}mm" if fl >= 10 else f"{fl:.1f}mm"


def _format_shutter(value) -> Optional[str]:
    try:
        if hasattr(value, "values"):
            val = value.values[0]
            if hasattr(val, "num") and hasattr(val, "den"):
                num = float(val.num)
                den = float(val.den)
                if den == 0:
                    return None
                if num >= den:
                    return f"{num/den:.1f}s".rstrip("0").rstrip(".") + "s"
                return f"1/{int(round(den/num))}s"
        fval = _to_float(value)
        if fval is None:
            return None
        if fval >= 1:
            return f"{fval:.1f}s".rstrip("0").rstrip(".") + "s"
        return f"1/{int(round(1/fval))}s"
    except Exception:
        return None


def _get_tag(tags, *names):
    for name in names:
        if name in tags:
            return tags[name]
    return None


def read_exif(path: str) -> ExifInfo:
    with open(path, "rb") as f:
        tags = exifread.process_file(f, details=False)

    iso = _get_tag(tags, "EXIF ISOSpeedRatings", "EXIF PhotographicSensitivity")
    aperture = _get_tag(tags, "EXIF FNumber", "EXIF ApertureValue")
    shutter = _get_tag(tags, "EXIF ExposureTime", "EXIF ShutterSpeedValue")
    focal = _get_tag(tags, "EXIF FocalLength")
    lens = _get_tag(tags, "EXIF LensModel", "EXIF LensMake")
    model = _get_tag(tags, "Image Model")

    return ExifInfo(
        iso=str(iso) if iso else None,
        aperture=_format_aperture(aperture) if aperture else None,
        lens=str(lens) if lens else None,
        focal=_format_focal(focal) if focal else None,
        shutter=_format_shutter(shutter) if shutter else None,
        model=str(model) if model else None,
    )


def load_image(path: str) -> Image.Image:
    ext = os.path.splitext(path)[1].lower()
    if ext in RAW_EXTS:
        with rawpy.imread(path) as raw:
            rgb = raw.postprocess(use_camera_wb=True, no_auto_bright=True)
        return Image.fromarray(rgb)
    return Image.open(path).convert("RGB")


def _rounded_mask(size: Tuple[int, int], radius: int) -> Image.Image:
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, size[0], size[1]), radius=radius, fill=255)
    return mask


def build_frame(
    img: Image.Image,
    info: ExifInfo,
    margin_ratio: float = 0.08,
) -> Image.Image:
    w, h = img.size
    margin = int(max(w, h) * margin_ratio)
    text_area = int(max(w, h) * 0.12)
    canvas_w = w + margin * 2
    canvas_h = h + margin * 2 + text_area

    bg = Image.new("RGB", (canvas_w, canvas_h), (245, 245, 245))

    radius = int(min(w, h) * 0.008)
    shadow_offset = int(margin * 0.15)
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 140)).filter(
        ImageFilter.GaussianBlur(radius=int(radius * 1.6))
    )
    shadow_mask = _rounded_mask((w, h), radius)
    shadow.putalpha(shadow_mask)
    bg.paste(
        shadow,
        (margin + shadow_offset, margin + shadow_offset),
        shadow,
    )

    frame = img.convert("RGBA")
    frame_mask = _rounded_mask((w, h), radius)
    frame.putalpha(frame_mask)
    bg.paste(frame, (margin, margin), frame)

    draw = ImageDraw.Draw(bg)
    font = ImageFont.load_default()

    lines = []
    if info.model:
        lines.append(info.model)
    parts = [
        p
        for p in [info.focal, info.aperture, info.shutter, info.iso]
        if p
    ]
    if parts:
        lines.append(" ".join(parts))

    if lines:
        text_y = margin + h + int(text_area * 0.25)
        for i, text in enumerate(lines):
            text_w = draw.textlength(text, font=font)
            x = (canvas_w - text_w) / 2
            y = text_y + i * 16
            draw.text((x, y), text, fill=(30, 30, 30), font=font)

    return bg


def main():
    parser = argparse.ArgumentParser(description="Add a blurred frame with EXIF info.")
    parser.add_argument("input", help="Path to a RAW or JPG/JPEG image")
    parser.add_argument(
        "-o", "--output", help="Output path, default: <input>_framed.jpg"
    )
    parser.add_argument("--margin", type=float, default=0.08, help="Frame margin ratio")
    args = parser.parse_args()

    img = load_image(args.input)
    info = read_exif(args.input)
    framed = build_frame(img, info, margin_ratio=args.margin)

    out = args.output
    if not out:
        base, _ = os.path.splitext(args.input)
        out = f"{base}_framed.jpg"

    framed.save(out, quality=95)
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
