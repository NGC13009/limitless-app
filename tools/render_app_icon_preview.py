#!/usr/bin/env python3
"""渲染仅含无穷符号的应用图标三联预览图。"""
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "preview", "icon-preview.png")
PAPER = (0xEF, 0xEF, 0xEF)
BACKDROP = (0xD4, 0xD4, 0xD4)
CELL = 432
ICON = 256


def cjk_font(size):
    for path in (
        "/system/fonts/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ):
        if os.path.exists(path):
            return ImageFont.truetype(path, size, index=2)
    return ImageFont.load_default()


def rounded_mask(size, radius):
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    return mask


def circle_mask(size):
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size - 1, size - 1), fill=255)
    return mask


def legacy_icon():
    return Image.open(os.path.join(ROOT, "res", "mipmap-xxxhdpi", "ic_launcher.png")).convert("RGB")


def adaptive_visible():
    """合成 108dp 自适应画布，并裁出中央可见的 72dp 区域。"""
    foreground = Image.open(os.path.join(
        ROOT, "res", "drawable-xxxhdpi", "ic_launcher_foreground.png")).convert("RGBA")
    background = Image.new("RGBA", foreground.size, PAPER + (255,))
    background.alpha_composite(foreground)
    side = foreground.width
    crop_side = round(side * 72 / 108)
    inset = (side - crop_side) // 2
    return background.crop((inset, inset, inset + crop_side, inset + crop_side))


def main():
    canvas = Image.new("RGB", (CELL * 3, CELL), BACKDROP)
    draw = ImageDraw.Draw(canvas)
    label_font = cjk_font(20)

    panels = [
        ("旧版方形图标", legacy_icon().resize((ICON, ICON), Image.LANCZOS)),
        ("自适应 · 圆形遮罩", None),
        ("自适应 · 圆角遮罩", None),
    ]

    visible = adaptive_visible().resize((ICON, ICON), Image.LANCZOS)
    for index, (label, icon) in enumerate(panels):
        x0 = index * CELL
        if icon is None:
            icon = visible.copy()
            icon.putalpha(circle_mask(ICON) if index == 1
                          else rounded_mask(ICON, 56))
        else:
            icon = icon.convert("RGBA")
        x = x0 + (CELL - ICON) // 2
        y = 64
        canvas.paste(icon, (x, y), icon)
        bbox = draw.textbbox((0, 0), label, font=label_font)
        text_width = bbox[2] - bbox[0]
        draw.text((x0 + (CELL - text_width) // 2, y + ICON + 44), label,
                  font=label_font, fill=(0x44, 0x44, 0x44))

    canvas.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
