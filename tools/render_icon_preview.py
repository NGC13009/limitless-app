#!/usr/bin/env python3
"""渲染手绘矢量图标的四列三行预览图。"""
import io
import os

import cairosvg
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON_DIR = os.path.join(ROOT, "assets-src", "icons")
OUT = os.path.join(ICON_DIR, "icons-preview.png")
PAPER = (0xEF, 0xEF, 0xEF)
LABEL = (0x66, 0x66, 0x66)

ICONS = [
    ("menu", "ic_menu"),
    ("home", "ic_menu_home"),
    ("refresh", "ic_menu_refresh"),
    ("share", "ic_menu_share"),
    ("copy", "ic_menu_copy"),
    ("browser", "ic_menu_browser"),
    ("about", "ic_menu_about"),
    ("exit", "ic_menu_exit"),
    ("settings", "ic_settings"),
    ("close", "ic_close"),
    ("chevron_right", "ic_chevron_right"),
    ("back", "ic_back"),
]


def font(size=12):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def main():
    cell_w, cell_h = 180, 180
    sheet = Image.new("RGB", (cell_w * 4, cell_h * 3), PAPER)
    draw = ImageDraw.Draw(sheet)
    icon_size = 96
    label_font = font()
    for index, (label, resource) in enumerate(ICONS):
        col, row = index % 4, index // 4
        x = col * cell_w
        y = row * cell_h
        png = cairosvg.svg2png(url=os.path.join(ICON_DIR, resource + ".svg"),
                               output_width=icon_size, output_height=icon_size)
        icon = Image.open(io.BytesIO(png)).convert("RGBA")
        sheet.paste(icon, (x + (cell_w - icon_size) // 2, y + 22), icon)
        bbox = draw.textbbox((0, 0), label, font=label_font)
        text_width = bbox[2] - bbox[0]
        draw.text((x + (cell_w - text_width) // 2, y + 132), label,
                  font=label_font, fill=LABEL)
    sheet.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
