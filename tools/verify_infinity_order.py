#!/usr/bin/env python3
"""校验 16 位显露顺序图及其墨迹面积节奏。

顺序图契约由 tools/make_infinity_order.py 定义：与美术图同一画板上的
512x512 不透明 PNG，R = 高字节，G = 低字节，B = 0，A = 255，
order = (R + G / 256) / 255。顺序是画笔原始到达值的纯 alpha 加权墨迹面积
CDF，范围覆盖 0..1。笔画落在距交叉点 28 px 的 NE 臂上：
起笔圆帽只预画交叉点圆盘的 NE 短段（约 904 alpha 加权像素中的约 99 个），
交叉点 X 由回程连续写出，收笔段几乎不增加墨迹（约 6 px 的 NE 晚出缺口是
最后出现的墨迹）。顺序图与回放时间轴无关。

本脚本端到端检查随包发布的资源：

  * 契约：尺寸、不透明度、B = 0，以及 16 位 R+G 数据；
  * 顺序语义：每个核心墨迹像素都被圆形画笔覆盖，存储的顺序与原始到达值的
    alpha 加权墨迹面积 CDF 一致，并且相对到达值单调；
  * 每个 1% 顺序区间包含相等墨迹质量；
  * 几何：起笔圆帽是 NE 臂上的一小块墨迹，交叉点圆盘只有少量预画短段，
    回程墨迹至少分散在连续三个 60 fps 帧中（当前 500-533 ms），
    NE 晚出缺口很小；
  * 使用随包发布的当前时间轴检查 60/120 fps 节奏：INFINITY 从 190 ms 开始并
    持续 600 ms，进度使用温和混合
    p(u) = 0.6*u + 0.4*u*u*(3 - 2*u)（两端 0.6x，中间 1.2x；导数
    0.6 + 2.4*u*(1 - u)）；其他图层保持线性；柔边 f = 0.050；
    偏移前沿 alpha = clamp((progress - (1 - f) * order) / f, 0, 1)，
    progress >= 1 时绘制原始位图。时间轴为 30+280 / 190+600 /
    700+850 / 1430+310 / INTRO 1750；
  * 整段柔度与“无热点”：
      - 最快处淡入 F*D/v_peak = 0.050*600/1.2 = 25 ms = 60 fps 下 1.5 帧 /
        120 fps 下 3.0 帧，每一帧的 F/dp 至少为 1.45 帧 @60 / 2.9 帧 @120；
      - 单一平滑峰值：60 fps 开头 27.9/191.2/415.2/571.8/610.6/646.6，
        500 ms 处峰值 870.0（可见均值 670.2，比值 1.30），尾部
        639.6/603.1/557.6/366.4/152.4/12.1 位于 716.7..800 ms；120 fps 峰值
        435.0 位于 491.7 ms；主体 295-670 ms 邻帧比值 1.00..1.01；
      - 质心推进（60 fps 310-670 ms：最大 30.3 px/帧，稳定中位数
        26.2；120 fps 最大 15.3，稳定中位数 13.1）没有尖峰：
        过渡最大值 / 稳定中位数 <= 1.25，+-2 邻帧比值 <= 1.35；
      - 区域峰值（60 fps）：右环底部 849.6，SE 臂 835.9，橙色圆圈
        865.2，左环顶部 852.8——全都 <= 870，彼此相差在 4% 以内，
        且 <= 全局峰值的 1.07 倍 / <= 可见均值的 1.28 倍；
      - 没有任何一帧把新墨迹分裂成多个团块（delta > 0.02，
        团块质量 > 20，8 连通）；
  * 完成：进度 1 时遮罩完全变为不透明（缺口为 0），并与 progress >= 1 的
    原始位图帧一致，因此末帧就是原始美术图。

普通前沿 alpha = clamp((progress - order) / f, 0, 1) 只作为对照报告：
它在进度 1 时最后一条柔边仍在淡入，完成帧会一步补上剩余部分。只检查
偏移后的映射。

这些检查针对随包发布的当前时间轴校准；旧的基线按预期会失败：
  * 旧的 smoothstep 时间轴（190+1080，smoothstep 1.5x，F=0.040）无法通过柔度 /
    热点检查（淡入 1.73 帧，峰值 597.9，橙色圆圈 597.0，推进比值 1.25+），
    尽管顺序图相同；
  * 旧的交叉点起笔顺序图（``--start crossing`` 搭配
    一张旧的交叉点起笔顺序图）仍会复现
    预画 X、多团块帧和质心尖峰（并且无法通过几何检查），无论在
    哪种时间轴下。

``--skip-geometry`` 为旧版顺序图完全跳过几何检查。

在项目根目录运行：
    python3 tools/verify_infinity_order.py
    python3 tools/verify_infinity_order.py --frames
    # 在随包顺序图上回放旧的 smoothstep 时间轴：必须无法通过当前检查
    python3 tools/verify_infinity_order.py --duration-ms 1080 --feather 0.040 \
        --ease smoothstep
    # 旧的交叉点起笔顺序图：必须失败（多团块、推进尖峰……）
    python3 tools/verify_infinity_order.py --start crossing \
        --order scratch/round2/order_crossing.png
    # 旧的交叉点起笔顺序图 + 线性时间轴
    python3 tools/verify_infinity_order.py --start crossing \
        --order scratch/round2/order_crossing.png \
        --duration-ms 1080 --feather 0.030 --ease linear
"""
import argparse
import hashlib
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_infinity_order as order_tool  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "res", "drawable-nodpi", "splash_infinity.png")
ORDER = os.path.join(ROOT, "res", "drawable-nodpi", "splash_infinity_order.png")
ARTBOARD = 512

