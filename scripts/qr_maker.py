"""
qr_maker.py — Branded QR codes for your links (portfolio, app, WhatsApp, UPI...).

WHAT IT DOES
    Turns any text or link into a QR code PNG with your colours and rounded corners,
    ready for visiting cards, posters, or the last slide of a carousel.

RUN IT
    python scripts/qr_maker.py https://techyzncode.com
    python scripts/qr_maker.py "https://wa.me/919999999999" --out whatsapp.png --color "#e8692e"
"""
from __future__ import annotations

import argparse

import qrcode  # builds the QR pattern
from PIL import Image, ImageDraw  # draws the final picture
from qrcode.constants import ERROR_CORRECT_H  # "H" = survives ~30% damage


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    """'#e8692e' -> (232, 105, 46). Colours in Pillow are (red, green, blue) 0-255."""
    value = value.lstrip("#")                   # remove the leading '#'
    if len(value) != 6:
        raise ValueError(f"Expected a colour like #11aaff, got {value!r}")
    # Take two characters at a time and read them as base-16 numbers.
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def make_qr(data: str, color: str = "#111111", background: str = "#f5f4f0",
            box: int = 20, border: int = 3) -> Image.Image:
    """Return a PIL image of a QR code where each module is a rounded square."""
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_H, border=0)
    qr.add_data(data)
    qr.make(fit=True)                           # pick the smallest size that fits
    matrix = qr.get_matrix()                    # list of rows of True/False

    n = len(matrix)                             # the QR is n x n modules
    side = (n + border * 2) * box               # total pixels including margin
    img = Image.new("RGB", (side, side), hex_to_rgb(background))
    draw = ImageDraw.Draw(img)
    fg = hex_to_rgb(color)

    # enumerate() gives (index, item) pairs, so we know each module's row/column.
    for r, row in enumerate(matrix):
        for c, filled in enumerate(row):
            if not filled:
                continue                        # skip empty modules
            x = (c + border) * box
            y = (r + border) * box
            # A small gap (1px) plus rounded corners gives the modern "dot" look.
            draw.rounded_rectangle([x + 1, y + 1, x + box - 1, y + box - 1],
                                   radius=box // 3, fill=fg)
    return img


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a branded QR code PNG.")
    parser.add_argument("data", help="link or text to encode")
    parser.add_argument("--out", default="qr.png")
    parser.add_argument("--color", default="#111111")
    parser.add_argument("--background", default="#f5f4f0")
    args = parser.parse_args()

    make_qr(args.data, args.color, args.background).save(args.out)
    print(f"✓ Saved {args.out}  (scan it with your phone camera to test)")


if __name__ == "__main__":
    main()
