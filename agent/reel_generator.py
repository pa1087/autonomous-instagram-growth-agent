"""Create a simple vertical quote Reel video with a subtle camera push-in."""
import subprocess

from .dialogue_audio import render_dialogue
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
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


def render_reel_image(post, output_path):
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((48, 48, W-48, H-48), radius=24, outline=(210, 199, 178), width=3)
    draw.text((100, 180), "MAHABHARATA • DAILY WISDOM" if post.get("series_label") else "A DAILY NOTE ON LIVING", font=_font(27), fill=ACCENT)
    draw.line((100, 240, W-100, 240), fill=(210, 199, 178), width=2)
    draw.text((100, 420), post.get("theme", "REFLECTION").upper(), font=_font(32, True), fill=MUTED)

    font = _font(65)
    words = post["text"].split()
    lines, current = [], ""
    for word in words:
        candidate = (current + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=font)[2] <= W - 220:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)

    line_height = 100
    y = max(690, (H - len(lines) * line_height) // 2)
    for line in lines:
        box = draw.textbbox((0, 0), line, font=font)
        x = (W - (box[2] - box[0])) // 2
        draw.text((x, y), line, font=font, fill=INK)
        y += line_height

    draw.line((W//2-60, 1450, W//2+60, 1450), fill=ACCENT, width=3)
    draw.text((100, 1520), "A thought to carry into today", font=_font(28), fill=MUTED)
    draw.text((100, 1590), "English paraphrase • Inspired by the epic" if post.get("series_label") else "Original reflection", font=_font(22), fill=MUTED)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path, "JPEG", quality=94, optimize=True)
    return str(output_path)


def render_reel(post, output_path, music_path=None):
    """Render a 15-second vertical Reel with free offline Arjuna/Krishna voices."""
    output_path = Path(output_path)
    still_path = output_path.with_suffix(".jpg")
    dialogue_path = output_path.with_name(output_path.stem + "-dialogue.wav")
    render_reel_image(post, still_path)
    render_dialogue(post, dialogue_path)

    duration = 15
    vf = "scale=1200:2133,zoompan=z='min(zoom+0.00022,1.04)':d=360:s=1080x1920:fps=24,format=yuv420p"
    command = ["ffmpeg", "-y", "-loop", "1", "-i", str(still_path)]
    if music_path:
        music_path = Path(music_path)
        if not music_path.is_file():
            raise FileNotFoundError(f"Configured Reel music file not found: {music_path}")
        command += ["-i", str(music_path), "-i", str(dialogue_path)]
        command += [
            "-filter_complex",
            "[1:a]volume=0.18[bg];[2:a]volume=1.0[voice];"
            "[bg][voice]amix=inputs=2:duration=longest:dropout_transition=2,"
            "afade=t=in:st=0:d=0.5,afade=t=out:st=14:d=1[aout]",
            "-map", "0:v:0", "-map", "[aout]",
        ]
    else:
        command += ["-i", str(dialogue_path), "-map", "0:v:0", "-map", "1:a:0"]
    command += [
        "-vf", vf, "-t", str(duration), "-r", "24",
        "-c:v", "libx264", "-preset", "medium", "-crf", "21",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", str(output_path),
    ]
    subprocess.run(command, check=True, capture_output=True, text=True)
    return str(output_path), str(still_path)
