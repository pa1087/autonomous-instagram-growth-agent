"""Free offline two-voice dialogue audio for Mahabharata Reels.

Uses eSpeak NG (GPL-3.0+) installed by the GitHub Actions runner. No API,
account, key, subscription, or network request is used for speech generation.
"""
import subprocess
import tempfile
from pathlib import Path


def render_dialogue(post, output_path):
    theme = post.get("theme", "this challenge").strip().lower()
    question = f"Krishna, how should I face {theme} when the path feels difficult?"
    answer = post["text"].strip()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="gita-dialogue-") as temp:
        temp = Path(temp)
        arjuna = temp / "arjuna.wav"
        krishna = temp / "krishna.wav"
        silence = temp / "pause.wav"
        subprocess.run(
            ["espeak-ng", "-v", "en-us+m2", "-s", "145", "-w", str(arjuna), question],
            check=True, capture_output=True, text=True,
        )
        subprocess.run(
            ["espeak-ng", "-v", "en-us+m3", "-s", "138", "-w", str(krishna), answer],
            check=True, capture_output=True, text=True,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=22050:cl=mono",
             "-t", "0.45", str(silence)],
            check=True, capture_output=True, text=True,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(arjuna), "-i", str(silence), "-i", str(krishna),
             "-filter_complex", "[0:a][1:a][2:a]concat=n=3:v=0:a=1[out]",
             "-map", "[out]", "-ar", "44100", str(output_path)],
            check=True, capture_output=True, text=True,
        )
    return str(output_path)
