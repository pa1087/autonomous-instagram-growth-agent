"""Render a clean 4:5 Instagram quote card using Pillow."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import textwrap

W, H = 1080, 1350
BG = (245, 239, 226)
INK = (47, 53, 47)
MUTED = (112, 111, 96)
ACCENT = (145, 117, 78)

def _font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/Library/Fonts/Georgia.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()

def render(post, output_path):
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    # restrained editorial frame
    draw.rounded_rectangle((54, 54, W-54, H-54), radius=18, outline=(210, 199, 178), width=3)
    draw.text((100, 112), "A DAILY NOTE ON LIVING", font=_font(25), fill=ACCENT)
    draw.line((100, 165, W-100, 165), fill=(210, 199, 178), width=2)
    draw.text((100, 235), post.get("theme", "REFLECTION").upper(), font=_font(30, True), fill=MUTED)
    # Wrap by measured pixel width for reliable centering.
    font = _font(57)
    words = post["text"].split()
    lines, current = [], ""
    for word in words:
        test = (current + " " + word).strip()
        if draw.textbbox((0, 0), test, font=font)[2] <= W - 220:
            current = test
        else:
            if current: lines.append(current)
            current = word
    if current: lines.append(current)
    line_height = 84
    total = len(lines) * line_height
    y = max(420, (H-total)//2)
    for line in lines:
        box = draw.textbbox((0, 0), line, font=font)
        x = (W - (box[2]-box[0])) // 2
        draw.text((x, y), line, font=font, fill=INK)
        y += line_height
    draw.line((W//2-55, 1115, W//2+55, 1115), fill=ACCENT, width=3)
    draw.text((100, 1160), post.get("series_label", "Inspired by themes in IKIGAI"), font=_font(25), fill=MUTED)
    draw.text((100, 1205), post.get("footer_line", "Original reflection • Not a book quotation"), font=_font(19), fill=MUTED)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path, "JPEG", quality=92, optimize=True)
    return str(output_path)
