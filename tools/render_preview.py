#!/usr/bin/env python3
"""渲染 SplashView 的近似效果，用于设计预览。

镜像 SplashView.java 使用的时间轴、逐层缓动与遮罩：四层原始美术图层通过遮罩逐步显露，无穷符号则按照测量得到的顺序图以一笔连续笔画展开。它仅作为设计辅助工具，不会编译进 APK。美术图层来自网站自己的 logo（assets-src/icon-512.png），重新着色为应用配色（#EFEFEF 纸面背景上的 #1E1E1E 墨迹）。

时间轴（必须与 SplashView.java 一致）：

    doodle     30 ..  310    280 ms   线性
    infinity  190 ..  790    600 ms   温和缓入缓出（两端 0.6x，中段 1.2x）
    word      700 .. 1550    850 ms   线性，与无穷符号重叠 90 ms
    swash    1430 .. 1740    310 ms   线性，与手写词重叠 120 ms
    INTRO    1750 ms                  （划线在淡出前 10 ms 结束）

加载态（必须与 SplashView.java 和 MainActivity.java 一致）：
开屏结束后，首次页面加载串行启动（开屏期间不会运行 WebView 加载）。随后开屏在 INTRO_MS 之后的 t ms 内显示轻量加载态：涂鸦、手写词和划线在 300 ms 内溶解，原始无穷符号从 logo 位置滑到视图中心，并在 480 ms 内缩至 92%，然后以每 1500 ms 一圈顺时针旋转，直到页面就绪。它每帧只绘制一张位图（这里不使用开屏的显露图层），因此在 WebView 加载期间仍保持流畅。预览复现 `render_loading_frame(t_ms)`；加载 t = 0 等于开屏末帧。

无穷符号笔画使用“两端慢、中间快”的曲线，当前时长为 600 ms（旧值为 1200 ms，速度翻倍），保持相同曲线、柔边和顺序图。曲线为

    p(t) = 0.6 t + 0.4 (3 t^2 - 2 t^3)

导数为 0.6 + 2.4 t (1 - t)：两端平均速度的 0.6x，中间 1.2x（单调；速度积分为 1：p(0)=0、p(1)=1，而 p 本身的积分为 0.5）。只有无穷符号的进度进行缓动；涂鸦、手写词和划线保持线性。当前使用 INFINITY 190+600、WORD_START 700、SWASH_START 1430、INTRO_MS 1750（后续时间点相应提前 600 ms；其余图层保持原有持续时长以及 120/90/120 ms 的重叠）；柔边保持 0.050。配合面积均匀顺序图，缓动后的进度是平滑的单峰逐帧负载；窗口减半会使逐帧负载翻倍，并使 60 fps 下的淡入帧数减半。
顺序图为同一张面积均匀图（sha256 1c4f493a...）：笔从交叉点前方 28 px 的 NE 臂起笔，并在回程经过时写出 X。

无穷符号笔画几何（见 make_infinity_order.py）：
笔从交叉点前方 28 px 的 NE 臂起笔，绕过右环，在回程时穿过交叉点 X，再绕过左环，再次穿过交叉点，沿 NE 臂收回起点。所有显露出来的像素仍然来自 splash_infinity.png。

无穷符号契约（与 SplashView 一致，见 make_infinity_order.py）：
顺序图是一张 512x512 的不透明 PNG，R 通道为 16 位墨迹顺序的高字节，G 通道为低字节；B 为 0。像素的顺序为 ``(R + G/256)/255``，表示沿笔画的累计墨迹面积比例（0..1），而不是弧长比例。设 ``F = INFINITY_REVEAL_FEATHER``，则笔画进度为 p 时像素不透明度为

    clamp((p - (1 - F) * order) / F, 0, 1)

(1 - F) 系数移动了前沿，使最后一条柔边带恰好在 p = 1 时淡出完成。若使用 ``(p - order) / F``，p -> 1 时柔边仍处于半淡状态，而 p >= 1 会直接绘制完整位图，导致末帧跳变。SplashView 的 ColorMatrix 携带相同系数：R 系数 ``-(1 - F) / F``，G 系数 ``-(1 - F) / (256 * F)``，偏置 ``255 * p / F``。仅含 R 通道的顺序图（所有位置 R == G）也会被接受并按 R/255 读取，与 SplashView 中的自动检测一致。

``main() --order-map PATH`` 使用另一个顺序图（例如旧的交叉点起笔顺序图或原型）渲染而不改动 res/；默认使用随包发布的 res/drawable-nodpi/splash_infinity_order.png。
"""
import argparse
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "preview")
os.makedirs(OUT, exist_ok=True)