# 随包发布的当前时间轴：SplashView.INFINITY_START / INFINITY_DURATION /
# INFINITY_REVEAL_FEATHER 配合温和混合的无穷符号进度
# p(u) = 0.6*u + 0.4*(3*u^2 - 2*u^3)（两端 0.6x，中间 1.2x）；其他
# 图层保持线性。时间轴：DOODLE 30+280 / INFINITY 190+600 /
# WORD 700+850 / SWASH 1430+310 / INTRO 1750。
START_MS = 190.0
DURATION_MS = 600.0
FEATHER = 0.050
EASE = "blend"
TIMELINE = "30+280 / 190+600 / 700+850 / 1430+310 / INTRO 1750"
BINS = 100

# 几何检查（顺序图本身未变）。
CROSSING_RADIUS = 17.0
NE_GAP_BOX = (250, 290, 150, 210)   # x0、x1、y0、y1：NE 晚出缺口区域
PREPAINT_LIMIT = 110.0              # 起笔圆帽落在交叉点圆盘内的墨迹
NE_GAP_LIMIT = 10.0                 # NE 缺口中顺序 > 0.85 的墨迹
CROSSING_FRAME_MASS = 3.0           # 计入统计的逐帧回程圆盘墨迹
CROSSING_MIN_FRAMES_60 = 3          # 当前：三个 60 fps 帧（500-533 ms）
CROSSING_MIN_FRAMES_120 = 6         # 当前：六个 120 fps 帧（491.7-533 ms）
CROSSING_MAX_SHARE_60 = 0.65        # 单帧占圆盘墨迹的最大比例
CROSSING_MAX_SHARE_120 = 0.35
CENTROID_MAX_OVER_MEDIAN = 1.25     # 过渡峰值的质心推进 / 稳定段中位数
CENTROID_LOCAL_MAX = 1.35           # 逐帧推进与 +-2 邻帧的比值

# 整段柔度与“无热点”上限（当前速度为旧值的 2 倍）。
FADE_MIN_FRAMES_60 = 1.45           # 逐帧 F/dp 与 F*D/v_peak，60 fps
FADE_MIN_FRAMES_120 = 2.9           # 120 fps 下相同
PEAK_LIMIT_60 = 880.0               # 60 fps 的逐帧新墨迹峰值；120 fps
                                    # 上限按 60/fps 缩放（440 -> 实际 435.0）
PEAK_OVER_MEAN_MAX = 1.35           # 峰值 / 可见均值（实际 1.28；
                                    # 旧 smoothstep 基线为 1.52）
ROI_SPECS = (                       # （名称，x0，x1，y0，y1）包含端点，源空间
    ("right loop bottom", 330, 440, 200, 280),
    ("SE arm", 270, 350, 195, 250),
    ("orange circle", 269, 476, 165, 312),
    ("left loop top", 117, 250, 107, 180),
)
ROI_PEAK_LIMIT_60 = 880.0           # 60 fps 下各区域逐帧峰值
ROI_SPREAD_MAX = 0.05               # 四个区域之间的 (max - min) / max
ROI_OVER_GLOBAL_PEAK_MAX = 1.07     # 任一区域峰值 / 全局峰值
ROI_OVER_MEAN_MAX = 1.30            # 任一区域峰值 / 可见均值（实际 1.291）
BODY_WINDOW_FRAC = (0.175, 0.80)    # 单峰曲线的平滑主体
BODY_LOCAL_MIN = 0.98               # 主体帧 / +-2 邻帧中位数
BODY_LOCAL_MAX = 1.02

# 帧分类阈值（alpha 加权质量）。低于 VISIBLE_MASS 的帧是开头/尾部
# 尘埃；MEANINGFUL_MASS 是动画明显稳定下来的位置（60 fps 下 1400 ms 处
# 约 3 质量的完成帧）。
VISIBLE_MASS = 0.5
MEANINGFUL_MASS = 5.0

# 多团块检测：一帧中的新墨迹，按原型相同方式阈值化。
COMPONENT_THRESHOLD = 0.02
COMPONENT_MIN_MASS = 20.0

YY, XX = np.mgrid[0:ARTBOARD, 0:ARTBOARD]


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ease_progress(u, ease):
    u = min(max(float(u), 0.0), 1.0)
    if ease == "blend":
        return 0.6 * u + 0.4 * u * u * (3.0 - 2.0 * u)
    if ease == "smoothstep":
        return u * u * (3.0 - 2.0 * u)
    return u


def peak_slope(ease):
    """无穷符号缓动的最大 d(progress)/du（解析值）。"""
    if ease == "blend":
        return 1.2
    if ease == "smoothstep":
        return 1.5
    return 1.0


def connected_components(delta):
    """新墨迹的 8 连通团块；质量 > 20，alpha 变化 > 0.02。"""
    mask = delta > COMPONENT_THRESHOLD
    if not mask.any():
        return []
    ys, xs = np.where(mask)
    seen = np.zeros(mask.shape, dtype=bool)
    blobs = []
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        seen[y0, x0] = True
        stack = [(int(y0), int(x0))]
        pixels = []
        while stack:
            y, x = stack.pop()
            pixels.append((y, x))
            for dy in (-1, 0, 1):
                ny = y + dy
                if ny < 0 or ny >= ARTBOARD:
                    continue
                for dx in (-1, 0, 1):
                    nx = x + dx
                    if nx < 0 or nx >= ARTBOARD:
                        continue
                    if mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        py = np.array([p[0] for p in pixels])
        px = np.array([p[1] for p in pixels])
        mass = float(delta[py, px].sum())
        if mass > COMPONENT_MIN_MASS:
            blobs.append((mass, float(px.mean()), float(py.mean())))
    return blobs


def frame_detail(t, mass, delta):
    """一帧新墨迹的质心与团块（属于尘埃时返回 None）。"""
    if mass <= VISIBLE_MASS:
        return None
    return {
        "t": float(t),
        "mass": float(mass),
        "cx": float((delta * XX).sum() / mass),
        "cy": float((delta * YY).sum() / mass),
        "components": connected_components(delta),
    }


