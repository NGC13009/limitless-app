#!/usr/bin/env python3
"""仅使用无穷符号图形构建启动器图标。

网站素材（assets-src/icon-512.png）还包含顶部的小涂鸦、手写词和划线。应用图标有意只使用无穷符号图层：res/drawable-nodpi/logo_infinity.png。旧版图标使用纸面背景；自适应图标的前景保持透明，背景色由自适应图标 XML 中的纸面背景色提供。
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "res", "drawable-nodpi", "logo_infinity.png")
PAPER = (0xEF, 0xEF, 0xEF, 0xFF)

# 108dp 自适应画布（mdpi..xxxhdpi）。
ADAPTIVE_DENSITIES = {
    "mdpi": 108,
    "hdpi": 162,
    "xhdpi": 216,
    "xxhdpi": 324,
    "xxxhdpi": 432,
}
# 旧版启动器位图，48dp..192dp。
LEGACY_DENSITIES = {
    "mdpi": 48,
    "hdpi": 72,
    "xhdpi": 96,
    "xxhdpi": 144,
    "xxxhdpi": 192,
}

# 在自适应画布上，可见部分是中央的 72dp，而安全区大约为 66dp 见方。
# 宽 58dp 的标记保持在安全区内，并且在应用启动器遮罩后仍然足够醒目。
ADAPTIVE_MARK_WIDTH_DP = 58.0
LEGACY_MARK_WIDTH_RATIO = 0.78


def mark():
    image = Image.open(SOURCE).convert("RGBA")
    return image.crop(image.getchannel("A").getbbox())


def resized_mark(source_mark, target_width):
    scale = target_width / source_mark.width
    target_height = max(1, round(source_mark.height * scale))
    return source_mark.resize((max(1, round(target_width)), target_height), Image.LANCZOS)


def on_paper(mark_image):
    canvas = Image.new("RGBA", mark_image.size, PAPER)
    canvas.alpha_composite(mark_image)
    return canvas


def main():
    source_mark = mark()

    for density, canvas_size in ADAPTIVE_DENSITIES.items():
        target_width = canvas_size * ADAPTIVE_MARK_WIDTH_DP / 108.0
        glyph = resized_mark(source_mark, target_width)
        canvas = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
        x = (canvas_size - glyph.width) // 2
        y = (canvas_size - glyph.height) // 2
        canvas.alpha_composite(glyph, (x, y))
        path = os.path.join(ROOT, "res", "drawable-" + density,
                            "ic_launcher_foreground.png")
        canvas.save(path)

    for density, size in LEGACY_DENSITIES.items():
        glyph = resized_mark(source_mark, size * LEGACY_MARK_WIDTH_RATIO)
        canvas = Image.new("RGBA", (size, size), PAPER)
        x = (size - glyph.width) // 2
        y = (size - glyph.height) // 2
        canvas.alpha_composite(glyph, (x, y))
        path = os.path.join(ROOT, "res", "mipmap-" + density, "ic_launcher.png")
        canvas.convert("RGB").save(path)

    preview = Image.new("RGBA", (512, 512), PAPER)
    glyph = resized_mark(source_mark, 512 * LEGACY_MARK_WIDTH_RATIO)
    preview.alpha_composite(glyph,
                            ((512 - glyph.width) // 2, (512 - glyph.height) // 2))
    preview.convert("RGB").save(os.path.join(ROOT, "assets-src", "icon-infinity-512.png"))
    print("wrote infinity-only launcher icons")


if __name__ == "__main__":
    main()
