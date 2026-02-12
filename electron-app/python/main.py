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


def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    font_names = []
    if bold:
        font_names = ["Helvetica-Bold", "Arial Bold", "Arial-BoldMT"]
    else:
        font_names = ["Helvetica", "Arial", "ArialMT"]
    
    # Try loading system fonts
    for name in font_names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
            
    # Fallback to default
    return ImageFont.load_default()


def build_frame(
    img: Image.Image,
    info: ExifInfo,
    margin_ratio: float = 0.08,
) -> Image.Image:
    w, h = img.size
    
    # improved metrics
    margin = int(max(w, h) * margin_ratio)
    
    # bottom text area, slightly larger to accommodate better typography
    text_area_height = int(max(w, h) * 0.13)
    
    canvas_w = w + margin * 2
    canvas_h = h + margin * 2 + text_area_height
    
    # slightly off-white background for "paper" feel
    bg_color = (250, 250, 250)
    bg = Image.new("RGB", (canvas_w, canvas_h), bg_color)
    
    # Draw Shadow
    radius = int(min(w, h) * 0.005)
    
    # softer shadow: less offset, more blur, less opacity
    shadow_offset = int(margin * 0.02) 
    shadow_opacity = 50 
    
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, shadow_opacity))
    
    # blur shadow significantly more for a "soft light" feel
    blur_radius = int(max(w, h) * 0.025)
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    
    # Compose shadow
    bg.paste(
        shadow,
        (margin + shadow_offset, margin + shadow_offset),
        shadow,
    )
    
    # Draw Image
    frame = img.convert("RGBA")
    bg.paste(frame, (margin, margin), frame)
    
    # Draw Text
    draw = ImageDraw.Draw(bg)
    
    # Calculate font sizes
    base_size = int(max(w, h) * 0.02)
    font_main = get_font(int(base_size * 1.2), bold=True)
    font_sub = get_font(int(base_size * 0.8), bold=False)
    
    text_color_main = (20, 20, 20)
    text_color_sub = (100, 100, 100)
    
    # Center lines below image
    center_x = canvas_w // 2
    
    # Line 1: Camera Model
    model_text = info.model if info.model else ""
    if model_text:
        model_text = model_text.replace("NIKON", "Nikon").strip()
    
    # Line 2: Shooting Data
    # 50mm f/1.8 1/1000s ISO 100
    parts = []
    if info.focal: parts.append(info.focal)
    if info.aperture: parts.append(info.aperture)
    if info.shutter: parts.append(info.shutter)
    if info.iso: parts.append(f"ISO{info.iso}")
    
    stats_text = " ".join(parts)
    
    # Draw logic
    # Calculate vertical positions to center the block in the text area
    # Text area starts at margin + h
    text_area_start = margin + h
    
    # Allow some breathing room below image
    padding_top = int(text_area_height * 0.15)
    
    current_y = text_area_start + padding_top
    
    if model_text:
        draw.text(
            (center_x, current_y),
            model_text,
            fill=text_color_main,
            font=font_main,
            anchor="mt" # Middle Top
        )
        current_y += int(base_size * 1.6) # Line spacing
        
    if stats_text:
        draw.text(
            (center_x, current_y),
            stats_text,
            fill=text_color_sub,
            font=font_sub,
            anchor="mt"
        )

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