def simulate(effective_order, alpha, fps, start_ms, duration_ms, feather, ease,
             region_mask=None, roi_masks=None, details=False):
    """逐帧新墨迹质量：仅遮罩显露与渲染器显露两种口径。

    帧位于播放头的 vsync 栅格上（t = k * 1000 / fps）；缓动后的进度是
    clamp((t - start) / duration) 经过 blend / smoothstep / linear 曲线后的值。
    渲染器在 progress < 1 时绘制遮罩，progress >= 1 后绘制原始美术图，
    因此它的完成行会一次性铺下遮罩尚未显露的全部墨迹。返回行
    (t_ms, progress, mask_new, renderer_new, region_new)、进度 1 时遮罩
    缺口、该处仍低于 alpha 1 的墨迹像素数、按需生成的逐帧详情，以及提供
    ``roi_masks`` 时各 ROI 的新墨迹序列。``region_new`` 是 region_mask
    内的新墨迹（渲染器语义）。
    """
    step = 1000.0 / fps
    region_alpha = None if region_mask is None else alpha * region_mask
    roi_alpha = [] if roi_masks is None else [(name, alpha * mask)
                                              for name, mask in roi_masks]
    roi_series = {name: [] for name, _ in roi_alpha}
    previous = np.zeros_like(effective_order)
    rows = []
    details_out = []
    k = 0
    while True:
        t = k * step
        u = min(max((t - start_ms) / duration_ms, 0.0), 1.0)
        progress = ease_progress(u, ease)
        mask = np.clip((progress - effective_order) / feather, 0.0, 1.0)
        delta = np.maximum(mask - previous, 0.0)
        mask_new = float((alpha * delta).sum())
        region_new = float((region_alpha * delta).sum()) \
            if region_alpha is not None else 0.0
        if progress >= 1.0:
            renderer_delta = alpha * (1.0 - previous)
            renderer_new = float(renderer_delta.sum())
            if region_alpha is not None:
                region_new = float((region_alpha * (1.0 - previous)).sum())
            for name, masked_alpha in roi_alpha:
                roi_series[name].append(
                    float((masked_alpha * (1.0 - previous)).sum()))
            rows.append((t, progress, mask_new, renderer_new, region_new))
            if details:
                detail = frame_detail(t, renderer_new, renderer_delta)
                if detail is not None:
                    details_out.append(detail)
            deficit = float((alpha * (1.0 - mask)).sum())
            deficit_px = int(((alpha > 0.0) & (mask < 1.0)).sum())
            return (np.array(rows), deficit, deficit_px, details_out,
                    {name: np.array(series)
                     for name, series in roi_series.items()})
        rows.append((t, progress, mask_new, mask_new, region_new))
        for name, masked_alpha in roi_alpha:
            roi_series[name].append(float((masked_alpha * delta).sum()))
        if details:
            detail = frame_detail(t, mask_new, alpha * delta)
            if detail is not None:
                details_out.append(detail)
        previous = mask
        k += 1


