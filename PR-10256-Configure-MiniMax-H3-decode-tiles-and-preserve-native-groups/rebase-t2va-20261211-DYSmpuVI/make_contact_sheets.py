"""Save full-resolution paired frames from the actual delivered T2VA videos."""

import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
PAIRS = [
    ("p480-main-before", "p480-overlap-k4"),
    ("p480-native-default", "p480-overlap-native"),
    ("p480-native-default", "p480-tile192-native"),
    ("p768-main-before", "p768-288-k4"),
]


def main():
    records = json.loads((ROOT / "analysis/RESULTS.json").read_text())["records"]
    destination = ROOT / "analysis/contact-sheets"
    destination.mkdir(exist_ok=True)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
    for left, right in PAIRS:
        width, height = (records[left]["config"][key] for key in ("width", "height"))
        canvas = Image.new("RGB", (2 * width, 3 * (height + 40)), "white")
        draw = ImageDraw.Draw(canvas)
        for column, name in enumerate((left, right)):
            video = ROOT / records[name]["formal"][0]["artifact"]
            for row, frame in enumerate((24, 147, 276)):
                output = destination / f"{name}-frame-{frame}.png"
                subprocess.run(
                    [
                        "/usr/bin/ffmpeg",
                        "-v",
                        "error",
                        "-nostdin",
                        "-y",
                        "-i",
                        str(video),
                        "-vf",
                        f"select=eq(n\\,{frame})",
                        "-vsync",
                        "0",
                        "-frames:v",
                        "1",
                        str(output),
                    ],
                    check=True,
                )
                with Image.open(output) as image:
                    assert image.size == (width, height)
                    canvas.paste(image, (column * width, row * (height + 40) + 40))
                draw.text(
                    (column * width + 8, row * (height + 40) + 5),
                    f"{name} — frame {frame}",
                    fill="black",
                    font=font,
                )
        canvas.save(destination / f"{left}-vs-{right}.png")
        canvas.save(destination / f"{left}-vs-{right}.jpg", quality=92, subsampling=0)
    print(destination)


if __name__ == "__main__":
    main()
