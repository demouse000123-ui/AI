
import asyncio
import json
import os
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import edge_tts

WIDTH, HEIGHT, FPS = 1080, 1920, 30
OUTPUT = Path("output")
OUTPUT.mkdir(exist_ok=True)

def run(command):
    subprocess.run(command, check=True)

def make_scene_image(scene, index):
    image = Image.new("RGB", (WIDTH, HEIGHT), (18, 24, 45))
    draw = ImageDraw.Draw(image)

    try:
        title_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 76)
        text_font = ImageFont.truetype("DejaVuSans.ttf", 48)
    except OSError:
        title_font = ImageFont.load_default()
        text_font = ImageFont.load_default()

    title = scene["title"]
    narration = scene["narration"]

    draw.text((75, 300), f"SCENE {index + 1}", fill="#FFD166",
              font=text_font)

    y = 520
    for line in textwrap.wrap(title, width=22):
        draw.text((75, y), line, fill="white", font=title_font)
        y += 100

    subtitle = "\n".join(textwrap.wrap(narration, width=32))
    draw.rounded_rectangle(
        (55, 1430, 1025, 1810),
        radius=30,
        fill=(0, 0, 0)
    )
    draw.multiline_text(
        (90, 1500), subtitle, fill="white",
        font=text_font, spacing=22
    )

    path = OUTPUT / f"scene_{index}.png"
    image.save(path)
    return path

async def make_voice(text, path):
    voice = edge_tts.Communicate(
        text, "en-US-GuyNeural"
    )
    await voice.save(str(path))

def main():
    with open("story.json", encoding="utf-8") as file:
        story = json.load(file)

    clips = []

    for index, scene in enumerate(story["scenes"]):
        print("Rendering scene", index + 1)

        image = make_scene_image(scene, index)
        audio = OUTPUT / f"voice_{index}.mp3"
        clip = OUTPUT / f"clip_{index}.mp4"

        asyncio.run(make_voice(scene["narration"], audio))

        duration = float(subprocess.check_output([
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio)
        ]).decode().strip())

        run([
            "ffmpeg", "-y", "-loop", "1",
            "-framerate", str(FPS), "-i", str(image),
            "-i", str(audio),
            "-t", str(duration),
            "-vf", "scale=1080:1920,format=yuv420p",
            "-r", str(FPS),
            "-c:v", "libx264", "-preset", "ultrafast",
            "-c:a", "aac", "-shortest", str(clip)
        ])

        clips.append(clip)

    concat_file = OUTPUT / "clips.txt"
    concat_file.write_text(
        "".join(f"file '{p.name}'\n" for p in clips),
        encoding="utf-8"
    )

    run([
        "ffmpeg", "-y", "-f", "concat",
        "-safe", "0", "-i", str(concat_file),
        "-c", "copy", "output/video.mp4"
    ])

    print("Finished: output/video.mp4")

if __name__ == "__main__":
    main()