def pacing_stats(rows, frames, fps, start_ms, duration_ms, feather, ease):
    """汇总可见显露、柔度、平滑度与交叉点情况。"""
    t = rows[:, 0]
    progress = rows[:, 1]
    mask_new = rows[:, 2]
    renderer_new = rows[:, 3]
    region_new = rows[:, 4]
    keep = progress > 0.0
    times = t[keep]
    renderer = renderer_new[keep]
    region = region_new[keep]
    visible = renderer > VISIBLE_MASS
    if not visible.any():
        raise SystemExit("no visible frame in the simulation")
    first = int(np.argmax(visible))
    last = len(renderer) - 1 - int(np.argmax(visible[::-1]))
    meaningful = np.where(renderer > MEANINGFUL_MASS)[0]
    last_meaningful = int(meaningful[-1]) if len(meaningful) else last
    peak_index = int(np.argmax(renderer))
    peak = float(renderer[peak_index])
    mean_visible = float(renderer[first:last + 1].mean())
    step = 1000.0 / fps
    # 交叉点：连续向该区域新增可见墨迹的帧。
    region_on = region > CROSSING_FRAME_MASS
    longest = current = 0
    for flag in region_on:
        current = current + 1 if flag else 0
        longest = max(longest, current)
    region_frames = [(float(times[i]), float(region[i]))
                     for i in range(len(region)) if region_on[i]]
    region_sum = float(region.sum())
    region_max = float(region.max()) if len(region) else 0.0
    # 相邻可见帧之间新墨迹的质心推进。
    advances = []
    for a, b in zip(frames[:-1], frames[1:]):
        if b["t"] - a["t"] > 1.5 * step:
            continue
        advances.append((b["t"], math.hypot(b["cx"] - a["cx"],
                                            b["cy"] - a["cy"])))
    steady = [d for tt, d in advances
              if start_ms + 0.1 * duration_ms <= tt <= start_ms + 0.9 * duration_ms]
    transit = [(tt, d) for tt, d in advances
               if start_ms + 0.4 * duration_ms <= tt <= start_ms + 0.75 * duration_ms]
    median = float(np.median(steady)) if steady else 0.0
    transit_peak = max(transit, key=lambda item: item[1]) if transit else (0.0, 0.0)
    multi = [(d["t"], d["components"]) for d in frames
             if len(d["components"]) > 1]
    # 局部推进跳变：每次稳定段推进与其 +-2 邻帧比较。
    adv_t = [tt for tt, _ in advances]
    adv_d = [dd for _, dd in advances]
    local_adv = []
    for i, tt in enumerate(adv_t):
        if not (start_ms + 0.1 * duration_ms <= tt <= start_ms + 0.9 * duration_ms):
            continue
        neighbours = [adv_d[j] for j in range(max(0, i - 2), min(len(adv_d), i + 3))
                      if j != i]
        if len(neighbours) >= 2:
            neighbour_median = float(np.median(neighbours))
            if neighbour_median > 0.0:
                local_adv.append((adv_d[i] / neighbour_median, tt))
    # 最快速处的淡入：解析值 F*D/v_peak，以及逐帧 F/dp。
    dps = []
    for a, b in zip(rows[:-1], rows[1:]):
        if b[1] < 1.0:
            dps.append(float(b[1] - a[1]))
    dps = [d for d in dps if d > 0.0]
    dp_max = max(dps) if dps else 0.0
    min_fade_frames = feather / dp_max if dp_max > 0.0 else float("inf")
    analytic_fade_ms = feather * duration_ms / peak_slope(ease)
    analytic_fade_frames = analytic_fade_ms * fps / 1000.0
    # 曲线主体：单一平滑峰值，相对 +-2 邻帧无噪声。
    body_lo = start_ms + BODY_WINDOW_FRAC[0] * duration_ms
    body_hi = start_ms + BODY_WINDOW_FRAC[1] * duration_ms
    body_ratios = []
    for i, d in enumerate(frames):
        if not (body_lo <= d["t"] <= body_hi):
            continue
        neighbours = [frames[j]["mass"] for j in range(max(0, i - 2),
                                                       min(len(frames), i + 3))
                      if j != i]
        if len(neighbours) >= 2:
            neighbour_median = float(np.median(neighbours))
            if neighbour_median > 0.0:
                body_ratios.append((d["mass"] / neighbour_median, d["t"]))
    masses = [d["mass"] for d in frames]
    peak_frame = int(np.argmax(masses)) if masses else 0
    up_ok = all(masses[i + 1] >= masses[i] - 0.5 for i in range(peak_frame))
    down_ok = all(masses[i + 1] <= masses[i] + 0.5
                  for i in range(peak_frame, len(masses) - 1))
    mask_active = mask_new[(progress > 0.0) & (progress < 1.0)]
    return {
        "times": times,
        "renderer": renderer,
        "region": region,
        "visible_frames": int(last - first + 1),
        "first_visible": float(renderer[first]),
        "first_visible_time": float(times[first]),
        "last_visible": float(renderer[last]),
        "last_visible_time": float(times[last]),
        "first_five": renderer[first:first + 5],
        "last_five": renderer[last - 4:last + 1],
        "head_ramp": bool(len(renderer[first:first + 4]) == 4
                          and np.all(np.diff(renderer[first:first + 4]) > 0.0)),
        "dead": int((renderer[first:last + 1] <= VISIBLE_MASS).sum()),
        "peak": peak,
        "peak_time": float(times[peak_index]),
        "peak_progress": float(progress[keep][peak_index]),
        "mean_visible": mean_visible,
        "ratio": peak / mean_visible,
        "peak_over_mean": peak / mean_visible,
        "last_meaningful_time": float(times[last_meaningful]),
        "last_meaningful_mass": float(renderer[last_meaningful]),
        "tail_after_meaningful": float(renderer[last_meaningful + 1:].sum()),
        "tail_after_visible": float(renderer[last + 1:].sum()),
        "head_before_visible": float(renderer[:first].sum()),
        "mask_frames": int(len(mask_active)),
        "mask_mean": float(mask_active.mean()),
        "mask_ratio": float(mask_active.max() / mask_active.mean()),
        "mask_min": float(mask_active.min()),
        "mask_p1": float(mask_new[progress >= 1.0][0]),
        "renderer_p1": float(renderer_new[progress >= 1.0][0]),
        "total": float(renderer.sum()),
        "region_run": int(longest),
        "region_frames": region_frames,
        "region_sum": region_sum,
        "region_max": region_max,
        "multi": multi,
        "advance_median": median,
        "advance_peak": transit_peak,
        "advance_ratio": (transit_peak[1] / median) if median > 0.0 else float("inf"),
        "advance_local_max": max(local_adv)[0] if local_adv else 0.0,
        "advance_local_time": max(local_adv)[1] if local_adv else 0.0,
        "advance_window": [(tt, d) for tt, d in advances
                           if start_ms + 0.4 * duration_ms <= tt
                           <= start_ms + 0.75 * duration_ms],
        "fade_ms_analytic": analytic_fade_ms,
        "fade_frames_analytic": analytic_fade_frames,
        "fade_dp_max": dp_max,
        "fade_frames_min": min_fade_frames,
        "body_local_min": min(body_ratios)[0] if body_ratios else 0.0,
        "body_local_max": max(body_ratios)[0] if body_ratios else 0.0,
        "body_local_max_t": max(body_ratios)[1] if body_ratios else 0.0,
        "unimodal": bool(up_ok and down_ok),
        "details": frames,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--order", default=ORDER,
                        help="order map to check (default: shipped map)")
    parser.add_argument("--source", default=SOURCE,
                        help="source artwork (default: splash_infinity.png)")
    parser.add_argument("--fps", type=float, nargs="+", default=[60.0, 120.0],
                        help="frame rates to simulate (default: 60 and 120)")
    parser.add_argument("--start-ms", type=float, default=START_MS)
    parser.add_argument("--duration-ms", type=float, default=DURATION_MS)
    parser.add_argument("--feather", type=float, default=FEATHER)
    parser.add_argument("--ease", choices=("blend", "smoothstep", "linear"),
                        default=EASE,
                        help="progress easing inside the infinity window "
                             "(default blend: 0.6t + 0.4 smoothstep, shipped; "
                             "smoothstep and linear are A/B modes)")
    parser.add_argument("--start", choices=("ne", "crossing", "top"),
                        default="ne",
                        help="stroke start used for the geometry checks "
                             "(default ne, shipped; crossing is "
                             "the old A/B geometry)")
    parser.add_argument("--frames", action="store_true",
                        help="print the per-frame series at the first fps")
    parser.add_argument("--skip-geometry", action="store_true",
                        help="skip regenerating the geometry and the area-CDF "
                             "match (for legacy or A/B maps)")
    args = parser.parse_args()

    failures = []
    check_count = [0]

    def check(ok, text):
        check_count[0] += 1
        print(("ok   " if ok else "FAIL ") + text)
        if not ok:
            failures.append(text)

    source = np.array(Image.open(args.source).convert("RGBA"))
    alpha = source[:, :, 3].astype(np.float64) / 255.0
    ink = alpha > 0.0
    ink_mass = float(alpha.sum())

    order_image = Image.open(args.order)
    rgba = np.array(order_image.convert("RGBA"))
    height, width = rgba.shape[:2]
    order = (rgba[:, :, 0].astype(np.float64)
             + rgba[:, :, 1].astype(np.float64) / 256.0) / 255.0
    high_precision_px = int((rgba[:, :, 0] != rgba[:, :, 1]).sum())

    print("source   %s  sha256 %s" % (os.path.relpath(args.source, ROOT),
                                      sha256(args.source)))
    print("order    %s  sha256 %s" % (os.path.relpath(args.order, ROOT),
                                      sha256(args.order)))
    print("timing   start %.0f ms, duration %.0f ms, feather %.3f, ease %s "
          "(%s), fps %s"
          % (args.start_ms, args.duration_ms, args.feather, args.ease,
             {"blend": "0.6t+0.4 smoothstep, ends 0.6x / middle 1.2x",
              "smoothstep": "1.5x middle, zero ends",
              "linear": "constant 1.0x"}[args.ease],
             " ".join("%g" % fps for fps in args.fps)))
    print("timeline %s (only infinity eased; other layers linear)" % TIMELINE)

    # --- 资源契约 -----------------------------------------------------------
    check(width == ARTBOARD and height == ARTBOARD,
          "map is 512x512 (got %dx%d)" % (width, height))
    check(bool((rgba[:, :, 3] == 255).all()),
          "map is opaque: A = 255 on every pixel")
    check(bool((rgba[:, :, 2] == 0).all()),
          "map has B = 0 on every pixel")
    check(high_precision_px > 0,
          "map carries the 16-bit R+G payload (G != R on %d pixels)"
          % high_precision_px)
    check(bool(np.isfinite(order).all()) and float(order.min()) >= 0.0
          and float(order.max()) <= 1.0,
          "decoded order is finite and inside [0, 1]")

    # --- 几何、起笔、交叉点与 NE 缺口语义 -----------------------------------
    return_disc = None
    return_mass = 0.0
    if not args.skip_geometry:
        path, cum, cross, cross_index, cross_positions, start_point, fit_info = \
            order_tool.prepare_stroke(ink, args.start)
        radius, left, right, valid = order_tool.measure_radius(
            path, cum, ink, cross_positions)
        xs, ys, raw, covered = order_tool.compute_arrivals(
            path, cum, radius, ink)
        weight = alpha[ys, xs]
        expected = order_tool.area_orders(raw, weight)
        region_order = order[ys, xs]
        region_ink = ink[ys, xs]
        core = region_ink & (source[ys, xs, 3] >= 128)
        core_uncovered = int((~covered & core).sum())
        fringe_uncovered = int((~covered & region_ink & ~core).sum())
        ink_covered = int((covered & region_ink).sum())
        cap_mass = float(weight[raw < 0.0].sum())
        print("geometry: start %s (%.2f, %.2f); crossing (%.2f, %.2f); "
              "stroke %.1f px, %d samples, half-width %.1f..%.1f px"
              % (args.start, start_point[0], start_point[1], cross[0], cross[1],
                 cum[-1], len(path),
                 radius.min() - order_tool.BRUSH_MARGIN,
                 radius.max() - order_tool.BRUSH_MARGIN))
        check(core_uncovered == 0,
              "brush covers every core ink pixel (alpha >= 128): %d / %d ink "
              "pixels reached, %d fringe pixels fall back to the nearest "
              "centre line"
              % (ink_covered, int(region_ink.sum()), fringe_uncovered))
        error = float(np.abs(expected - region_order).max())
        check(error <= 2e-5,
              "stored order matches the alpha-weighted ink-area CDF of raw "
              "arrival (max |error| %.2e, 16-bit step %.2e)"
              % (error, 1.0 / 65535.0))
        sorted_index = np.argsort(raw, kind="stable")
        monotone = bool(np.all(np.diff(region_order[sorted_index]) >= -1e-12))
        check(monotone, "stored order is monotone in raw arrival")

        print("start cap (raw < 0): %.1f mass = %.2f%% of the ink; raw arrival "
              "%.2f..%.2f px"
              % (cap_mass, 100.0 * cap_mass / ink_mass, raw.min(), raw.max()))
        check(0.02 * ink_mass <= cap_mass <= 0.08 * ink_mass,
              "opening cap is a modest dab, not the old crossing blob: %.1f "
              "mass (%.2f%% of ink)" % (cap_mass, 100.0 * cap_mass / ink_mass))

        raw_grid = np.full((ARTBOARD, ARTBOARD), np.nan)
        raw_grid[ys, xs] = raw
        disc = ink & (np.hypot(XX - cross[0], YY - cross[1])
                      <= CROSSING_RADIUS)
        disc_mass = float(alpha[disc].sum())
        pre_painted = float(alpha[disc & (raw_grid < 0.0)].sum())
        return_disc = disc & (raw_grid >= 0.0)
        return_mass = float(alpha[return_disc].sum())
        disc_order = order[disc]
        print("crossing disc (r <= %.0f): %.1f mass, order %.4f..%.4f; "
              "pre-painted (raw < 0) %.1f; return pass %.1f"
              % (CROSSING_RADIUS, disc_mass, disc_order.min(),
                 disc_order.max(), pre_painted, return_mass))
        check(pre_painted <= PREPAINT_LIMIT,
              "opening cap pre-paints only the NE stub of the crossing disc: "
              "%.1f of %.1f mass (limit %.0f)"
              % (pre_painted, disc_mass, PREPAINT_LIMIT))
        check(return_mass >= 0.75 * disc_mass,
              "the crossing disc is written on the return pass: %.1f of %.1f "
              "mass" % (return_mass, disc_mass))
        check(float(disc_order.max()) >= 0.30,
              "crossing disc orders span the return pass: %.4f..%.4f "
              "(old crossing-start map pre-painted X only reached ~0.04)"
              % (disc_order.min(), disc_order.max()))

        x0, x1, y0, y1 = NE_GAP_BOX
        gap = np.zeros_like(ink)
        gap[y0:y1 + 1, x0:x1 + 1] = ink[y0:y1 + 1, x0:x1 + 1]
        gap_mass = float(alpha[gap].sum())
        gap_late = float(alpha[gap & (order > 0.85)].sum())
        print("NE late-out gap (order > 0.85 in x %d..%d, y %d..%d): %.2f of "
              "%.1f mass" % (x0, x1, y0, y1, gap_late, gap_mass))
        check(gap_late <= NE_GAP_LIMIT,
              "NE late-out gap is negligible: %.2f mass (limit %.0f)"
              % (gap_late, NE_GAP_LIMIT))

    # --- 每个 1% 顺序区间相等墨迹质量 ---------------------------------------
    ink_order = order[ink]
    check(float(ink_order.min()) < 0.005 and float(ink_order.max()) > 0.995,
          "order spans 0..1 over the ink: %.6f..%.6f (ink mass %.1f)"
          % (ink_order.min(), ink_order.max(), ink_mass))
    bin_index = np.minimum((ink_order * BINS).astype(int), BINS - 1)
    bin_mass = np.bincount(bin_index, weights=alpha[ink], minlength=BINS)
    empty = int((bin_mass == 0.0).sum())
    ratio = float(bin_mass.max() / bin_mass.mean())
    check(empty == 0 and ratio <= 1.05,
          "%d order bins carry equal ink mass: %.1f..%.1f, mean %.1f, "
          "max/mean %.3f, empty %d"
          % (BINS, bin_mass.min(), bin_mass.max(), bin_mass.mean(), ratio,
             empty))

    # “无热点”检查使用的区域遮罩。
    roi_masks = []
    for name, x0, x1, y0, y1 in ROI_SPECS:
        mask = np.zeros((ARTBOARD, ARTBOARD), dtype=bool)
        mask[y0:y1 + 1, x0:x1 + 1] = True
        roi_masks.append((name, mask))

    # --- 显露节奏：检查偏移映射，普通映射仅作对照 ---------------------------
    print("pacing   new ink mass per frame (alpha-weighted source px)")
    print("         shifted (checked): alpha = clamp((p - (1 - f) * order) / f)")
    print("         plain   (control): alpha = clamp((p - order) / f)")
    results = {}
    for fps in args.fps:
        results[fps] = {}
        for label, factor in (("shifted", 1.0 - args.feather),
                              ("plain", 1.0)):
            rows, deficit, deficit_px, details, roi_series = simulate(
                factor * order, alpha, fps, args.start_ms, args.duration_ms,
                args.feather, args.ease,
                region_mask=(return_disc if label == "shifted" else None),
                roi_masks=(roi_masks if label == "shifted" else None),
                details=(label == "shifted"))
            stats = pacing_stats(rows, details, fps, args.start_ms,
                                 args.duration_ms, args.feather, args.ease)
            stats.update(rows=rows, deficit=deficit, deficit_px=deficit_px,
                         roi=roi_series)
            results[fps][label] = stats
            print("  %3g fps %-7s visible %d frames (%d..%d ms) mean %.1f "
                  "(peak/mean %.3f) | peak %.1f @ %.1f ms (p %.3f) | first 5 %s "
                  "| last 5 %s | dead %d | last meaningful %.1f @ %.0f ms "
                  "(tail %.1f) | p=1 mask deficit %.1f (%d px)"
                  % (fps, label, stats["visible_frames"],
                     round(stats["first_visible_time"]),
                     round(stats["last_visible_time"]),
                     stats["mean_visible"], stats["peak_over_mean"],
                     stats["peak"], stats["peak_time"], stats["peak_progress"],
                     np.round(stats["first_five"], 1),
                     np.round(stats["last_five"], 1), stats["dead"],
                     stats["last_meaningful_mass"],
                     stats["last_meaningful_time"],
                     stats["tail_after_meaningful"], deficit,
                     int(deficit_px)))

    for fps in args.fps:
        shifted = results[fps]["shifted"]
        plain = results[fps]["plain"]
        tag = "%g fps shifted" % fps
        step = 1000.0 / fps
        mid_ms = args.start_ms + 0.5 * args.duration_ms
        fade_min = (FADE_MIN_FRAMES_60 if fps == 60.0 else
                    FADE_MIN_FRAMES_120 if fps == 120.0 else
                    FADE_MIN_FRAMES_60 * fps / 60.0)
        peak_limit = PEAK_LIMIT_60 * 60.0 / fps
        check(shifted["dead"] == 0,
              "%s: no dead frame between the first and last visible frame "
              "(visible %d, first %.1f @ %.0f ms, last %.1f @ %.0f ms)"
              % (tag, shifted["visible_frames"], shifted["first_visible"],
                 shifted["first_visible_time"], shifted["last_visible"],
                 shifted["last_visible_time"]))
        check(shifted["first_visible"] <= 0.05 * shifted["peak"]
              and shifted["head_ramp"],
              "%s: opening blooms from the cap, no pop (first frame %.1f = "
              "%.1f%% of peak; first 5 frames %s, peak %.1f)"
              % (tag, shifted["first_visible"],
                 100.0 * shifted["first_visible"] / shifted["peak"],
                 np.round(shifted["first_five"], 1), shifted["peak"]))
        if args.ease == "linear":
            mid_index = int(np.argmin(np.abs(shifted["times"] - mid_ms)))
            mid_mass = float(shifted["renderer"][mid_index])
            check(mid_mass >= 0.98 * shifted["peak"],
                  "%s: linear curve runs at its plateau through the middle: "
                  "%.1f at %.1f ms vs peak %.1f"
                  % (tag, mid_mass, shifted["times"][mid_index],
                     shifted["peak"]))
        else:
            check(abs(shifted["peak_time"] - mid_ms) <= 2.0 * step,
                  "%s: %s peak lands at the middle of the window: %.1f at "
                  "%.1f ms (mid %.1f ms)"
                  % (tag, args.ease, shifted["peak"], shifted["peak_time"],
                     mid_ms))
        check(shifted["peak_over_mean"] <= PEAK_OVER_MEAN_MAX,
              "%s: whole-segment peak/mean %.3f (limit %.2f; ease peak speed "
              "%.1fx, current actual 1.30 vs old smoothstep 1.52)"
              % (tag, shifted["peak_over_mean"], PEAK_OVER_MEAN_MAX,
                 peak_slope(args.ease)))
        check(shifted["peak"] <= peak_limit,
              "%s: no per-frame ink hotspot: peak %.1f mass (limit %.0f = "
              "%.0f scaled by 60/fps; old smoothstep was 597.9 @60 / 299.0 @120)"
              % (tag, shifted["peak"], peak_limit, PEAK_LIMIT_60))
        check(abs(shifted["total"] - ink_mass) <= 1e-3,
              "%s: the reveal accounts for all ink (%.1f / %.1f)"
              % (tag, shifted["total"], ink_mass))
        check(shifted["tail_after_meaningful"] <= 0.005 * ink_mass,
              "%s: the animation settles after the last meaningful frame "
              "(%.1f mass @ %.0f ms); remaining tail is %.1f mass"
              % (tag, shifted["last_meaningful_mass"],
                 shifted["last_meaningful_time"],
                 shifted["tail_after_meaningful"]))
        check(len(shifted["multi"]) == 0,
              "%s: no frame splits the new ink into multiple blobs (checked "
              "%d visible frames)" % (tag, len(shifted["details"])))
        check(shifted["advance_ratio"] <= CENTROID_MAX_OVER_MEDIAN,
              "%s: centroid advance has no spike: transit max %.2f px/frame "
              "@ %.1f ms vs steady median %.2f (ratio %.3f, limit %.2f; "
              "old smoothstep ratio 1.25+)"
              % (tag, shifted["advance_peak"][1],
                 shifted["advance_peak"][0], shifted["advance_median"],
                 shifted["advance_ratio"], CENTROID_MAX_OVER_MEDIAN))
        check(shifted["advance_local_max"] <= CENTROID_LOCAL_MAX,
              "%s: centroid advance has no local jump: max %.3f at %.1f ms "
              "vs +-2 neighbours (limit %.2f; old crossing-start spike 1.80)"
              % (tag, shifted["advance_local_max"],
                 shifted["advance_local_time"], CENTROID_LOCAL_MAX))
        check(shifted["fade_frames_analytic"] >= fade_min
              and shifted["fade_frames_min"] >= fade_min,
              "%s: whole-segment softness: fastest fade F*D/v_peak = "
              "%.3f*%.0f/%.1f = %.1f ms = %.2f frames; per-frame min F/dp "
              "= %.3f frames (limit %.2f; old smoothstep 1.73/3.46)"
              % (tag, args.feather, args.duration_ms,
                 peak_slope(args.ease), shifted["fade_ms_analytic"],
                 shifted["fade_frames_analytic"], shifted["fade_frames_min"],
                 fade_min))
        check(shifted["unimodal"],
              "%s: fresh-ink curve is a single smooth peak (non-decreasing "
              "to the peak, non-increasing after; peak %.1f @ %.1f ms)"
              % (tag, shifted["peak"], shifted["peak_time"]))
        check(shifted["body_local_min"] >= BODY_LOCAL_MIN
              and shifted["body_local_max"] <= BODY_LOCAL_MAX,
              "%s: body (%.0f-%.0f ms) neighbour ratio %.4f..%.4f (limit "
              "%.2f..%.2f; current actual 1.00-1.00)"
              % (tag, args.start_ms + BODY_WINDOW_FRAC[0] * args.duration_ms,
                 args.start_ms + BODY_WINDOW_FRAC[1] * args.duration_ms,
                 shifted["body_local_min"], shifted["body_local_max"],
                 BODY_LOCAL_MIN, BODY_LOCAL_MAX))
        check(shifted["deficit"] <= 1e-6 and shifted["deficit_px"] == 0,
              "%s: the mask is fully opaque at progress 1 (deficit %.1f, %d "
              "px), so the final frame equals the source artwork even without "
              "the progress >= 1 branch"
              % (tag, shifted["deficit"], shifted["deficit_px"]))
        check(abs(shifted["renderer_p1"] - shifted["mask_p1"]) <= 1e-9,
              "%s: progress >= 1 draws the full original layer with the same "
              "new ink as the mask at progress 1 (%.1f = %.1f), so mask and "
              "full layer agree at completion"
              % (tag, shifted["renderer_p1"], shifted["mask_p1"]))
        print("  %g fps centroid advance around the crossing: %s"
              % (fps, [(round(tt), round(d, 1))
                       for tt, d in shifted["advance_window"]]))
        if return_disc is not None:
            share = (shifted["region_max"] / return_mass
                     if return_mass > 0.0 else float("inf"))
            print("  %g fps crossing return-disc frames (> %.0f mass): %s"
                  % (fps, CROSSING_FRAME_MASS,
                     [(round(tt), round(mm, 1))
                      for tt, mm in shifted["region_frames"]]))
            min_cross_frames = (CROSSING_MIN_FRAMES_60 if fps == 60.0
                                else CROSSING_MIN_FRAMES_120)
            max_cross_share = (CROSSING_MAX_SHARE_60 if fps == 60.0
                               else CROSSING_MAX_SHARE_120)
            check(shifted["region_run"] >= min_cross_frames,
                  "%s: crossing disc is written over %d consecutive frames "
                  "(>= %d), not in a single instant (current: 3 frames at "
                  "500-533 ms @60 fps)"
                  % (tag, shifted["region_run"], min_cross_frames))
            check(share <= max_cross_share,
                  "%s: no single frame writes most of the return disc: max "
                  "%.1f of %.1f mass (%.1f%%, limit %.0f%%)"
                  % (tag, shifted["region_max"], return_mass,
                     100.0 * share, 100.0 * max_cross_share))
            check(abs(shifted["region_sum"] - return_mass) <= 1.0,
                  "%s: return-disc ink is all accounted for (%.1f / %.1f)"
                  % (tag, shifted["region_sum"], return_mass))
        print("  %g fps control: plain front leaves %.1f ink mass (%.2f%%, %d "
              "px) below alpha 1 at progress 1; without the (1 - f) shift its "
              "completion frame adds %.1f (visible frames %d, peak/mean %.3f)"
              % (fps, plain["deficit"],
                 100.0 * plain["deficit"] / ink_mass, plain["deficit_px"],
                 plain["renderer_p1"], plain["visible_frames"],
                 plain["ratio"]))

    # --- 整段笔画“无热点”：各区域峰值相当 ------------------------------------
    for fps in args.fps:
        shifted = results[fps]["shifted"]
        roi = shifted["roi"]
        if not roi:
            continue
        tag = "%g fps" % fps
        times_all = shifted["rows"][:, 0]
        peaks = {}
        print("  %s regions (alpha-weighted fresh ink; active = > 0.5 mass, "
              "frames > %.0f)" % (tag, VISIBLE_MASS))
        for name, _, _, _, _ in ROI_SPECS:
            series = roi[name]
            peak_v = float(series.max())
            peak_t = float(times_all[int(np.argmax(series))])
            on = times_all[series > 0.5]
            peaks[name] = (peak_v, peak_t,
                           float(on[0]) if len(on) else 0.0,
                           float(on[-1]) if len(on) else 0.0, int(len(on)))
            print("    %-18s peak %6.1f @ %6.1f ms; active %2d frames (%s..%s "
                  "ms)" % (name, peak_v, peak_t, peaks[name][4],
                           ("%.1f" % peaks[name][2]) if len(on) else "-",
                           ("%.1f" % peaks[name][3]) if len(on) else "-"))
        region_peaks = [peaks[name][0] for name, _, _, _, _ in ROI_SPECS]
        gpeak = shifted["peak"]
        mean = shifted["mean_visible"]
        check(max(region_peaks) <= ROI_OVER_GLOBAL_PEAK_MAX * gpeak,
              "%s: every region peaks near the global peak: max region %.1f "
              "vs %.2f x %.1f = %.1f"
              % (tag, max(region_peaks), ROI_OVER_GLOBAL_PEAK_MAX, gpeak,
                 ROI_OVER_GLOBAL_PEAK_MAX * gpeak))
        check(max(region_peaks) <= ROI_OVER_MEAN_MAX * mean,
              "%s: every region peak stays within %.2fx the visible mean: "
              "%.1f vs %.1f (ratio %.3f, limit %.2f)"
              % (tag, ROI_OVER_MEAN_MAX, max(region_peaks), mean,
                 max(region_peaks) / mean, ROI_OVER_MEAN_MAX))
        if fps == 60.0:
            spread = (max(region_peaks) - min(region_peaks)) / max(region_peaks)
            check(max(region_peaks) <= ROI_PEAK_LIMIT_60,
                  "60 fps: every region peak <= %.0f (right bottom %.1f, SE "
                  "arm %.1f, orange circle %.1f, left top %.1f; old smoothstep was "
                  "579-597, old arc-length map left top 676)"
                  % (ROI_PEAK_LIMIT_60, peaks["right loop bottom"][0],
                     peaks["SE arm"][0], peaks["orange circle"][0],
                     peaks["left loop top"][0]))
            check(spread <= ROI_SPREAD_MAX,
                  "60 fps: region peaks are even: spread %.2f%% = (max-min)/"
                  "max (limit %.0f%%)" % (100.0 * spread,
                                          100.0 * ROI_SPREAD_MAX))

    print("front   checked/recommended: alpha = clamp((progress - (1 - feather) "
          "* order) / feather, 0, 1), feather %.3f" % args.feather)

    if args.frames:
        fps = args.fps[0]
        shifted_rows = results[fps]["shifted"]["rows"]
        plain_rows = results[fps]["plain"]["rows"]
        print("frames at %g fps: t_ms progress shifted_renderer "
              "shifted_return_disc plain_renderer_control" % fps)
        for shifted_row, plain_row in zip(shifted_rows, plain_rows):
            t, progress, _, shifted_renderer, shifted_region = shifted_row
            plain_renderer = plain_row[3]
            if (shifted_renderer > 1e-9 or plain_renderer > 1e-9
                    or shifted_region > 1e-9 or progress > 0.0):
                print("%7.1f  %.4f  %8.2f  %8.2f  %8.2f"
                      % (t, progress, shifted_renderer, shifted_region,
                         plain_renderer))

    if failures:
        print("FAIL: %d of %d checks failed" % (len(failures), check_count[0]))
        raise SystemExit(1)
    print("PASS: %d checks" % check_count[0])


if __name__ == "__main__":
    main()