BG = (0xEF, 0xEF, 0xEF)
ARTBOARD = 512

# 各显露窗口，单位为 ms。涂鸦/手写词/划线线性推进；
# 只有无穷符号笔画使用缓动（见 ease_in_out）。
INTRO_MS = 1750.0
DOODLE_START, DOODLE_DUR = 30.0, 280.0
INFINITY_START, INFINITY_DUR = 190.0, 600.0
WORD_START, WORD_DUR = 700.0, 850.0
SWASH_START, SWASH_DUR = 1430.0, 310.0

# 无穷符号笔画的柔和前沿，以无穷符号进度（0..1）的比例表示。
# 当前 600 ms 窗口上使用 0.050：在缓动峰值速度（1.2x）下为
# 0.050 * 600 / 1.2 = 25 ms，即 60 fps 下 1.5 帧（120 fps 下 3.0 帧），
# 淡入带覆盖 0.050 / (1 - 0.050) 的墨迹面积。
# 必须与 SplashView.INFINITY_REVEAL_FEATHER 一致。
INFINITY_FEATHER = 0.050

# 加载态（必须与 SplashView.java 一致）。时间单位为 INTRO_MS 之后的
# ms；无穷符号在屏幕空间中围绕其位图的 alpha 加权中心旋转
# （SplashView.computeInfinityPivot）。
LOADING_DISSOLVE_MS = 300.0
LOADING_MOVE_MS = 480.0
LOADING_SPIN_PERIOD_MS = 1500.0
LOADING_INFINITY_SCALE = 0.92

DOODLE_BOX = (73.0, 33.0, 313.0, 79.0)
SWASH_BOX = (136.0, 428.0, 471.0, 490.0)

# 手写词各部件：x0、y0、x1、y1、方向（0 垂直，1 水平）、相对时长。
# 权重按笔迹路径长度分配；每个部件先扫过自己的框一次，随后填满该框。
# 必须与 SplashView.WORD_PARTS 一致。
WORD_PARTS = [
    (53.0, 310.0, 72.0, 431.0, 0.0, 1.15),    # 字母 l
    (100.0, 375.0, 110.0, 423.0, 0.0, 0.80),  # 字母 i
    (106.0, 349.0, 115.0, 361.0, 1.0, 0.25),  # i 的点
    (139.0, 375.0, 184.0, 421.0, 1.0, 1.40),  # 字母 m
    (207.0, 378.0, 223.0, 433.0, 0.0, 0.80),  # 字母 i
    (219.0, 356.0, 225.0, 363.0, 1.0, 0.25),  # i 的点
    (241.0, 357.0, 276.0, 427.0, 0.0, 1.00),  # 字母 t
    (289.0, 321.0, 305.0, 424.0, 0.0, 1.00),  # 字母 l
    (318.0, 372.0, 354.0, 421.0, 1.0, 1.10),  # 字母 e
    (374.0, 372.0, 411.0, 419.0, 1.0, 0.90),  # 字母 s
    (408.0, 375.0, 452.0, 427.0, 1.0, 0.90),  # 字母 s
]
TOTAL_WORD_WEIGHT = sum(part[5] for part in WORD_PARTS)

# 开屏中四个美术图层的顺序（从底到顶）。
LAYER_NAMES = ("splash_doodle", "splash_infinity", "splash_word", "splash_swash")


def load_layer(name):
    return Image.open(os.path.join(ROOT, "res", "drawable-nodpi", name + ".png")).convert("RGBA")


LAYERS = {name: load_layer(name) for name in LAYER_NAMES}


def _infinity_pivot():
    """无穷符号在以画板像素表示的画板坐标中的 alpha 加权中心。"""
    a = np.asarray(LAYERS["splash_infinity"], dtype=np.float32)[..., 3]
    total = float(a.sum())
    if total <= 0.0:
        return ARTBOARD / 2.0, ARTBOARD / 2.0
    xs = np.arange(ARTBOARD, dtype=np.float32)[None, :] + 0.5
    ys = np.arange(ARTBOARD, dtype=np.float32)[:, None] + 0.5
    return float((a * xs).sum() / total), float((a * ys).sum() / total)


