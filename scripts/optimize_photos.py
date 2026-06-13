"""Downscale + recompress the player portraits in
app/modules/prediction/data/photos so the gallery loads fast.

The portraits are shown as small circles (~120px, ~240px on retina), so 256px
wide is plenty. Re-encodes as optimized progressive JPEG.

Requires Pillow (dev-only):  venv/Scripts/python.exe -m pip install Pillow
Run:                         venv/Scripts/python.exe scripts/optimize_photos.py
"""
import glob
import os

from PIL import Image

PHOTOS_DIR = os.path.join(
    os.path.dirname(__file__), "..", "app", "modules", "prediction", "data", "photos"
)
TARGET_WIDTH = 256
QUALITY = 80


def main() -> None:
    files = sorted(glob.glob(os.path.join(PHOTOS_DIR, "*.jpg")))
    before = after = 0
    for path in files:
        before += os.path.getsize(path)
        im = Image.open(path).convert("RGB")
        w, h = im.size
        if w > TARGET_WIDTH:
            im = im.resize((TARGET_WIDTH, round(h * TARGET_WIDTH / w)), Image.LANCZOS)
        im.save(path, "JPEG", quality=QUALITY, optimize=True, progressive=True)
        after += os.path.getsize(path)
        print(f"  {os.path.basename(path):28} {before and ''}{os.path.getsize(path)//1024} KB")

    print(f"\n{len(files)} photos: {before//1024} KB -> {after//1024} KB "
          f"({100 - after * 100 // before}% smaller)")


if __name__ == "__main__":
    main()
