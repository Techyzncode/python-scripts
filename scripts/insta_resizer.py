"""
insta_resizer.py — Make any photo fit Instagram perfectly. No cropping, no black bars.

WHAT IT DOES
    Instagram wants exact sizes. If your image is a different shape, it gets cropped.
    This script puts your WHOLE image in the centre and fills the empty space with a
    blurred, zoomed copy of the same image (the look you see on most pro accounts).

SIZES
    post      1080 x 1080   (square)
    portrait  1080 x 1350   (4:5, best for carousels: takes more screen space)
    story     1080 x 1920   (9:16, stories and reels covers)

RUN IT
    python scripts/insta_resizer.py photo.jpg                      # portrait by default
    python scripts/insta_resizer.py photos/ --size story           # a whole folder
    python scripts/insta_resizer.py photo.png --out ready/ --size post
"""
from __future__ import annotations

import argparse
from pathlib import Path

# Pillow is the standard Python imaging library. "PIL" is its import name.
from PIL import Image, ImageFilter, ImageOps

# A dict maps a friendly name to a (width, height) tuple.
SIZES: dict[str, tuple[int, int]] = {
    "post": (1080, 1080),
    "portrait": (1080, 1350),
    "story": (1080, 1920),
}

# File types we know how to open. A set makes `in` checks fast.
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def fit_with_blur(img: Image.Image, size: tuple[int, int], blur: int = 40) -> Image.Image:
    """Return a new image of exactly `size`, with `img` centred on a blurred backdrop."""
    # Phones save rotation as a hidden tag (EXIF). exif_transpose applies it,
    # otherwise portrait photos can come out sideways.
    img = ImageOps.exif_transpose(img).convert("RGB")

    # 1) Background: scale the image to COVER the whole canvas (crop the overflow),
    #    then blur it heavily so it becomes a soft colour wash.
    background = ImageOps.fit(img, size, method=Image.LANCZOS)
    background = background.filter(ImageFilter.GaussianBlur(blur))

    # 2) Foreground: scale the image to FIT inside the canvas (nothing cut off).
    #    `contain` keeps the aspect ratio, so one side touches the edge.
    foreground = ImageOps.contain(img, size, method=Image.LANCZOS)

    # 3) Work out the top-left corner that centres the foreground.
    #    `//` is integer division: 7 // 2 == 3.
    x = (size[0] - foreground.width) // 2
    y = (size[1] - foreground.height) // 2

    background.paste(foreground, (x, y))
    return background


def collect_images(target: Path) -> list[Path]:
    """Accept a single file or a folder; return the list of image files to process."""
    if target.is_dir():
        # sorted() gives a stable order; .suffix.lower() handles ".JPG" too.
        return sorted(p for p in target.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS)
    return [target]


def main() -> None:
    parser = argparse.ArgumentParser(description="Resize images for Instagram with a blurred fill.")
    parser.add_argument("target", help="an image file or a folder of images")
    parser.add_argument("--size", choices=SIZES.keys(), default="portrait")
    parser.add_argument("--out", default="instagram_ready", help="output folder")
    parser.add_argument("--blur", type=int, default=40, help="background blur strength")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    images = collect_images(Path(args.target))
    for path in images:
        # `with` closes the file automatically, even if something goes wrong.
        with Image.open(path) as img:
            result = fit_with_blur(img, SIZES[args.size], args.blur)
        # .stem is the file name without extension: "trip.png" -> "trip".
        dest = out_dir / f"{path.stem}_{args.size}.jpg"
        # quality=95 keeps it sharp; Instagram compresses again anyway.
        result.save(dest, "JPEG", quality=95)
        print(f"✓ {path.name} -> {dest}")

    print(f"Done: {len(images)} image(s) in {out_dir}/")


if __name__ == "__main__":
    main()