# 与 SplashView.infinityPivotX/Y 一致（由同一素材计算），
# 也必须与 tools/verify_splash_pacing.py 中的独立计算一致。
INFINITY_PIVOT = _infinity_pivot()

# 16 位显露顺序：R = 高字节，G = 低字节。当所有位置 R == G 时，
# 该图是仅含 R 通道的顺序图，顺序为 R/255（SplashView 也以同样方式自动检测）；
# 否则 order = (R + G/256) / 255。
ORDER_PATH = os.path.join(ROOT, "res", "drawable-nodpi", "splash_infinity_order.png")


def load_order_map(path):
    """把顺序图 PNG 解码为（顺序数组，模式字符串）。"""
    image = Image.open(path)
    r = np.array(image.getchannel("R"), dtype=np.float32)
    g = np.array(image.getchannel("G"), dtype=np.float32)
    if np.array_equal(r, g):
        return r / 255.0, "R-only"
    return (r + g / 256.0) / 255.0, "R+G 16-bit"


ORDER, ORDER_MODE = load_order_map(ORDER_PATH)


def reveal(elapsed, start, duration):
    """线性显露进度：开始时为 0，到 start + duration 之后为 1。

    涂鸦、手写词和划线直接使用该值；无穷符号笔画则用 ease_in_out() 包裹它。
    """
    if elapsed <= start:
        return 0.0
    if elapsed >= start + duration:
        return 1.0
    return (elapsed - start) / duration


def ease_in_out(t):
    """仅用于无穷符号笔画的温和缓入缓出：
    p(t) = 0.6 t + 0.4 (3 t^2 - 2 t^3)，导数 0.6 + 2.4 t (1 - t)：
    两端为平均速度的 0.6x，中间为 1.2x，单调，且速度积分为 1（p(0)=0、p(1)=1，
    因此 t = 1 时仍到达完整笔画；p 本身的积分为 0.5）。用户要求
    “两端慢、中间快”；smoothstep（两端 0、中段 1.5x）会把最快、
    最粗糙的帧放在右环底部 / SE 臂。必须与 SplashView.easeInOut() 一致。"""
    smooth = t * t * (3.0 - 2.0 * t)
    return 0.6 * t + 0.4 * smooth


def progress_mask(box, horizontal, progress, feather_fraction):
    x0, y0, x1, y1 = box
    mask = np.zeros((512, 512), dtype=np.float32)
    if progress <= 0:
        return mask
    start, end = (x0, x1) if horizontal else (y0, y1)
    span = end - start
    if span <= 0:
        return mask
    front = start + span * progress
    feather = max(2.0, span * feather_fraction)
    tail = max(start, front - feather)
    xs = np.arange(512)
    ys = np.arange(512)
    if horizontal:
        cols = np.clip((front - xs) / max(1e-6, front - tail), 0.0, 1.0)
        cols[xs <= tail] = 1.0
        cols[xs < x0] = 0.0
        cols[xs > x1] = 0.0
        mask[:] = cols[None, :]
        mask[(ys < y0) | (ys > y1), :] = 0.0
    else:
        rows = np.clip((front - ys) / max(1e-6, front - tail), 0.0, 1.0)
        rows[ys <= tail] = 1.0
        rows[ys < y0] = 0.0
        rows[ys > y1] = 0.0
        mask[:] = rows[:, None]
        mask[:, (xs < x0) | (xs > x1)] = 0.0
    return mask


# 每种手势都有一个遮罩函数，接收 0..1 的显露进度，返回 None（尚未开始）、
# 1.0（完全显露；SplashView 直接绘制原始位图）或 512x512 的不透明度遮罩。
# 将进度与时间分离，便于 tools/pacing_report.py 在与旧 smoothstep 设计对比时
# 以不同时间轴或进度曲线重新运行同一套遮罩。


def doodle_mask(progress):
    if progress <= 0.0:
        return None
    if progress >= 1.0:
        return 1.0
    return progress_mask(DOODLE_BOX, True, progress, 0.3)


