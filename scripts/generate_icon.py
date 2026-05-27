"""Generate FlashCap application icon."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ICON_PATH = ROOT / "installer" / "assets" / "icon.ico"


def _draw_icon(size: int) -> Image.Image:
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    margin = max(2, size // 8)
    radius = max(4, size // 6)
    draw.rounded_rectangle(
        (margin, margin, size - margin, size - margin),
        radius=radius,
        fill="#1e1e2e",
    )
    inner_margin = margin + max(2, size // 10)
    draw.rounded_rectangle(
        (inner_margin, inner_margin, size - inner_margin, size - inner_margin),
        radius=max(3, radius - 2),
        fill="#89b4fa",
    )
    return image


def main() -> None:
    ICON_PATH.parent.mkdir(parents=True, exist_ok=True)
    sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
    images = [_draw_icon(size) for size, _ in sizes]
    images[0].save(ICON_PATH, format="ICO", sizes=sizes)
    print(f"Icon saved: {ICON_PATH}")


if __name__ == "__main__":
    main()