def infinity_mask(progress, order=None, feather=None):
    """进度为 p 时面积顺序无穷符号笔画的不透明度遮罩。

    alpha = clamp((p - (1 - F) * order) / F, 0, 1)：(1 - F) 缩放移动了前沿，
    使最后一条柔边带恰好在 p = 1 时淡出完成。若使用 (p - order) / F，
    则 p -> 1 时柔边仍处于半淡状态，而 p >= 1 绘制完整位图会导致末帧跳变。
    """
    if progress <= 0.0:
        return None
    if progress >= 1.0:
        return 1.0
    order = ORDER if order is None else order
    feather = INFINITY_FEATHER if feather is None else feather
    return np.clip((progress - (1.0 - feather) * order) / feather, 0.0, 1.0)


def word_mask(progress, parts=WORD_PARTS, total_weight=TOTAL_WORD_WEIGHT):
    """手写词的遮罩；各部件按顺序扫过。"""
    if progress <= 0.0:
        return None
    if progress >= 1.0:
        return 1.0
    written = progress * total_weight
    consumed = 0.0
    mask = np.zeros((512, 512), dtype=np.float32)
    for x0, y0, x1, y1, direction, weight in parts:
        if written >= consumed + weight:
            mask[max(0, int(y0) - 1):min(512, int(y1) + 2),
                 max(0, int(x0) - 1):min(512, int(x1) + 2)] = 1.0
            consumed += weight
            continue
        local = (written - consumed) / weight
        if local > 0.0:
            horizontal = direction == 1.0
            part_mask = progress_mask((x0 - 1, y0 - 1, x1 + 1, y1 + 1),
                                      horizontal, local,
                                      0.3 if horizontal else 0.2)
            mask = np.maximum(mask, part_mask)
        break
    return mask


def swash_mask(progress):
    if progress <= 0.0:
        return None
    if progress >= 1.0:
        return 1.0
    return progress_mask(SWASH_BOX, True, progress, 0.06)


def layer_mask(name, elapsed):
    """elapsed ms 时某一图层的遮罩：None、1.0（完整）或 512x512 数组。"""
    if name == "splash_doodle":
        return doodle_mask(reveal(elapsed, DOODLE_START, DOODLE_DUR))
    if name == "splash_infinity":
        return infinity_mask(ease_in_out(reveal(elapsed, INFINITY_START, INFINITY_DUR)))
    if name == "splash_word":
        return word_mask(reveal(elapsed, WORD_START, WORD_DUR))
    if name == "splash_swash":
        return swash_mask(reveal(elapsed, SWASH_START, SWASH_DUR))
    raise KeyError(name)


def composite_masked(base, layer, mask):
    arr = np.array(layer, dtype=np.float32)
    arr[..., 3] = arr[..., 3] * np.clip(mask, 0.0, 1.0)
    masked = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    base.alpha_composite(masked)
    return base


def compose_artboard(elapsed, masks=None):
    """合成 elapsed ms 时的四个图层；masks 用于覆盖 layer_mask。"""
    art = Image.new("RGBA", (ARTBOARD, ARTBOARD), (0, 0, 0, 0))
    for name in LAYER_NAMES:
        mask = layer_mask(name, elapsed) if masks is None else masks[name]
        if mask is None:
            continue
        if isinstance(mask, (int, float)):
            art.alpha_composite(LAYERS[name])
        else:
            art = composite_masked(art, LAYERS[name], mask)
    return art


def render_frame(t_ms, art_px=640, canvas=(720, 1600), masks=None):
    elapsed = float(t_ms)
    art = compose_artboard(elapsed, masks)
    art = art.resize((art_px, art_px), Image.LANCZOS)
    w, h = canvas
    frame = Image.new("RGB", (w, h), BG)
    frame.paste(art, ((w - art_px) // 2, (h - art_px) // 2), art)
    return frame


def smoothstep(t):
    t = max(0.0, min(1.0, float(t)))
    return t * t * (3.0 - 2.0 * t)


def render_loading_frame(t_ms, art_px=640, canvas=(720, 1600)):
    """预览 SplashView 在开屏结束后 t ms 时的加载态。

    t = 0 复现 render_frame(INTRO_MS)：完整 logo 仍在屏幕上，
    无穷符号位于其 logo 位置且未旋转，溶解尚未开始。Java 代码使用相同常量
    和相同的 alpha 加权支点，因此预览与 APK 在过渡上保持一致；
    见 tools/verify_splash_pacing.py 的加载检查。
    """
    t = max(0.0, min(60000.0, float(t_ms)))
    w, h = canvas
    frame = Image.new("RGB", (w, h), BG)
    ox = (w - art_px) / 2.0
    oy = (h - art_px) / 2.0
    scale = art_px / float(ARTBOARD)

    # 涂鸦、手写词和划线在 LOADING_DISSOLVE_MS 内溶解。
    keep = 1.0 - smoothstep(t / LOADING_DISSOLVE_MS)
    if keep > 0.004:
        for name in ("splash_doodle", "splash_word", "splash_swash"):
            layer = LAYERS[name].resize((art_px, art_px), Image.LANCZOS)
            arr = np.asarray(layer, dtype=np.uint8).copy()
            arr[..., 3] = np.round(arr[..., 3].astype(np.float32) * keep).astype(np.uint8)
            faded = Image.fromarray(arr, "RGBA")
            frame.paste(faded, (int(round(ox)), int(round(oy))), faded)

    # 无穷符号滑到视图中心并顺时针旋转
    # （SplashView 使用 canvas.rotate(+angle)，在屏幕上是顺时针；
    # PIL 为逆时针旋转，因此角度取负）。
    move = smoothstep(t / LOADING_MOVE_MS)
    px, py = INFINITY_PIVOT
    from_x = ox + px * scale
    from_y = oy + py * scale
    cx = from_x + (w * 0.5 - from_x) * move
    cy = from_y + (h * 0.5 - from_y) * move
    spin_scale = scale * (1.0 + (LOADING_INFINITY_SCALE - 1.0) * move)
    angle = 360.0 * ((t % LOADING_SPIN_PERIOD_MS) / LOADING_SPIN_PERIOD_MS)
    inf_px = max(1, int(round(ARTBOARD * spin_scale)))
    inf = LAYERS["splash_infinity"].resize((inf_px, inf_px), Image.LANCZOS)
    actual_scale = inf_px / float(ARTBOARD)
    inf_rot = inf.rotate(-angle, resample=Image.BICUBIC,
                         center=(px * actual_scale, py * actual_scale))
    frame.paste(inf_rot,
                (int(round(cx - px * actual_scale)),
                 int(round(cy - py * actual_scale))), inf_rot)
    return frame


def main(argv=None):
    global ORDER, ORDER_MODE, ORDER_PATH
    parser = argparse.ArgumentParser(description="Render the splash design previews.")
    parser.add_argument("--order-map", default=ORDER_PATH,
                        help="infinity order map PNG (default: shipped res map)")
    args = parser.parse_args(argv)
    if os.path.abspath(args.order_map) != os.path.abspath(ORDER_PATH):
        ORDER, ORDER_MODE = load_order_map(args.order_map)
        ORDER_PATH = args.order_map

    # 一张完成的 logo 帧、一张分镜图，以及循环播放的开屏 GIF。
    render_frame(INTRO_MS, art_px=1180, canvas=(1296, 2880)).resize(
        (720, 1600), Image.LANCZOS).save(os.path.join(OUT, "splash-final.png"))

    # 覆盖全部四个笔画动作：涂鸦、NE 臂上的无穷符号起笔、
    # 回程穿过交叉点、左环、无穷符号收笔进入开头字母、
    # 手写词，以及划线。
    frames_t = [140, 300, 500, 620, 770, 900, 1200, 1500, 1730]
    stills = [render_frame(t, art_px=640, canvas=(720, 1600)) for t in frames_t]
    gap = 16
    sheet = Image.new("RGB", (720 * len(stills) + gap * (len(stills) - 1), 1600),
                      (225, 225, 225))
    for i, still in enumerate(stills):
        sheet.paste(still, (i * (720 + gap), 0))
    sheet.save(os.path.join(OUT, "splash-storyboard.png"))

    # 仅显示无穷符号笔画的近景分镜图，便于检查 NE 臂起笔、
    # 回程穿过交叉点以及收笔尾部。
    # 16 帧覆盖 190..790 ms：起笔 200-260，右环 / 交叉点
    # 300-550，左环 600-700，尾部 750-790。
    infinity_times = [200, 230, 260, 300, 340, 380, 420, 460,
                      490, 520, 550, 610, 660, 700, 750, 790]
    tile_w, tile_h = 720, 460
    cols = 4
    rows = (len(infinity_times) + cols - 1) // cols
    gap = 14
    close = Image.new("RGB", (cols * tile_w + (cols - 1) * gap,
                              rows * tile_h + (rows - 1) * gap), (225, 225, 225))
    draw = ImageDraw.Draw(close)
    for i, t in enumerate(infinity_times):
        frame = render_frame(t, art_px=640, canvas=(720, 1600))
        # 画面居中在 640 px；裁出无穷符号带（源空间
        # x 72..488，y 88..272）并留出少量边距。
        left = (720 - 640) // 2 + 90
        top = (1600 - 640) // 2 + 110
        crop = frame.crop((left, top, left + 520, top + 230)).resize(
            (tile_w, tile_h), Image.LANCZOS)
        x = (i % cols) * (tile_w + gap)
        y = (i // cols) * (tile_h + gap)
        close.paste(crop, (x, y))
        draw.text((x + 14, y + 10), "t = %d ms" % t, fill=(96, 96, 96))
    close.save(os.path.join(OUT, "splash-infinity-storyboard.png"))

    # 加载态分镜图：t = 0 是开屏末帧；
    # 手写词/涂鸦/划线溶解，无穷符号滑到中心，
    # 以每 1500 ms 一圈旋转，直到页面就绪。
    loading_times = [0, 150, 300, 450, 650, 900, 1300, 1700]
    tile_w, tile_h = 360, 800
    lcols = 4
    lrows = (len(loading_times) + lcols - 1) // lcols
    lgap = 14
    lsheet = Image.new("RGB", (lcols * tile_w + (lcols - 1) * lgap,
                              lrows * tile_h + (lrows - 1) * lgap), (225, 225, 225))
    ldraw = ImageDraw.Draw(lsheet)
    for i, t in enumerate(loading_times):
        frame = render_loading_frame(t, art_px=320, canvas=(360, 800))
        x = (i % lcols) * (tile_w + lgap)
        y = (i // lcols) * (tile_h + lgap)
        lsheet.paste(frame, (x, y))
        ldraw.text((x + 12, y + 8), "loading +%d ms" % t, fill=(96, 96, 96))
    lsheet.save(os.path.join(OUT, "splash-loading-storyboard.png"))

    # 完整加载一圈的 GIF（30 ms/帧）：溶解 + 滑移 + 旋转。
    lgif = []
    ldur = []
    t = 0.0
    while t <= LOADING_SPIN_PERIOD_MS + 0.5:
        lgif.append(render_loading_frame(t, art_px=320, canvas=(360, 800)))
        ldur.append(30)
        t += 30.0
    lgif[0].save(
        os.path.join(OUT, "splash-loading.gif"),
        save_all=True,
        append_images=lgif[1:],
        duration=ldur,
        loop=0,
        optimize=True,
        disposal=2,
    )

    # 每帧 30 ms 的循环 GIF（GIF 时间戳分辨率为 10 ms，
    # 因此 30 ms 步进在约 33 fps 下按真实时间播放，比 12 fps 更接近
    # 设备上的动态效果）。最后的完整帧停留 500 ms 后循环重新开始。
    fps = 1000.0 / 30.0
    gif_frames = []
    durations = []
    t = 0.0
    while t < INTRO_MS:
        gif_frames.append(render_frame(t, art_px=320, canvas=(360, 800)))
        durations.append(30)
        t += 1000.0 / fps
    gif_frames.append(render_frame(INTRO_MS, art_px=320, canvas=(360, 800)))
    durations.append(500)
    gif_frames[0].save(
        os.path.join(OUT, "splash.gif"),
        save_all=True,
        append_images=gif_frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print("wrote splash previews to", OUT, "(infinity order map: %s, feather %.3f, "
          "intro %.0f ms, GIF %d frames @ 30 ms; loading storyboard %d frames, "
          "loading GIF %d frames)" %
          (ORDER_MODE, INFINITY_FEATHER, INTRO_MS, len(gif_frames),
           len(loading_times), len(lgif)))
    print("order map:", os.path.relpath(ORDER_PATH, ROOT), ORDER_MODE,
          "sha256", __import__("hashlib").sha256(open(ORDER_PATH, "rb").read()).hexdigest())


if __name__ == "__main__":
    main()
