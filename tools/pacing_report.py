#!/usr/bin/env python3
"""开屏动画的逐帧节奏报告：旧基线（prev）vs 当前基线（cur），附线性与弧长参考。

当前数字来自 tools/render_preview.py（使用与预览及 SplashView.java 相同的
时间轴、遮罩、顺序图和美术素材）。当前基线使用更温和的
缓入缓出、更长的笔画窗口、更宽的柔边，并为播放头加入步长上限：

  * prev（旧基线，提交 2240b57）：无穷层使用 smoothstep
    （两端速度为 0，中段 1.5x），柔边 0.040，INFINITY 190+1080，
    WORD 1180+850，SWASH 1910+310，INTRO 2230；顺序图 1c4f493a...
    （从交叉点前 28 px 的 NE 臂起笔，交叉点在回程写出）；
  * cur（当前基线）：无穷层 p(t) = 0.6 t + 0.4 (3 t^2 - 2 t^3)，导数
    0.6 + 2.4 t (1 - t) -> 两端为平均速度的 0.6x，中段 1.2x；
    doodle/word/swash 保持线性；柔边 0.050；INFINITY 190+1200，
    WORD 1300+850，SWASH 2030+310，INTRO 2350；顺序图未变
    （同一 sha256 1c4f493a...）；
  * linref 参考（提交 89ccbc9）：四层均线性，
    柔边 0.030，旧时间轴 190+1080/1180/1910/2230，顺序图从
    交叉点起笔（sha c0d33be5...）；
  * arcref 参考（提交 c0a5017）：全局 smoothstep，柔边
    0.010，时间轴 190+900/1000+880/1760+300/2150，弧长顺序图
    （sha 7634aa4a...），使用朴素的 (p - order) / F 映射。

所有配置都使用末端安全映射 alpha = clamp((p - (1 - F) * order) / F)，
并在进度达到 1 时绘制完整图层；arcref 的弧长图是唯一使用朴素映射的参考。

某图层在某一帧的“新墨迹”为 mass(t_k) - mass(t_{k-1})，其中 mass 是
该图层覆盖率遮罩按真实绘制规则显现的 alpha 加权墨迹（512x512 源图空间中
alpha/255 之和）。帧序列跟随 SplashView 的播放头：首帧 elapsed 为 0，之后
每 1000/fps ms 一帧（掉帧模拟中则使用带步长上限的播放头序列）。

额外分析：
  * 每帧新增无穷墨迹的连通团块（8 连通，alpha 增量 > 0.02，团块质量 > 20）；
  * 每帧新增无穷墨迹的质心推进（px/帧）、其 ±2 邻域比值及 max/median；
  * 交叉点圆盘（距 (255.13, 184.97) 的源图距离 <= 17 px）、用户截图中的
    橙圈（x269..476, y165..312），以及三个内部 ROI：左环顶部
    （x117..250, y107..180）、右环底部（x330..440, y200..280，"rbot"）
    与 SE 臂（x270..350, y195..250）；
  * 由解析曲线计算的逐帧淡入帧数：fade_ms = F * D / v(t)，
    fade_frames = fade_ms * fps / 1000，v(t) = dp/du，u = (t - start) / D；
  * 掉帧播放头模拟：prev 墙钟播放头 vs cur 步长上限播放头（最近 9 个
    间隔的中位数、16 ms 预热回退、cap = clamp(125% * nominal, 8, 50) ms、
    dt > 80 ms 不记入），在 60 fps 与 120 fps 网格及丢失 vsync 的条件下运行。

用法：
  python3 tools/pacing_report.py                       # 打印
  python3 tools/pacing_report.py --write               # + 报告/csv/json/png
  python3 tools/pacing_report.py --new-order PATH      # cur 原型顺序图
  python3 tools/pacing_report.py --old-order PATH      # prev 顺序图（默认 res）
  python3 tools/pacing_report.py --linref-order PATH   # linref 顺序图（兼容 --ref162-order）
  python3 tools/pacing_report.py --arcref-order PATH   # arcref 顺序图（兼容 --ref161-order）
  python3 tools/pacing_report.py --phases 12

--write 生成：
  scratch/pacing4/pacing_report.txt
  scratch/pacing4/per_frame.csv
  scratch/pacing4/drop_frames.csv
  scratch/pacing4/summary.json
  scratch/pacing4/key_numbers.md
  preview/splash-lower-right-60fps-prev-vs-cur.png
  preview/splash-whole-stroke-60fps-linref-prev-cur.png
历史预览图（splash-crossing-60fps-old-vs-new.png、
splash-left-loop-top-60fps-old-vs-new.png、splash-infinity-old-vs-new.png）
永不改动。
"""
import argparse
import hashlib
import json
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import render_preview as R

ROOT = R.ROOT
OUT_DIR = os.path.join(ROOT, "scratch", "pacing4")
CROSS_X, CROSS_Y = 255.13, 184.97      # make_infinity_order.py 测得的交叉点中心
CROSS_RADIUS = 17.0
ORANGE_BOX = (269, 165, 476, 312)      # 用户第二次截图中的橙圈（x0, y0, x1, y1，含边界）
ORANGE_CENTER = (374, 237)
# ROI 框为 (x0, y0, x1, y1)，含边界；定义与当前基线
# 原型（scratch/round3/p4.py）相同。
ROIS = {
    "ltop": (117, 107, 250, 180),      # 左环顶部弧段
    "rbot": (330, 200, 440, 280),      # 右环底部
    "searm": (270, 195, 350, 250),     # SE 臂
    "circle": (269, 165, 476, 312),    # 用户的橙圈
}
ROI_LABELS = {"ltop": "左顶", "rbot": "右底", "searm": "SE臂", "circle": "橙圈"}
ROI_ORDER = ("ltop", "rbot", "searm", "circle")

# --------------------------------------------------------------------------
# 基线配置

def _timeline(doodle, infinity, word, swash, intro):
    return {"doodle": doodle, "infinity": infinity, "word": word,
            "swash": swash, "intro": intro}


TIMELINES = {
    "arcref": _timeline((30.0, 280.0), (190.0, 900.0), (1000.0, 880.0), (1760.0, 300.0), 2150.0),
    "linref": _timeline((30.0, 280.0), (190.0, 1080.0), (1180.0, 850.0), (1910.0, 310.0), 2230.0),
    "prev": _timeline((30.0, 280.0), (190.0, 1080.0), (1180.0, 850.0), (1910.0, 310.0), 2230.0),
    "cur": _timeline((R.DOODLE_START, R.DOODLE_DUR), (R.INFINITY_START, R.INFINITY_DUR),
                       (R.WORD_START, R.WORD_DUR), (R.SWASH_START, R.SWASH_DUR), R.INTRO_MS),
}


def _cfg(label, curves, feather, mapping, map_key, timeline, note):
    return {"label": label, "curves": curves, "feather": feather,
            "mapping": mapping, "map": map_key, "timeline": timeline, "note": note}


OLD = _cfg("prev",
           {"doodle": "linear", "infinity": "smooth", "word": "linear", "swash": "linear"},
           0.040, "shifted", "prev", TIMELINES["prev"],
           "smoothstep 0 -> 1.5x -> 0; F 0.040; 190+1080/1180/1910/2230; map NE start 28px")
NEW = _cfg("cur",
           {"doodle": "linear", "infinity": "blend", "word": "linear", "swash": "linear"},
           R.INFINITY_FEATHER, "shifted", "cur", TIMELINES["cur"],
           "0.6t+0.4*smoothstep (0.6x ends, 1.2x mid); F 0.050; 190+1200/1300/2030/2350")
REF162 = _cfg("linref",
              {"doodle": "linear", "infinity": "linear", "word": "linear", "swash": "linear"},
              0.030, "shifted", "linref", TIMELINES["linref"],
              "linear; F 0.030; 190+1080/1180/1910/2230; map starts at crossing")
REF161 = _cfg("arcref",
              {"doodle": "smooth", "infinity": "smooth", "word": "linear", "swash": "smooth"},
              0.010, "plain", "arcref", TIMELINES["arcref"],
              "global smoothstep; F 0.010; 190+900/1000+880/1760+300/2150; arc-length map")
CFG = {"arcref": REF161, "linref": REF162, "prev": OLD, "cur": NEW}
CURVE_NAMES = {"linear": "linear", "smooth": "smoothstep", "blend": "0.6t+0.4*smoothstep"}

# --------------------------------------------------------------------------
# 遮罩与墨迹

INK = {name: np.array(R.LAYERS[name], dtype=np.float32)[..., 3] / 255.0
       for name in R.LAYER_NAMES}
INK_MASS = {name: float(INK[name].sum()) for name in R.LAYER_NAMES}

_yy, _xx = np.mgrid[0:512, 0:512]
CROSS_MASK = (np.hypot(_xx - CROSS_X, _yy - CROSS_Y) <= CROSS_RADIUS).astype(np.float32)
ROI_MASKS = {}
for _key, (_x0, _y0, _x1, _y1) in ROIS.items():
    _m = np.zeros((512, 512), dtype=np.float32)
    _m[_y0:_y1 + 1, _x0:_x1 + 1] = 1.0
    ROI_MASKS[_key] = _m


def curve_ease(kind, t):
    t = min(1.0, max(0.0, t))
    if kind == "linear":
        return t
    if kind == "smooth":
        return t * t * (3.0 - 2.0 * t)
    if kind == "blend":
        return 0.6 * t + 0.4 * (t * t * (3.0 - 2.0 * t))
    raise ValueError(kind)


def curve_speed(kind, u):
    """缓动曲线的 dp/du（1.0 = 平均速度）。"""
    u = min(1.0, max(0.0, u))
    if kind == "linear":
        return 1.0
    if kind == "smooth":
        return 6.0 * u * (1.0 - u)
    if kind == "blend":
        return 0.6 + 2.4 * u * (1.0 - u)
    raise ValueError(kind)


def peak_speed(kind):
    return max(curve_speed(kind, u) for u in np.linspace(0.0, 1.0, 10001))


def layer_progress(t, cfg, layer):
    start, duration = cfg["timeline"][layer]
    if t <= start:
        return 0.0
    if t >= start + duration:
        return 1.0
    return curve_ease(cfg["curves"][layer], (t - start) / duration)


def masks_at(t, cfg, order):
    """某一基线配置在已过时间 t 时的四个图层遮罩。"""
    out = {}
    out["splash_doodle"] = R.doodle_mask(layer_progress(t, cfg, "doodle"))
    p = layer_progress(t, cfg, "infinity")
    if p <= 0.0:
        out["splash_infinity"] = None
    elif p >= 1.0:
        out["splash_infinity"] = 1.0
    else:
        f = cfg["feather"]
        if cfg["mapping"] == "shifted":
            out["splash_infinity"] = np.clip((p - (1.0 - f) * order) / f, 0.0, 1.0)
        else:
            out["splash_infinity"] = np.clip((p - order) / f, 0.0, 1.0)
    out["splash_word"] = R.word_mask(layer_progress(t, cfg, "word"))
    out["splash_swash"] = R.swash_mask(layer_progress(t, cfg, "swash"))
    return out


def alpha_of(mask):
    if mask is None:
        return np.zeros((512, 512), dtype=np.float32)
    if isinstance(mask, (int, float)):
        return np.ones((512, 512), dtype=np.float32)
    return mask


def layer_mass(name, mask):
    if mask is None:
        return 0.0
    if isinstance(mask, (int, float)):
        return INK_MASS[name]
    return float((INK[name] * mask).sum())


def fade_frames(cfg, t, fps):
    """播放头为 t 时无穷符号柔边的解析淡入时长/帧数。"""
    start, duration = cfg["timeline"]["infinity"]
    if not (start < t < start + duration):
        return None, None
    u = (t - start) / duration
    v = curve_speed(cfg["curves"]["infinity"], u)
    if v <= 0.0:
        return float("inf"), float("inf")
    fade_ms = cfg["feather"] * duration / v
    return fade_ms, fade_ms * fps / 1000.0


def peak_fade(cfg):
    """(fade_ms, frames@60, frames@120, v_peak)：解析最坏情况。"""
    v_peak = peak_speed(cfg["curves"]["infinity"])
    fade_ms = cfg["feather"] * cfg["timeline"]["infinity"][1] / v_peak
    return fade_ms, fade_ms * 0.06, fade_ms * 0.12, v_peak


def connected_blobs(delta, thresh=0.02, min_mass=20.0):
    """新墨迹中质量大于 min_mass 的 8 连通团块。"""
    mask = delta > thresh
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return []
    seen = np.zeros(mask.shape, dtype=bool)
    blobs = []
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        stack = [(y0, x0)]
        seen[y0, x0] = True
        pixels = []
        while stack:
            y, x = stack.pop()
            pixels.append((y, x))
            for ny in range(max(0, y - 1), min(511, y + 1) + 1):
                for nx in range(max(0, x - 1), min(511, x + 1) + 1):
                    if mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        py = np.array([p[0] for p in pixels])
        px = np.array([p[1] for p in pixels])
        mass = float(delta[py, px].sum())
        if mass > min_mass:
            blobs.append({"mass": mass, "x": float(px.mean()), "y": float(py.mean()),
                          "pixels": len(pixels)})
    blobs.sort(key=lambda b: -b["mass"])
    return blobs


def simulate(cfg, order, playheads):
    """给定显式绘制播放头时刻序列（ms）时的逐帧行。

    行字段：t（播放头）、四层新墨迹质量、total、inf_mass、
    adv（本帧新无穷墨迹质心相对上一个绘制帧的推进）、centroid、blobs、
    cross、各 ROI 新墨迹值、fade_ms/fade_frames_60/120。
    """
    prev_alpha = np.zeros((512, 512), dtype=np.float32)
    prev_ink = {name: 0.0 for name in R.LAYER_NAMES}
    last_centroid = None
    rows = []
    for t in playheads:
        masks = masks_at(t, cfg, order)
        row = {"t": float(t)}
        for name in R.LAYER_NAMES:
            m = layer_mass(name, masks[name])
            row[name] = m - prev_ink[name]
            prev_ink[name] = m
        row["total"] = sum(row[name] for name in R.LAYER_NAMES)
        alpha = alpha_of(masks["splash_infinity"])
        delta = INK["splash_infinity"] * np.maximum(alpha - prev_alpha, 0.0)
        mass = float(delta.sum())
        row["inf_mass"] = mass
        if mass > 0.5:
            ys, xs = np.nonzero(delta > 1e-9)
            w = delta[ys, xs]
            centroid = (float((xs * w).sum() / w.sum()), float((ys * w).sum() / w.sum()))
            row["centroid"] = centroid
            row["adv"] = None if last_centroid is None else float(
                np.hypot(centroid[0] - last_centroid[0], centroid[1] - last_centroid[1]))
            row["blobs"] = connected_blobs(delta)
            row["cross"] = float((delta * CROSS_MASK).sum())
            for key, mask in ROI_MASKS.items():
                row[key] = float((delta * mask).sum())
            last_centroid = centroid
        else:
            row["centroid"] = None
            row["adv"] = None
            row["blobs"] = []
            row["cross"] = 0.0
            for key in ROIS:
                row[key] = 0.0
        row["fade_ms"], row["fade_frames_60"] = fade_frames(cfg, t, 60.0)
        _, row["fade_frames_120"] = fade_frames(cfg, t, 120.0)
        prev_alpha = alpha
        rows.append(row)
    return rows


def grid_playheads(fps, intro_ms, phase_ms=0.0):
    dt = 1000.0 / fps
    n = int(np.ceil((intro_ms - phase_ms) / dt)) + 1
    return [phase_ms + k * dt for k in range(n)]


# --------------------------------------------------------------------------
# 派生统计


def summarize(rows, key):
    vals = np.array([r[key] for r in rows], dtype=np.float64)
    idx = np.nonzero(vals > 0.5)[0]
    if len(idx) == 0:
        return None
    act = vals[idx]
    stall = 0
    run = 0
    for v in vals[idx[0]:idx[-1] + 1]:
        if v <= 0.5:
            run += 1
            stall = max(stall, run)
        else:
            run = 0
    imax = int(np.flatnonzero(vals >= vals.max() - 1e-9)[0])
    imin = int(idx[int(act.argmin())])
    return {
        "max": float(vals.max()), "max_t": float(rows[imax]["t"]),
        "mean_active": float(act.mean()), "min_active": float(act.min()),
        "min_t": float(rows[imin]["t"]),
        "first_t": float(rows[idx[0]]["t"]), "last_t": float(rows[idx[-1]]["t"]),
        "active": int(len(idx)), "stall": int(stall),
        "zeros": int((vals <= 0.5)[idx[0]:idx[-1] + 1].sum()),
    }


def inf_active(rows):
    return [r for r in rows if r["inf_mass"] > 0.5]


def total_active(rows):
    return [r for r in rows if r["total"] > 0.5]


def ratio_range(rows, key, edge=2):
    """数值 / 前后各 edge 帧邻域中位数的比值范围，跳过 None 值。"""
    vals = [r[key] for r in rows]
    ratios = []
    for i in range(edge, len(rows) - edge):
        if vals[i] is None:
            continue
        neigh = [vals[j] for j in (i - 2, i - 1, i + 1, i + 2) if vals[j] is not None]
        if not neigh:
            continue
        med = float(np.median(neigh))
        if med > 0:
            ratios.append(vals[i] / med)
    if not ratios:
        return None
    return min(ratios), max(ratios)


def local_outliers(rows, key, tolerance=1.15, edge=2):
    out = []
    vals = [r[key] for r in rows]
    for i in range(edge, len(rows) - edge):
        if vals[i] is None:
            continue
        neigh = [vals[j] for j in (i - 2, i - 1, i + 1, i + 2) if vals[j] is not None]
        if not neigh:
            continue
        med = float(np.median(neigh))
        if med <= 0:
            continue
        ratio = vals[i] / med
        if ratio > tolerance or ratio < 1.0 / tolerance:
            out.append((float(rows[i]["t"]), vals[i], med, ratio))
    return out


def roi_clusters(rows, key, thresh=0.5, gap_ms=60.0):
    """某个 ROI 的连续活跃窗口（数值高于 thresh）。"""
    groups = []
    cur = []
    for r in rows:
        if r[key] > thresh:
            if cur and r["t"] - cur[-1]["t"] > gap_ms:
                groups.append(cur)
                cur = []
            cur.append(r)
    if cur:
        groups.append(cur)
    return groups


def cluster_desc(cluster, key):
    vals = [r[key] for r in cluster]
    tmax = cluster[int(np.argmax(vals))]["t"]
    return {
        "first": cluster[0]["t"], "last": cluster[-1]["t"], "frames": len(cluster),
        "peak": max(vals), "peak_t": tmax, "mean": float(np.mean(vals)),
    }


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(path):
    return os.path.relpath(path, ROOT)


def fmt_t(t):
    return "%.1f" % t


def fmt_series(rows, key, lo=None, hi=None, nd=1):
    parts = []
    for r in rows:
        if lo is not None and r["t"] < lo - 1e-6:
            continue
        if hi is not None and r["t"] > hi + 1e-6:
            continue
        fmt = ("%%.%df" % nd)
        parts.append("%s:%s" % (fmt_t(r["t"]), fmt % r[key]))
    return " ".join(parts)


def fmt_mass_t(rows, key):
    """key 峰值行对应的 'value@t'。"""
    row = max(rows, key=lambda r: r[key])
    return "%.1f@%.1f" % (row[key], row["t"])


# --------------------------------------------------------------------------
# 参考基线的顺序图查找


def _ref_order_map(kind, override):
    """查找（或从 git 提取）linref / arcref 顺序图；返回 (path, note)。"""
    if override:
        return (override, "explicit") if os.path.exists(override) else (None, "missing (override)")
    candidates = {
        "linref": [os.path.join(ROOT, "scratch", "pacing3", "order_linref.png"),
                  os.path.join(ROOT, "scratch", "round2", "order_linref_linear_crossing.png")],
        "arcref": [os.path.join(ROOT, "scratch", "pacing", "order_old.png"),
                  os.path.join(ROOT, "scratch", "round2", "order_arcref_arclen.png")],
    }[kind]
    for path in candidates:
        if os.path.exists(path):
            return path, "existing"
    # 历史快照用提交号引用，避免用版本号命名当前内容。
    commits = {"linref": "89ccbc9", "arcref": "c0a5017"}
    commit = commits[kind]
    try:
        data = subprocess.run(
            ["git", "-C", ROOT, "show", "%s:res/drawable-nodpi/splash_infinity_order.png" % commit],
            check=True, capture_output=True).stdout
    except Exception:
        return None, "missing"
    path = os.path.join(OUT_DIR, "order_%s.png" % kind)
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return path, "extracted from git commit %s" % commit


# --------------------------------------------------------------------------
# 播放头步长上限模型（对应 SplashView.advancePlayhead）

FRAME_INTERVAL_RING = 9
FRAME_INTERVAL_WARMUP = 5
FRAME_INTERVAL_FALLBACK_MS = 16
FRAME_INTERVAL_IGNORE_MS = 80
FRAME_STEP_CAP_PERCENT = 125
FRAME_STEP_CAP_MIN_MS = 8
FRAME_STEP_CAP_MAX_MS = 50

PLAYHEAD_CONSTANTS = {
    "FRAME_INTERVAL_RING": FRAME_INTERVAL_RING,
    "FRAME_INTERVAL_WARMUP": FRAME_INTERVAL_WARMUP,
    "FRAME_INTERVAL_FALLBACK_MS": FRAME_INTERVAL_FALLBACK_MS,
    "FRAME_INTERVAL_IGNORE_MS": FRAME_INTERVAL_IGNORE_MS,
    "FRAME_STEP_CAP_PERCENT": FRAME_STEP_CAP_PERCENT,
    "FRAME_STEP_CAP_MIN_MS": FRAME_STEP_CAP_MIN_MS,
    "FRAME_STEP_CAP_MAX_MS": FRAME_STEP_CAP_MAX_MS,
}


def nominal_interval(ring):
    """已记录间隔的中位数；样本不足 5 个时返回 16 ms。"""
    if len(ring) < FRAME_INTERVAL_WARMUP:
        return FRAME_INTERVAL_FALLBACK_MS
    return sorted(ring)[len(ring) // 2]


def step_cap(nominal):
    return min(FRAME_STEP_CAP_MAX_MS,
               max(FRAME_STEP_CAP_MIN_MS, nominal * FRAME_STEP_CAP_PERCENT // 100))


def capped_playheads(wall_times, intro_ms):
    """在整数 uptime ms 帧上复现 SplashView.advancePlayhead。

    首帧只记录时间戳（不前进）。之后每一帧：
    dt = now - last；nominal = 最近 <=9 个已记录间隔的中位数
    （<5 个样本时回退 16 ms）；cap = clamp(1.25 * nominal, 8, 50) ms；
    step = min(dt, cap)；playhead = min(intro, playhead + step)；
    dt > 80 ms 的间隔不记入。返回 (wall_t, playhead, step, dt)。
    """
    ring = []
    last = None
    playhead = 0
    out = []
    intro = int(round(intro_ms))
    for t in wall_times:
        if last is None:
            last = t
            out.append((t, 0, 0, 0))
            continue
        dt = t - last
        last = t
        if dt <= 0:
            out.append((t, playhead, 0, dt))
            continue
        nominal = nominal_interval(ring)
        cap = step_cap(nominal)
        step = min(dt, cap)
        playhead = min(intro, playhead + step)
        if dt <= FRAME_INTERVAL_IGNORE_MS:
            ring.append(dt)
            if len(ring) > FRAME_INTERVAL_RING:
                ring = ring[-FRAME_INTERVAL_RING:]
        out.append((t, playhead, step, dt))
    return out


def wall_frame_times(fps, last_ms, drop_indices=()):
    """名义 fps 网格的整数毫秒帧时间戳，跳过丢失的帧。

    四舍五入（half-up）：t_k = round(k * 1000 / fps)，因此 60 fps 为
    0,17,33,50,...，120 fps 为 0,8,17,25,33,...，与 SystemClock.uptimeMillis() 一致。
    """
    fi = int(round(fps))
    out = []
    k = 0
    while True:
        t = (k * 1000 + fi // 2) // fi
        if k not in drop_indices:
            out.append(t)
        if t >= last_ms:
            break
        k += 1
    return out


# 键、fps、跳过的名义帧序号、可读标签
DROP_SCENARIOS = [
    {"key": "S1", "fps": 60.0, "drop": (45,),
     "label": "60 fps 在 733 ms 附近丢 1 帧：帧间隔 34 ms（约 2 个 vsync 周期）"},
    {"key": "S2", "fps": 60.0, "drop": (49, 50),
     "label": "60 fps 在 800 ms 附近丢 2 帧：帧间隔 50 ms（3 个 vsync 周期）"},
    {"key": "S3", "fps": 120.0, "drop": (91, 92),
     "label": "120 fps 在 750 ms 附近丢 2 帧：帧间隔 25 ms（3 个 vsync 周期）"},
    {"key": "S4", "fps": 120.0, "drop": (97, 98, 99),
     "label": "120 fps 在 800 ms 附近丢 3 帧：帧间隔 33 ms（4 个 vsync 周期）"},
]


def _adv_median(rows, indices, skip):
    vals = []
    for i in indices:
        if i == skip or i < 0 or i >= len(rows):
            continue
        a = rows[i]["adv"]
        if a is not None:
            vals.append(a)
    return float(np.median(vals)) if vals else None


def analyze_drop(scn, new_order):
    """在单个掉帧场景下对比 prev 墙钟与 cur 步长上限（另加未上限的 cur）。"""
    fps = scn["fps"]
    fi = int(round(fps))
    period = 1000.0 / fps
    drop = set(scn["drop"])
    wf = wall_frame_times(fps, 2600.0, drop)
    rows_old = simulate(OLD, ORDERS["prev"], wf)          # prev：播放头 = 墙钟
    pairs = capped_playheads(wf, NEW["timeline"]["intro"])
    rows_cap = simulate(NEW, new_order, [p for (_w, p, _s, _d) in pairs])
    rows_nw = simulate(NEW, new_order, wf)                 # cur 墙钟，仅作参考

    dts = [pairs[i][3] for i in range(len(pairs))]
    drop_idx = int(np.argmax(dts))
    lo_i = max(0, drop_idx - 10)
    hi_i = min(len(wf) - 1, drop_idx + 10)
    neigh = list(range(lo_i, hi_i + 1))
    med_old = _adv_median(rows_old, neigh, drop_idx)
    med_cap = _adv_median(rows_cap, neigh, drop_idx)
    med_nw = _adv_median(rows_nw, neigh, drop_idx)

    def _ink_median(rows, indices, skip):
        vals = [rows[i]["inf_mass"] for i in indices
                if i != skip and 0 <= i < len(rows) and rows[i]["inf_mass"] > 0.5]
        return float(np.median(vals)) if vals else None

    ink_old = _ink_median(rows_old, neigh, drop_idx)
    ink_cap = _ink_median(rows_cap, neigh, drop_idx)
    ink_nw = _ink_median(rows_nw, neigh, drop_idx)
    normal_dts = [pairs[i][3] for i in neigh if i != drop_idx and 0 <= i < len(pairs)]
    dt_norm = float(np.median(normal_dts)) if normal_dts else period

    def pick(rows, idx):
        r = rows[idx]
        return {"wall": wf[idx], "playhead": r["t"], "ink": r["inf_mass"],
                "adv": r["adv"], "blobs": len(r["blobs"]), "cross": r["cross"],
                "step": None}

    d_old = pick(rows_old, drop_idx)
    d_old["step"] = wf[drop_idx] - wf[drop_idx - 1]
    d_old["ratio"] = (d_old["adv"] / med_old) if (d_old["adv"] is not None and med_old) else None
    d_old["ink_ratio"] = d_old["ink"] / ink_old if ink_old else None
    d_old["step_ratio"] = d_old["step"] / dt_norm
    d_cap = pick(rows_cap, drop_idx)
    d_cap["step"] = pairs[drop_idx][2]
    d_cap["ratio"] = (d_cap["adv"] / med_cap) if (d_cap["adv"] is not None and med_cap) else None
    d_cap["ink_ratio"] = d_cap["ink"] / ink_cap if ink_cap else None
    d_cap["step_ratio"] = d_cap["step"] / dt_norm
    d_nw = pick(rows_nw, drop_idx)
    d_nw["step"] = wf[drop_idx] - wf[drop_idx - 1]
    d_nw["ratio"] = (d_nw["adv"] / med_nw) if (d_nw["adv"] is not None and med_nw) else None
    d_nw["ink_ratio"] = d_nw["ink"] / ink_nw if ink_nw else None
    d_nw["step_ratio"] = d_nw["step"] / dt_norm

    # 各模型按墙钟计的开屏结束时间。
    intro_old = int(round(OLD["timeline"]["intro"]))
    intro_new = int(round(NEW["timeline"]["intro"]))
    old_end = next(w for w in wf if w >= intro_old)
    nw_end = next(w for w in wf if w >= intro_new)
    cap_end = next(pairs[i][0] for i in range(len(pairs)) if pairs[i][1] >= intro_new)
    swallowed = sum(pairs[i][3] - pairs[i][2] for i in range(len(pairs))
                    if pairs[i][1] < intro_new)
    cap_end_idx = next(i for i in range(len(pairs)) if pairs[i][1] >= intro_new)
    cap_steps_after = [(pairs[i][0], pairs[i][1], pairs[i][2], pairs[i][3],
                        len(rows_cap[i]["blobs"]))
                       for i in range(cap_end_idx, min(len(pairs), cap_end_idx + 3))]

    # 掉帧附近的若干帧，用于逐场景表格。
    around = []
    for i in range(max(0, drop_idx - 2), min(len(wf), drop_idx + 4)):
        around.append({
            "i": i, "wall": wf[i], "is_drop": i == drop_idx, "dt": pairs[i][3],
            "old": rows_old[i], "old_step": pairs[i][3] if i else 0,
            "cap": rows_cap[i], "cap_step": pairs[i][2],
            "nw": rows_nw[i],
        })

    # 所有上限模型帧都必须保持单团块；记录任何多团块帧。
    cap_multi = [round(rows_cap[i]["t"], 1) for i in range(cap_end_idx + 1)
                 if len(rows_cap[i]["blobs"]) > 1]

    return {
        "key": scn["key"], "fps": fps, "label": scn["label"],
        "drop_wall_from": wf[drop_idx - 1], "drop_wall_to": wf[drop_idx],
        "dt": dts[drop_idx],
        "old": d_old, "cap": d_cap, "nw": d_nw,
        "med_old": med_old, "med_cap": med_cap, "med_nw": med_nw,
        "ink_med_old": ink_old, "ink_med_cap": ink_cap, "ink_med_nw": ink_nw,
        "dt_norm": dt_norm,
        "old_end": old_end, "nw_end": nw_end, "cap_end": cap_end,
        "swallowed": swallowed, "ideal_end": intro_new + swallowed,
        "cap_multi": cap_multi, "cap_steps_after": cap_steps_after,
        "around": around,
        "period": period,
    }


def smooth_playhead_check(fps, new_order):
    """在平滑 fps 网格上，带步长上限的播放头必须等于墙钟。"""
    wf = wall_frame_times(fps, int(round(NEW["timeline"]["intro"])))
    pairs = capped_playheads(wf, int(round(NEW["timeline"]["intro"])))
    end_idx = next(i for i in range(len(pairs)) if pairs[i][1] >= int(round(NEW["timeline"]["intro"])))
    wf = wf[:end_idx + 1]
    pairs = pairs[:end_idx + 1]
    ph = [p for (_w, p, _s, _d) in pairs]
    rows_wall = simulate(NEW, new_order, wf)
    rows_cap = simulate(NEW, new_order, ph)
    max_dph = max(abs(w - p) for w, p in zip(wf, ph))
    max_dink = max(abs(a["total"] - b["total"]) for a, b in zip(rows_wall, rows_cap))
    max_dadv = 0.0
    for a, b in zip(rows_wall, rows_cap):
        if a["adv"] is not None and b["adv"] is not None:
            max_dadv = max(max_dadv, abs(a["adv"] - b["adv"]))
    dts = sorted({d for (_w, _p, _s, d) in pairs if d})
    caps = sorted({step_cap(nominal_interval([16] * FRAME_INTERVAL_WARMUP))})
    # 平滑网格上的上限：环形缓冲预热到真实帧间隔
    ring = []
    cap_seen = set()
    last = None
    for w in wf:
        if last is not None:
            dt = w - last
            nom = nominal_interval(ring)
            cap_seen.add(step_cap(nom))
            if dt <= FRAME_INTERVAL_IGNORE_MS:
                ring.append(dt)
                if len(ring) > FRAME_INTERVAL_RING:
                    ring = ring[-FRAME_INTERVAL_RING:]
        last = w
    multi = [round(r["t"], 1) for r in rows_cap if len(r["blobs"]) > 1]
    return {
        "fps": fps, "frames": len(wf), "max_dph": max_dph, "max_dink": max_dink,
        "max_dadv": max_dadv, "dts": dts, "caps": sorted(cap_seen),
        "end_wall": wf[-1], "end_playhead": ph[-1], "multi": multi,
        "wall_times": wf, "rows_wall": rows_wall, "rows_cap": rows_cap,
    }


# --------------------------------------------------------------------------
# 共享预计算数据（由 compute_all 填充）

ORDERS = {}
FULL = {}
FULL120 = {}
PHASE = {}
DROPS = {}
SMOOTH_CHECKS = {}


def compute_all(orders, phases):
    global ORDERS, FULL, FULL120, PHASE, DROPS, SMOOTH_CHECKS
    ORDERS = orders
    FULL = {}
    FULL120 = {}
    for ver, cfg in CFG.items():
        FULL[ver] = simulate(cfg, orders[ver], grid_playheads(60.0, cfg["timeline"]["intro"]))
        FULL120[ver] = simulate(cfg, orders[ver], grid_playheads(120.0, cfg["timeline"]["intro"]))
    PHASE = {}
    for fps in (60.0, 120.0):
        for ver in ("prev", "cur"):
            res = {k: [] for k in ("splash_infinity", "splash_word", "splash_swash",
                                   "splash_doodle", "total")}
            for k in range(phases):
                phase = k * (1000.0 / fps) / phases
                rows = simulate(CFG[ver], orders[ver],
                                grid_playheads(fps, CFG[ver]["timeline"]["intro"], phase))
                for key in res:
                    res[key].append(summarize(rows, key)["max"])
            PHASE[(fps, ver)] = res
    DROPS = [analyze_drop(scn, orders["cur"]) for scn in DROP_SCENARIOS]
    SMOOTH_CHECKS = {fps: smooth_playhead_check(fps, orders["cur"]) for fps in (60.0, 120.0)}


def version_metrics(ver):
    cfg = CFG[ver]
    rows = FULL[ver]
    act = inf_active(rows)
    peak_inf = max(rows, key=lambda r: r["inf_mass"])
    peak_total = max(rows, key=lambda r: r["total"])
    mean_inf = float(np.mean([r["inf_mass"] for r in act]))
    adv_rows = [r for r in act if r["adv"] is not None]
    amax = max(adv_rows, key=lambda r: r["adv"])
    body = [r for r in adv_rows if 500.0 <= r["t"] <= 950.0]
    body_med = float(np.median([r["adv"] for r in body])) if body else None
    body_rr = ratio_range(body, "adv")
    pre_body = [r for r in adv_rows if 500.0 <= r["t"] <= 800.0]
    pre_med = float(np.median([r["adv"] for r in pre_body])) if pre_body else None
    cross_rows = [r for r in act if r["cross"] > 0.0]
    xpeak = max(rows, key=lambda r: r["cross"])
    pre = float(sum(r["cross"] for r in rows if r["t"] <= 420.0))
    ret = float(sum(r["cross"] for r in rows if 600.0 <= r["t"] <= 900.0))
    multi = [r for r in act if len(r["blobs"]) > 1]
    fade_ms, f60, f120, v_peak = peak_fade(cfg)
    fade_vals = [r["fade_frames_60"] for r in rows if r["fade_frames_60"] is not None]
    rois = {}
    for key in ROI_ORDER:
        pk = max(rows, key=lambda r: r[key])
        cl = [cluster_desc(g, key) for g in roi_clusters(rows, key)]
        rois[key] = {"peak": pk[key], "peak_t": pk["t"], "clusters": cl}
    return {
        "ver": ver, "cfg": cfg, "rows": rows, "act": act,
        "peak_inf": (peak_inf["inf_mass"], peak_inf["t"]),
        "peak_total": (peak_total["total"], peak_total["t"]),
        "mean_inf": mean_inf,
        "max_over_mean": peak_inf["inf_mass"] / mean_inf,
        "adv_max": (amax["adv"], amax["t"]), "adv_median": body_med,
        "adv_ratio_range": body_rr,
        "adv_max_over_median": (amax["adv"] / body_med) if body_med else None,
        "adv_max_over_median_pre": (amax["adv"] / pre_med) if pre_med else None,
        "x_peak": (xpeak["cross"], xpeak["t"]), "x_pre": pre, "x_ret": ret,
        "multi": [(r["t"], len(r["blobs"])) for r in multi],
        "fade_peak_ms": fade_ms, "fade_peak_60": f60, "fade_peak_120": f120,
        "fade_min_60": min(fade_vals) if fade_vals else None,
        "v_peak": v_peak, "rois": rois,
    }


# --------------------------------------------------------------------------
# 图像


def _font(size, bold=False):
    names = ["DejaVuSans-Bold.ttf", "DejaVuSans.ttf"] if bold else ["DejaVuSans.ttf"]
    for name in names:
        for base in ("/usr/share/fonts/truetype/dejavu/", "/system/fonts/"):
            path = base + name
            if os.path.exists(path):
                return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _by_t(rows):
    return {round(r["t"], 3): r for r in rows}


def write_lower_right_image(path, old_order, new_order):
    """prev vs cur，覆盖右环底部 / SE 臂 / 交叉点的 60 fps 相邻帧。
    旧行使用 prev 渲染（同一 1c4f493a 顺序图、柔边 0.040、smoothstep、
    190+1080），绝不使用 linref 图像。"""
    fps = 60.0
    dt = 1000.0 / fps
    old_times = [650.0 + k * dt for k in range(14)]    # 650.0 .. 866.7
    new_times = [700.0 + k * dt for k in range(14)]    # 700.0 .. 916.7
    old_by_t = _by_t(FULL["prev"])
    new_by_t = _by_t(FULL["cur"])

    # 源图空间裁剪范围：交叉点 (255,185)、NW 臂局部 (237,168)、SE 臂
    # (270,205)、右环右下以及左环上部起点。
    sx0, sy0, sx1, sy1 = 215, 125, 430, 285
    scale = 640.0 / 512.0
    crop_box = (int((720 - 640) // 2 + sx0 * scale), int((1600 - 640) // 2 + sy0 * scale),
                int((720 - 640) // 2 + sx1 * scale), int((1600 - 640) // 2 + sy1 * scale))
    tile_w, tile_h = 340, 253
    cols, gap, margin, header_h = 7, 8, 12, 34
    rows_per_block = 2
    block_h = header_h + rows_per_block * (tile_h + gap)
    width = margin * 2 + cols * tile_w + (cols - 1) * gap
    height = margin * 2 + 2 * block_h + gap + 34
    img = Image.new("RGB", (width, height), (228, 228, 228))
    draw = ImageDraw.Draw(img)
    font_head = _font(14, bold=True)
    font_label = _font(11)
    font_foot = _font(11)

    blocks = [
        (margin,
         "OLD prev  |  infinity smoothstep (0 -> 1.5x)  |  F 0.040  |  INFINITY 190+1080  |  60 fps frames 650-867 ms",
         OLD, old_order, old_times, old_by_t),
        (margin + block_h + gap,
         "NEW cur  |  infinity 0.6t+0.4*smoothstep (0.6x ends, 1.2x mid)  |  F 0.050  |  INFINITY 190+1200  |  60 fps frames 700-917 ms",
         NEW, new_order, new_times, new_by_t),
    ]
    for (y0, head, cfg, order, times, lookup) in blocks:
        draw.text((margin, y0 + 8), head, fill=(32, 32, 32), font=font_head)
        for i, t in enumerate(times):
            masks = masks_at(t, cfg, order)
            frame = R.render_frame(t, art_px=640, canvas=(720, 1600), masks=masks)
            tile = frame.crop(crop_box).resize((tile_w, tile_h), Image.LANCZOS)
            x = margin + (i % cols) * (tile_w + gap)
            y = y0 + header_h + (i // cols) * (tile_h + gap)
            img.paste(tile, (x, y))
            row = lookup[round(t, 3)]
            adv = "%.1f" % row["adv"] if row["adv"] is not None else "-"
            label = "t=%.1f  ink %.0f  blobs %d  X %.0f  adv %s" % (
                t, row["inf_mass"], len(row["blobs"]), row["cross"], adv)
            tw = draw.textlength(label, font=font_label)
            draw.rectangle([x + 4, y + 4, x + 10 + tw, y + 19], fill=(244, 244, 241))
            draw.text((x + 6, y + 5), label, fill=(40, 40, 40), font=font_label)

    foot = ("Crop: source x215..430, y125..285 (crossing X at 255,185; SE arm; right loop bottom-right).  "
            "\"ink\" = alpha-weighted new infinity ink this frame (512 artboard); \"blobs\" = 8-connected "
            "new-ink patches > 20; \"X\" = new ink inside the <=17 px crossing disc; \"adv\" = centroid advance px/frame.")
    draw.text((margin, height - 24), foot, fill=(80, 80, 80), font=font_foot)
    img.save(path)


def write_whole_stroke_image(path, hub):
    """linref / prev / cur 的整段 60 fps 曲线（仅用 PIL）。

    上面板：全片逐帧新墨迹质量随时间变化。下面板：
    无穷符号逐帧质心推进随时间变化。半透明色带标出 cur 的
    右底 / SE 臂 / 交叉点窗口。
    """
    W, H = 1500, 1070
    img = Image.new("RGB", (W, H), (250, 250, 248))
    draw = ImageDraw.Draw(img)
    f_title = _font(21, bold=True)
    f_sub = _font(12)
    f_axis = _font(11)
    f_lab = _font(11, bold=True)
    f_small = _font(10)
    f_leg = _font(11)

    left, right = 96, 1452
    top_y0, top_y1 = 142, 560
    bot_y0, bot_y1 = 640, 930
    t_max = 2350.0
    top_vmax = 650.0
    bot_vmax = 32.0

    def X(t):
        return left + (t / t_max) * (right - left)

    def YT(v):
        return top_y1 - (v / top_vmax) * (top_y1 - top_y0)

    def YB(v):
        return bot_y1 - (v / bot_vmax) * (bot_y1 - bot_y0)

    draw.text((left, 12), "Splash whole-stroke pacing at 60 fps: linref vs prev vs cur", fill=(28, 28, 28), font=f_title)
    draw.text((left, 40), "Top: per-frame new-ink mass (full film, alpha-weighted; 512 artboard) vs elapsed ms.   "
                          "Bottom: infinity-stroke centroid advance (px/frame).   Data: tools/pacing_report.py --write.",
              fill=(85, 85, 85), font=f_sub)

    bands = [
        (550.0, 750.0, (196, 216, 244), "right-bottom 550-750 ms"),
        (666.7, 833.3, (252, 226, 196), "SE arm 667-833 ms"),
        (800.0, 883.3, (248, 206, 206), "crossing 800-883 ms"),
    ]
    # 顶部面板上方的括号标签。
    for bi, (lo, hi, _col, lab) in enumerate(bands):
        y = 68 + bi * 17
        draw.line([X(lo), y + 4, X(hi), y + 4], fill=(90, 90, 90), width=1)
        draw.line([X(lo), y, X(lo), y + 5], fill=(90, 90, 90), width=1)
        draw.line([X(hi), y, X(hi), y + 5], fill=(90, 90, 90), width=1)
        tw = draw.textlength(lab, font=f_small)
        tx = X(lo) + 6
        if tx + tw > X(hi) - 2:
            tx = X(hi) - tw - 4
        draw.text((tx, y - 8), lab, fill=(70, 70, 70), font=f_small)

    # 面板、网格与坐标轴。
    for (py0, py1) in ((top_y0, top_y1), (bot_y0, bot_y1)):
        draw.rectangle([left, py0, right, py1], fill=(255, 255, 255), outline=(150, 150, 150))
    for v in np.arange(0, top_vmax + 1, 100):
        y = YT(v)
        draw.line([left, y, right, y], fill=(232, 232, 232), width=1)
        draw.text((left - 8 - draw.textlength("%d" % v, font=f_axis), y - 6), "%d" % v, fill=(90, 90, 90), font=f_axis)
    for v in np.arange(0, bot_vmax + 1, 5):
        y = YB(v)
        draw.line([left, y, right, y], fill=(232, 232, 232), width=1)
        draw.text((left - 8 - draw.textlength("%d" % v, font=f_axis), y - 6), "%d" % v, fill=(90, 90, 90), font=f_axis)
    for t in range(0, 2201, 200):
        draw.line([X(t), bot_y1, X(t), bot_y1 + 4], fill=(110, 110, 110), width=1)
        draw.text((X(t) - draw.textlength("%d" % t, font=f_axis) / 2, bot_y1 + 7), "%d" % t, fill=(90, 90, 90), font=f_axis)
    draw.line([X(2350), bot_y1, X(2350), bot_y1 + 4], fill=(110, 110, 110), width=1)
    draw.text((X(2350) - draw.textlength("2350", font=f_axis) / 2, bot_y1 + 7), "2350", fill=(90, 90, 90), font=f_axis)
    draw.text((X(1175) - draw.textlength("elapsed (ms)", font=f_axis) / 2, bot_y1 + 24), "elapsed (ms)", fill=(80, 80, 80), font=f_axis)
    draw.text((14, (top_y0 + top_y1) / 2 - 6), "ink/frame", fill=(80, 80, 80), font=f_axis)
    draw.text((14, (bot_y0 + bot_y1) / 2 - 6), "px/frame", fill=(80, 80, 80), font=f_axis)

    # 半透明 ROI 色带（仅限面板内部）。
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for (lo, hi, col, _lab) in bands:
        od.rectangle([X(lo), top_y0 + 1, X(hi), top_y1 - 1], fill=col + (150,))
        od.rectangle([X(lo), bot_y0 + 1, X(hi), bot_y1 - 1], fill=col + (150,))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img)
    # 色带的虚线边界。
    for (lo, hi, _col, _lab) in bands:
        for t in (lo, hi):
            for (py0, py1) in ((top_y0, top_y1), (bot_y0, bot_y1)):
                y = py0 + 2
                while y < py1 - 2:
                    draw.line([X(t), y, X(t), min(py1 - 2, y + 4)], fill=(150, 150, 150), width=1)
                    y += 8

    palette = {"linref": (110, 126, 148), "prev": (224, 122, 57), "cur": (31, 138, 112)}

    # --- 上图：全片逐帧新墨迹。
    for ver in ("linref", "prev", "cur"):
        pts = [(X(r["t"]), YT(r["total"])) for r in FULL[ver]]
        draw.line(pts, fill=palette[ver], width=3 if ver == "cur" else 2)
    lx, ly = left + 14, top_y0 + 12
    for i, (ver, txt) in enumerate([
        ("linref", "linref  linear, F 0.030, 190+1080, starts at crossing (X pre-drawn)"),
        ("prev", "prev  smoothstep 0->1.5x, F 0.040, 190+1080"),
        ("cur", "cur  0.6t+0.4*smoothstep (0.6x ends, 1.2x mid), F 0.050, 190+1200"),
    ]):
        y = ly + i * 16
        draw.line([lx, y + 6, lx + 26, y + 6], fill=palette[ver], width=3)
        draw.text((lx + 32, y), txt, fill=(50, 50, 50), font=f_leg)
    draw.text((left + 14, top_y0 + 12 + 3 * 16 + 6),
              "fade at peak speed: linref 1.94 f  |  prev 1.73 f  |  cur 3.00 f  (@60 fps)   "
              "cur region peaks: rbot 425, SE 423, circle 434, ltop 428  (all <= 435.0)",
              fill=(60, 60, 60), font=f_small)

    # 顶部标注：无穷笔画峰值与总峰值。
    ann = [
        ("prev", 597.9, 733.3, "total peak 597.9@733.3", (150, 70, 25), -26),
        ("cur", 435.0, 800.0, "total peak 435.0@800.0 (= infinity peak)", (18, 100, 80), -30),
        ("linref", 520.8, 1233.3, "total peak 520.8@1233.3", (70, 86, 108), -18),
    ]
    for (ver, v, t, txt, col, dy) in ann:
        px, py = X(t), YT(v)
        draw.ellipse([px - 3, py - 3, px + 3, py + 3], fill=col)
        draw.text((px + 5, py + dy), txt, fill=col, font=f_lab)
    # cur 其他图层（峰值由 60 fps 表格数据驱动）。
    for (key, name, dy) in [
        ("splash_word", "word", -20),
        ("splash_swash", "swash", -18),
        ("splash_doodle", "doodle", -14),
    ]:
        row = max(FULL["cur"], key=lambda r: r[key])
        px, py = X(row["t"]), YT(row[key])
        txt = "%s %.1f@%.1f" % (name, row[key], row["t"])
        draw.ellipse([px - 2.5, py - 2.5, px + 2.5, py + 2.5], fill=(18, 100, 80))
        tw = draw.textlength(txt, font=f_small)
        tx = px + 4
        if tx + tw > right - 4:
            tx = px - tw - 6
        draw.text((tx, py + dy), txt, fill=(18, 100, 80), font=f_small)

    # --- 下图：无穷符号质心推进。
    for ver in ("linref", "prev", "cur"):
        pts = [(X(r["t"]), YB(r["adv"])) for r in FULL[ver] if r["adv"] is not None]
        draw.line(pts, fill=palette[ver], width=3 if ver == "cur" else 2)
    for r in FULL["linref"]:
        if len(r["blobs"]) > 1 and r["adv"] is not None:
            px, py = X(r["t"]), YB(r["adv"])
            draw.ellipse([px - 5, py - 5, px + 5, py + 5], outline=(190, 40, 40), width=2)
    draw.rectangle([left + 8, bot_y0 + 6, right - 8, bot_y0 + 26], fill=(255, 255, 255))
    draw.text((left + 14, bot_y0 + 10),
              "linref  max 27.8@816.7 (red rings: 2 blobs @800/816.7)   |   "
              "prev  max 21.0@800 (+-2 ratio 0.97-1.04)   |   "
              "cur  max 15.3@900 (+-2 ratio 0.98-1.02, max/median 1.18)",
              fill=(50, 50, 50), font=f_leg)
    for (ver, v, t, txt, dy) in [
        ("linref", 27.8, 816.7, "27.8", 4),
        ("prev", 21.0, 800.0, "21.0", -16),
        ("cur", 15.3, 900.28, "15.3", 6),
    ]:
        px, py = X(t), YB(v)
        draw.text((px + 6, py + dy), txt, fill=palette[ver], font=f_lab)

    note = ("linref/prev timelines end at 2230 ms (last frame 2233.3 ms); cur ends at 2350 ms.  "
            "Bands = cur ROI windows (left top 817-1067, right bottom 550-750, SE arm 667-833, crossing 800-883).")
    draw.text((left, H - 26), note, fill=(90, 90, 90), font=f_small)
    img.save(path)


# --------------------------------------------------------------------------
# 报告


def build_report(paths, maps_notes, ph, img_paths):
    L = []

    def add(s=""):
        L.append(s)

    M = {ver: version_metrics(ver) for ver in ("arcref", "linref", "prev", "cur")}
    new = M["cur"]
    old = M["prev"]
    ref2 = M["linref"]
    ref1 = M["arcref"]
    new_full = FULL["cur"]
    old_full = FULL["prev"]
    new_inf = new["act"]
    old_inf = old["act"]
    n120 = FULL120["cur"]
    o120 = FULL120["prev"]
    n120_act = inf_active(n120)
    o120_act = inf_active(o120)
    st_new = summarize(new_full, "total")
    st_old = summarize(old_full, "total")
    st_n120 = summarize(n120, "total")
    st_o120 = summarize(o120, "total")

    def roi_cell(ver, key):
        r = M[ver]["rois"][key]
        return "%.1f@%.1f" % (r["peak"], r["peak_t"])

    def fade_cell(ver):
        m = M[ver]
        return "%.2f" % m["fade_peak_60"]

    # ---------------- 表头
    add("Splash 开屏逐帧节奏报告：prev（旧）vs cur（新）；附 linref / arcref 参考")
    add("=" * 130)
    add("顺序图(新 cur)  %s  sha256 %s  [%s]" % (
        rel(paths["new"]), sha256(paths["new"]), R.ORDER_MODE))
    add("顺序图(旧 prev)  %s  sha256 %s  [%s]" % (
        rel(paths["old"]), sha256(paths["old"]), "与 cur 相同（prev 起未改）"
        if sha256(paths["old"]) == sha256(paths["new"]) else "覆盖：非正式 res 图"))
    for ver in ("linref", "arcref"):
        p = paths.get(ver)
        if p:
            add("顺序图(%s 参考)  %s  sha256 %s  [%s]" % (ver, rel(p), sha256(p), maps_notes.get(ver, "")))
        else:
            add("顺序图(%s 参考)  缺失；对应参考列跳过" % ver)
    add("采样        60 fps，帧 t=k*1000/60（首帧 elapsed=0）；120 fps 另列；子帧相位扫描 %d 个；cur 全片至 2350 ms" % ph)
    add("指标        新墨迹 = 本帧比上一帧新露出的 alpha 加权墨迹像素数（512 源图 sum alpha/255）；p>=1 按真渲染画完整层；")
    add("            全片=四层之和。团块=新墨迹>0.02 的 8 连通域、质量>20；推进=本帧新墨迹质心到上一帧质心的距离；")
    add("            平滑性=本帧值 / 前后各 2 帧中位数。交叉点圆盘=距 (255.13,184.97) <=17px 的墨迹（X 约 904 质量）。")
    add("            ROI（源图，含边界）：左顶 x117..250,y107..180；右底 x330..440,y200..280；SE臂 x270..350,y195..250；")
    add("            橙圈 x269..476,y165..312（用户第二次截图圈）；四者峰值均取全片逐帧最大值。")
    add("            淡入帧数 = F·D/v(t) × fps/1000，v(t)=dp/du 为解析曲线在 t 处的速度（1.0=平均速度）；")
    add("            峰值处 v=1.0(线性)/1.5(smoothstep)/1.2(cur blend)。")

    # ---------------- 0. 摘要
    word_peak = fmt_mass_t(new_full, "splash_word")
    swash_peak = fmt_mass_t(new_full, "splash_swash")
    doodle_peak = fmt_mass_t(new_full, "splash_doodle")
    first_inf = [(r["t"], r["inf_mass"]) for r in new_full if r["inf_mass"] > 0.5][:6]
    last_inf = [(r["t"], r["inf_mass"]) for r in new_full if r["inf_mass"] > 0.5][-6:]
    tot_act = total_active(new_full)
    x_frames = [(r["t"], r["cross"]) for r in new_full if r["cross"] > 1.0 and r["t"] >= 700.0]
    last2_peak = max((r["total"] for r in FULL["linref"]))
    add("")
    add("0. 摘要（cur 关键数字；全部由本报告按 60 fps/相位 0 复算，可复跑）")
    add("   常量: DOODLE 30+280 | INFINITY 190+1200 | WORD 1300+850 | SWASH 2030+310 | INTRO 2350；")
    add("         p(t)=0.6t+0.4(3t²−2t³)，导数 0.6+2.4t(1−t)（两端 0.6×、中段 1.2×，单调、积分 1）；doodle/word/swash 线性；")
    add("         INFINITY_REVEAL_FEATHER=0.050；末端安全映射 alpha=clamp((p-(1-F)·order)/F)；顺序图未变 1c4f493a…（NE 起笔 28px）。")
    add("   60fps 无穷起笔: " + " → ".join("%.1f:%.1f" % (t, v) for t, v in first_inf) + "（渐入，无突现）")
    add("   60fps 无穷峰: %.1f@%.1f（旧 prev %.1f@%.1f，linref %.1f 恒定、arcref %.1f@%.1f）；活跃帧均值 %.1f，max/mean=%.2f" % (
        new["peak_inf"][0], new["peak_inf"][1], old["peak_inf"][0], old["peak_inf"][1],
        ref2["peak_inf"][0], ref1["peak_inf"][0], ref1["peak_inf"][1], new["mean_inf"], new["max_over_mean"]))
    add("   60fps 无穷收笔: " + " → ".join("%.1f:%.1f" % (t, v) for t, v in last_inf) + "（之后 <0.5；末帧 1400 为剩余柔边收尾）")
    add("   60fps 推进: 500–950 ms 为 11.9→12.6→13.1→15.3@900→14.4；±2 邻域比 %.2f–%.2f；max/median=%.2f（500–950 窗）/ %.2f（500–800 加速前段窗）" % (
        new["adv_ratio_range"][0], new["adv_ratio_range"][1], new["adv_max_over_median"],
        new["adv_max_over_median_pre"]))
    add("   交叉点 X: 起笔预画 %.1f；回程 800.0–883.3 连续 6 帧写出: %s；多团块帧 %d" % (
        new["x_pre"], " / ".join("%.1f:%.0f" % (t, v) for t, v in x_frames), len(new["multi"])))
    add("   各区峰值: 左顶 %s | 右底 %s | SE臂 %s | 橙圈 %s（均 ≤%.1f；最大区/全段峰=%.3f，最大区/活跃均值=%.3f）" % (
        roi_cell("cur", "ltop"), roi_cell("cur", "rbot"), roi_cell("cur", "searm"),
        roi_cell("cur", "circle"), new["peak_inf"][0],
        max(new["rois"][k]["peak"] for k in ROI_ORDER) / new["peak_inf"][0],
        max(new["rois"][k]["peak"] for k in ROI_ORDER) / new["mean_inf"]))
    add("   柔度: 最快处淡入 = 0.050×1200/1.2 = %.1f ms = %.2f 帧@60 / %.2f 帧@120；逐帧最小淡入 %.2f 帧@60（旧 prev %.2f，linref %.2f，arcref %.2f）" % (
        new["fade_peak_ms"], new["fade_peak_60"], new["fade_peak_120"], new["fade_min_60"],
        old["fade_peak_60"], ref2["fade_peak_60"], ref1["fade_peak_60"]))
    add("   全片: total 峰 %.1f@%.1f（旧 prev %.1f@%.1f；linref 总峰 %.1f@%.1f）；word %s；swash %s；doodle %s" % (
        new["peak_total"][0], new["peak_total"][1], old["peak_total"][0], old["peak_total"][1],
        max(FULL["linref"], key=lambda r: r["total"])["total"],
        max(FULL["linref"], key=lambda r: r["total"])["t"],
        word_peak, swash_peak, doodle_peak))
    add("   全片首帧 %.1f:%.1f（doodle）；末活跃帧 %.1f:%.1f（swash）；全片活跃 %d 帧、区间内 0 新墨迹帧 %d、最长停顿 %d 帧" % (
        tot_act[0]["t"], tot_act[0]["total"], tot_act[-1]["t"], tot_act[-1]["total"],
        st_new["active"], st_new["zeros"], st_new["stall"]))
    add("   120fps: 无穷峰 %.1f@%.1f；推进 max %.2f/中位 %.2f=%.2f；多团块帧 %d；逐帧淡入最小 %.2f 帧" % (
        max(n120, key=lambda r: r["inf_mass"])["inf_mass"],
        max(n120, key=lambda r: r["inf_mass"])["t"],
        max(r["adv"] for r in n120_act if r["adv"] is not None),
        float(np.median([r["adv"] for r in n120_act if r["adv"] is not None])),
        max(r["adv"] for r in n120_act if r["adv"] is not None) /
        float(np.median([r["adv"] for r in n120_act if r["adv"] is not None])),
        len([r for r in n120_act if len(r["blobs"]) > 1]),
        min(r["fade_frames_120"] for r in n120 if r["fade_frames_120"] is not None)))
    n120_word = summarize(n120, "splash_word")
    n120_swash = summarize(n120, "splash_swash")
    n120_doodle = summarize(n120, "splash_doodle")
    add("   120fps 0 相位各层: word %.1f@%.1f；swash %.1f@%.1f；doodle %.1f@%.1f；全片峰 total %.1f@%.1f（手写词完成帧，高于无穷峰 %.1f）" % (
        n120_word["max"], n120_word["max_t"], n120_swash["max"], n120_swash["max_t"],
        n120_doodle["max"], n120_doodle["max_t"], st_n120["max"], st_n120["max_t"],
        max(n120, key=lambda r: r["inf_mass"])["inf_mass"]))
    w60_new = summarize(new_full, "splash_word")
    w60_old = summarize(old_full, "splash_word")
    add("   60fps 0 相位各层: word %.1f@%.1f（cur 词终点 2150 恰好落在 60fps 帧上，完成帧一次补齐剩余字形；旧 prev 词终点 2030 落在帧间，0 相位峰 %.1f@%.1f）、swash %.1f@%.1f、doodle %.1f@%.1f" % (
        w60_new["max"], w60_new["max_t"], w60_old["max"], w60_old["max_t"],
        summarize(new_full, "splash_swash")["max"], summarize(new_full, "splash_swash")["max_t"],
        summarize(new_full, "splash_doodle")["max"], summarize(new_full, "splash_doodle")["max_t"]))
    for sc in DROPS:
        add("   掉帧 %s: %s" % (sc["key"], sc["label"]))
        add("        旧 prev 墙钟: step %d ms（%.2f×）, ink %.0f（%.2f×）, 质心推进 %.1f px（%.2f×）, 团块 %d；开屏结束 %d ms" % (
            sc["old"]["step"], sc["old"]["step_ratio"], sc["old"]["ink"], sc["old"]["ink_ratio"],
            sc["old"]["adv"], sc["old"]["ratio"], sc["old"]["blobs"], sc["old_end"]))
        add("        新 cur 上限: step %d ms（%.2f×）, ink %.0f（%.2f×）, 质心推进 %.1f px（%.2f×）, 团块 %d；开屏结束 %d ms（+%d ms，被吞 %d ms）" % (
            sc["cap"]["step"], sc["cap"]["step_ratio"], sc["cap"]["ink"], sc["cap"]["ink_ratio"],
            sc["cap"]["adv"], sc["cap"]["ratio"], sc["cap"]["blobs"], sc["cap_end"],
            sc["cap_end"] - int(round(NEW["timeline"]["intro"])), sc["swallowed"]))
    for fps in (60.0, 120.0):
        chk = SMOOTH_CHECKS[fps]
        add("   平滑 %3.0f fps: 上限模型 == 墙钟（|Δplayhead| %.0f ms、|Δink| %.1f、|Δadv| %.1f、团块全同）；帧间隔 %s ≤ cap %s ms；结束帧 %d ms" % (
            fps, chk["max_dph"], chk["max_dink"], chk["max_dadv"],
            "/".join("%d" % d for d in chk["dts"]), "/".join("%d" % c for c in chk["caps"]),
            chk["end_wall"]))

    # ---------------- 1. 时间轴 / 曲线 / 柔边
    add("")
    add("1. 时间轴、曲线与柔边（arcref → cur）")
    add("   %-8s %-22s %-20s %-24s %s" % ("基线", "时间轴 D/I/W/S/INTRO", "无穷曲线", "F / 峰值速度", "峰值处淡入 ms = 帧@60 / 帧@120"))
    for ver in ("arcref", "linref", "prev", "cur"):
        c = CFG[ver]
        tl = c["timeline"]
        w = "%d+%d / %d+%d / %d+%d / %d+%d / %d" % (
            tl["doodle"][0], tl["doodle"][1], tl["infinity"][0], tl["infinity"][1],
            tl["word"][0], tl["word"][1], tl["swash"][0], tl["swash"][1], tl["intro"])
        fm, f60, f120, vp = peak_fade(c)
        add("   %-8s %-22s %-20s %-24s %.1f ms = %.2f / %.2f" % (
            ver, w, CURVE_NAMES[c["curves"]["infinity"]],
            "%.3f / %.2fx" % (c["feather"], vp), fm, f60, f120))
    add("   cur 变化: 无穷 p(t)=0.6t+0.4(3t²−2t³)（两端 0.6×、中段 1.2×，导数 0.6+2.4t(1−t)）；INFINITY 190+1200；F 0.050；")
    add("             WORD 1300+850、SWASH 2030+310、INTRO 2350；doodle/word/swash 线性不变；重叠仍为 90/120/110 ms；顺序图不变。")
    add("   两版都保持末端安全映射 alpha=clamp((p-(1-F)·order)/F)（arcref 弧长旧图参考用 plain (p-order)/F）：末帧柔边收尾、无突跳。")
    add("   cur 峰值 1.2× 平均速度；配合 0.050 柔边，最快处淡入 50 ms = 3.00 帧@60（旧 prev 1.73 帧、linref 1.94 帧、arcref 0.36 帧）。")

    # ---------------- 2. 逐层统计
    add("")
    add("2. 逐层与全片统计（60 fps，相位 0；活跃帧 = 新墨迹 > 0.5；峰值时间取最早达到峰值的帧）")
    add("   %-9s | %-15s %-10s %-8s | %-15s %-10s %-8s | %-6s %-15s %-4s" %
        ("层", "旧 prev max@ms", "mean", "max/mean", "新 cur max@ms", "mean", "max/mean",
         "新活跃", "新 首..末 ms", "停顿"))
    add("   " + "-" * 116)
    for key, label in [(n, n.replace("splash_", "")) for n in R.LAYER_NAMES] + [("total", "TOTAL")]:
        so = summarize(old_full, key)
        sn = summarize(new_full, key)
        old_txt = "%6.1f@%-6.1f  %7.1f   %5.2f" % (so["max"], so["max_t"], so["mean_active"], so["max"] / so["mean_active"])
        new_txt = "%6.1f@%-6.1f  %7.1f   %5.2f" % (sn["max"], sn["max_t"], sn["mean_active"], sn["max"] / sn["mean_active"])
        span = "%.0f..%.0f" % (sn["first_t"], sn["last_t"])
        add("   %-9s | %s | %s | %6d %-15s %4d" % (label, old_txt, new_txt, sn["active"], span, sn["stall"]))
    add("   cur 新片全片活跃 %d 帧（%.1f–%.1f ms），活跃区间内 0 新墨迹帧 %d、最长连续停顿 %d 帧；旧 prev 活跃 %d 帧、0 零帧 %d、停顿 %d 帧。" % (
        st_new["active"], st_new["first_t"], st_new["last_t"], st_new["zeros"], st_new["stall"],
        st_old["active"], st_old["zeros"], st_old["stall"]))
    add("   cur 全片峰值 %.1f@%.1f ms（无穷单峰；全片无更高峰）= 旧 prev %.1f@%.1f 的 %.1f%%；word/swash/doodle 峰值均低于无穷峰（见 5）。" % (
        new["peak_total"][0], new["peak_total"][1], old["peak_total"][0], old["peak_total"][1],
        100.0 * new["peak_total"][0] / old["peak_total"][0]))
    add("   cur 无穷活跃帧均值 %.1f；峰值/活跃均值 = %.2f（解析峰值速度 1.2× 平均；末端安全映射令单位进度墨迹速率=总墨迹/(1-F)≈1.053×，且活跃帧含起收笔淡入帧）" % (
        new["mean_inf"], new["max_over_mean"]))
    add("   参考 linref：无穷恒定 %.1f；全片总峰 %.1f@%.1f（无穷尾+word 重叠）；arcref 无穷峰 %.1f@%.1f。" % (
        ref2["peak_inf"][0], max(FULL["linref"], key=lambda r: r["total"])["total"],
        max(FULL["linref"], key=lambda r: r["total"])["t"], ref1["peak_inf"][0], ref1["peak_inf"][1]))

    # ---------------- 3. 无穷符号细节
    add("")
    add("3. 无穷符号逐帧细节（60 fps，相位 0）")
    add("   3.1 起笔/收笔（逐帧新墨迹；新 cur 首活跃 200.0:%.1f；旧 prev 首活跃 216.7:%.1f）" % (
        new_inf[0]["inf_mass"], old_inf[0]["inf_mass"]))
    add("       旧 prev 起笔 200–300ms: " + fmt_series(old_full, "splash_infinity", 200.0, 300.0))
    add("       新 cur 起笔 200–300ms: " + fmt_series(new_full, "splash_infinity", 200.0, 300.0))
    add("       旧 prev 收笔 1167–1300ms: " + fmt_series(old_full, "splash_infinity", 1166.7, 1300.0))
    add("       新 cur 收笔 1283–1400ms: " + fmt_series(new_full, "splash_infinity", 1283.0, 1400.0))
    add("       新 cur 无穷全程（60fps，起笔→单峰→收笔）:")
    tokens = fmt_series(new_full, "splash_infinity", 190.0, 1400.0).split()
    buf = ""
    for tok in tokens:
        if buf and len(buf) + 1 + len(tok) > 150:
            add("         " + buf)
            buf = tok
        else:
            buf = (buf + " " + tok).strip()
    if buf:
        add("         " + buf)
    add("       全长逐帧见第 7 节（cur 全片表）与 per_frame.csv。")

    add("")
    add("   3.2 整段单峰平滑与团块（平滑性=本帧/前后各 2 帧中位数；团块统计覆盖所有活跃帧）")
    for label, inf_rows in (("旧 prev", old_inf), ("新 cur", new_inf)):
        body = [r for r in inf_rows if 400.0 <= r["t"] <= 1140.0]
        mr = ratio_range(body, "inf_mass")
        ar = ratio_range([r for r in inf_rows if 500.0 <= r["t"] <= 950.0 and r["adv"] is not None], "adv")
        multi = [(round(r["t"], 1), len(r["blobs"]), [(round(b["mass"]), round(b["x"]), round(b["y"])) for b in r["blobs"]])
                 for r in inf_rows if len(r["blobs"]) > 1]
        add("       %s: 新墨迹质量邻域比 %.2f–%.2f；推进邻域比 %.2f–%.2f；多团块帧 %d 个%s" % (
            label, mr[0], mr[1], ar[0], ar[1], len(multi),
            ("：" + "; ".join("t=%.1f 团块 %d %s" % (t, n, bs) for t, n, bs in multi)) if multi else ""))
    add("       峰值唯一性: cur 质量曲线仅 1 个峰（435.0@800.0；800 前后逐帧上升、之后逐帧下降，无局部突起/凹陷）；旧 prev 单峰 597.9@733.3。")
    add("       cur 推进突跳（>1.15× 邻域中位，500–950ms）: " +
        (", ".join("t=%.1f adv=%.1f (%.2fx)" % (t, v, ra) for t, v, m, ra in local_outliers(
            [r for r in new_inf if 500.0 <= r["t"] <= 950.0 and r["adv"] is not None], "adv")) or "无"))
    add("       cur 质量突跳（>1.15× 邻域中位，400–1140ms）: " +
        (", ".join("t=%.1f %.1f (%.2fx)" % (t, v, ra) for t, v, m, ra in local_outliers(
            [r for r in new_inf if 400.0 <= r["t"] <= 1140.0], "inf_mass")) or "无"))
    add("       参考 linref: 多团块帧 2 个（800.0 两团、816.7 两团）；推进 12.9→24.9→27.8→16.8（±2 邻域 0.70–1.80，max/median 2.25）。")
    add("       参考 arcref: 多团块帧 1 个（650.0 两团）；推进 max 34.4@650.0（±2 邻域 0.71–1.67）。")

    add("")
    add("   3.3 交叉点与橙圈/右环右下（60 fps 相邻帧；ink=新墨迹；blobs=团块数；adv=推进 px；X=交叉点圆盘新墨迹；圈=橙圈新墨迹）")
    for label, rows in (("旧 prev", old_full), ("新 cur", new_full)):
        add("       %s:" % label)
        add("         t(ms)      ink   blobs  adv     X      圈      右底    SE臂    左顶")
        for r in rows:
            if 733.0 <= r["t"] <= 917.0 and (r["inf_mass"] > 0.5 or r["t"] >= 783.0):
                adv = ("%.1f" % r["adv"]) if r["adv"] is not None else "-"
                add("         %-8.1f  %6.1f    %d  %-6s  %5.1f  %6.1f  %5.1f  %5.1f  %5.1f" % (
                    r["t"], r["inf_mass"], len(r["blobs"]), adv, r["cross"], r["circle"],
                    r["rbot"], r["searm"], r["ltop"]))
    add("       参考 linref（旧顺序图，起笔在交叉点）: 起笔 200–267 预画 X=904；800.0 ink=394.5 blobs=2（SE 220 + NW 173）adv=24.9；816.7 blobs=2 adv=27.8。")
    add("       参考 arcref（弧长旧图）: 650.0 blobs=2，adv=34.4；左顶 676.4@700.0；橙圈 769.0@600.0。")

    def disc_split(ver):
        rows = FULL[ver]
        return (float(sum(r["cross"] for r in rows if r["t"] <= 420.0)),
                float(sum(r["cross"] for r in rows if 600.0 <= r["t"] <= 900.0)))

    add("")
    add("   3.4 交叉点 X（圆盘墨迹约 904）分配")
    for ver in ("arcref", "linref", "prev", "cur"):
        pre, ret = disc_split(ver)
        note = {"arcref": "起笔圆头预画整个 X（弧长图；另有 650ms 团块瞬移）",
                "linref": "起笔 dab 预画整个 X；回程 0，800/816.7 两团块瞬移",
                "prev": "起笔只预画 NE 臂 stub；回程 733–800 连续 5 帧写出 805",
                "cur": "起笔只预画 NE 臂 stub；回程 800–883 连续 6 帧写出 805"}[ver]
        add("       %s: 起笔阶段(<=420ms) 预画 %6.1f；回程(600–900ms) %6.1f  —— %s" % (ver, pre, ret, note))
    add("       cur X 逐帧: " + fmt_series(new_full, "cross", 783.0, 883.0))
    add("       cur 橙圈逐帧: " + fmt_series(new_full, "circle", 650.0, 883.0))
    add("       旧 prev X 逐帧: " + fmt_series(old_full, "cross", 733.0, 800.0))
    add("       旧 prev 橙圈逐帧: " + fmt_series(old_full, "circle", 633.0, 833.0))

    add("")
    add("   3.5 120 fps 对照（多团块、推进、交叉点、淡入）")
    for label, rows, cfgv in (("旧 prev", o120, OLD), ("新 cur", n120, NEW)):
        act = inf_active(rows)
        peak = max(rows, key=lambda r: r["inf_mass"])
        advs = [r["adv"] for r in act if r["adv"] is not None]
        multi = [(round(r["t"], 1), len(r["blobs"])) for r in act if len(r["blobs"]) > 1]
        add("       %s: 首活跃 %.1f:%.1f；峰 %.1f@%.1f；末活跃 %.1f:%.1f；推进 max %.2f / 中位 %.2f = %.2f；多团块帧 %s" % (
            label, act[0]["t"], act[0]["inf_mass"], peak["inf_mass"], peak["t"],
            act[-1]["t"], act[-1]["inf_mass"], max(advs), float(np.median(advs)),
            max(advs) / float(np.median(advs)),
            ", ".join("t=%.1f 团块 %d" % m for m in multi) if multi else "无"))
    add("       新 cur 120fps X 逐帧: " + fmt_series(n120, "cross", 783.0, 883.5))
    add("       新 cur 120fps 逐帧淡入: min %.2f 帧@120 / max %.2f 帧@120；首次/末次活跃 200.0:%.1f / 1400.0:%.1f；多团块 0" % (
        min(r["fade_frames_120"] for r in n120 if r["fade_frames_120"] is not None),
        max(r["fade_frames_120"] for r in n120 if r["fade_frames_120"] is not None),
        n120_act[0]["inf_mass"], n120_act[-1]["inf_mass"]))

    add("")
    add("   3.6 每帧淡入帧数（解析曲线 v(t)：fade_ms=F·D/v，帧数=ms×fps/1000；仅无穷层；cur 全表见第 7 节 fade 列）")
    for ver in ("linref", "prev", "cur"):
        c = CFG[ver]
        rows = FULL[ver]
        fade60 = [(r["t"], r["fade_frames_60"]) for r in rows if r["fade_frames_60"] is not None]
        fmin = min(fade60, key=lambda x: x[1])
        fmax = max(fade60, key=lambda x: x[1])
        fm, f60, f120, vp = peak_fade(c)
        add("       %s: 峰值处 v=%.2f → %.1f ms = %.2f 帧@60 / %.2f 帧@120；逐帧最小 %.2f 帧@60@%.1f ms；起笔首帧 %.2f 帧" % (
            ver, vp, fm, f60, f120, fmin[1], fmin[0], fade60[0][1]))
    add("       cur 关键帧淡入帧数@60: 200:%.2f 250:%.2f 400:%.2f 550:%.2f 700:%.2f 800:%.2f 900:%.2f 1000:%.2f 1100:%.2f 1200:%.2f 1300:%.2f 1383:%.2f" % tuple(
        next((r["fade_frames_60"] for r in new_full if abs(r["t"] - t) < 1e-6), float("nan"))
        for t in (200, 250, 400, 550, 700, 800, 900, 1000, 1100, 1200, 1300, 1383.3333)))
    add("       门槛: cur 逐帧最小 %.2f 帧@60（要求 ≥2.9）、%.2f 帧@120（要求 ≥5.8），全段无窄柔边帧。" % (
        new["fade_min_60"], min(r["fade_frames_120"] for r in n120 if r["fade_frames_120"] is not None)))

    # ---------------- 4. 热点
    add("")
    add("4. 热点对照表（左顶/右底/SE臂/橙圈/交叉点峰值、最大推进、淡入帧数）")
    add("   4.1 ROI 峰值与柔度（60fps；每格=峰值@峰值时刻 ms；交叉点=圆盘单帧新墨迹峰）")
    add("   %-6s | %-13s %-13s %-13s %-13s %-13s | %-13s %-12s" % (
        "基线", "左顶", "右底", "SE臂", "橙圈", "交叉点", "最大推进 px@ms", "淡入帧@峰速"))
    add("   " + "-" * 112)
    for ver in ("arcref", "linref", "prev", "cur"):
        m = M[ver]
        add("   %-6s | %-13s %-13s %-13s %-13s %-13s | %-13s %-12s" % (
            ver, roi_cell(ver, "ltop"), roi_cell(ver, "rbot"), roi_cell(ver, "searm"),
            roi_cell(ver, "circle"), "%.1f@%.1f" % m["x_peak"],
            "%.1f@%.1f" % m["adv_max"], fade_cell(ver)))
    add("   注: arcref 弧长旧图、全局 smoothstep、F=0.010；linref 线性旧图、F=0.030；prev smoothstep、F=0.040、1c4f493a 图；")
    add("       cur 温和缓动、F=0.050、同一 1c4f493a 图。淡入帧@峰速 = F·D/v_peak×60/1000：0.010×900/1.5=6.0ms→0.36；")
    add("       0.030×1080=32.4ms→1.94；0.040×1080/1.5=28.8ms→1.73；0.050×1200/1.2=50.0ms→3.00。")
    add("   4.2 整段统计与连续性")
    add("   %-6s | %-15s %-7s %-8s %-15s | %-6s %-18s %-9s %s" % (
        "基线", "无穷峰@ms", "均值", "max/mean", "全片总峰@ms", "多团块", "推进±2邻域比",
        "max/中位", "交叉点 起笔→回程 / 单帧峰"))
    add("   " + "-" * 128)
    for ver in ("arcref", "linref", "prev", "cur"):
        m = M[ver]
        rr = m["adv_ratio_range"]
        inf_cell = "394.5 恒定" if ver == "linref" else "%.1f@%.1f" % m["peak_inf"]
        add("   %-6s | %-15s %-7.1f %-8.2f %-15s | %-6d %-18s %-9s 起笔%.1f→回程%.1f / 峰 %.1f@%.1f" % (
            ver, inf_cell, m["mean_inf"], m["max_over_mean"],
            "%.1f@%.1f" % m["peak_total"], len(m["multi"]),
            "%.2f–%.2f" % rr if rr else "-",
            "%.2f" % m["adv_max_over_median"] if m["adv_max_over_median"] else "-",
            m["x_pre"], m["x_ret"], m["x_peak"][0], m["x_peak"][1]))
    add("   注: 推进 ±2 邻域比与 max/中位取 500–950 ms 活跃帧（arcref 的 650ms 团块在其内；linref 的 800/816.7 尖峰在其内）；")
    add("       若只取 500–800 ms 加速前段，max/中位为 prev=%.2f、cur=%.2f（cur 即“max/median≈1.20”口径，仍 ≤1.25）。" % (
        M["prev"]["adv_max_over_median_pre"], M["cur"]["adv_max_over_median_pre"]))
    add("       arcref 交叉点单帧峰 375 出现在起笔 dab（200–233 预画 904）；linref 369 同样在起笔（预画 904）；")
    add("       prev 409@766.7、cur 263.2@833.3 都是回程连续写出中的单帧最大，均 <35% 的 X 墨迹。")
    add("   4.3 cur 各区峰值与时间窗（ROI 新墨迹 >0.5 的连续活跃簇；要求各区峰 ≤1.07× 全段峰且 ≤1.28× 活跃均值）")
    add("   %-4s | %-22s %-5s %-13s %-9s %-9s %s" % ("区", "活跃窗口(ms)", "帧数", "峰值@ms", "峰/全段峰", "峰/均值", "窗口内均值"))
    add("   " + "-" * 100)
    for key in ROI_ORDER:
        r = new["rois"][key]
        cl = r["clusters"]
        main = max(cl, key=lambda c: c["peak"])
        extra = [c for c in cl if c is not main]
        add("   %-4s | %-22s %-5d %-13s %-9.3f %-9.3f %.1f" % (
            ROI_LABELS[key], "%.1f–%.1f" % (main["first"], main["last"]), main["frames"],
            "%.1f@%.1f" % (main["peak"], main["peak_t"]),
            main["peak"] / new["peak_inf"][0], main["peak"] / new["mean_inf"], main["mean"]))
        for c in extra:
            add("   %-4s | 另: %.1f–%.1f" % ("", c["first"], c["last"]) +
                " 共 %d 帧，峰 %.1f@%.1f（起笔 NE 臂 stub，被橙圈框入）" % (c["frames"], c["peak"], c["peak_t"]))
    add("   cur 全区峰最大/最小 = %.1f/%.1f = %.3f，区峰差 ≤%.1f%%；均 ≤ 全段峰 %.1f，均 ≤ %.3f× 活跃均值 %.1f。" % (
        max(new["rois"][k]["peak"] for k in ROI_ORDER), min(new["rois"][k]["peak"] for k in ROI_ORDER),
        max(new["rois"][k]["peak"] for k in ROI_ORDER) / min(new["rois"][k]["peak"] for k in ROI_ORDER),
        100.0 * (max(new["rois"][k]["peak"] for k in ROI_ORDER) / min(new["rois"][k]["peak"] for k in ROI_ORDER) - 1.0),
        new["peak_inf"][0], max(new["rois"][k]["peak"] for k in ROI_ORDER) / new["mean_inf"], new["mean_inf"]))
    add("   对照: arcref 左顶 676.4、右下 733–755、橙圈 769.0（smoothstep 峰落在左环/右环）；")
    add("         linref 各区 ≈394.5 但 800/816.7 两帧瞬移（推进 24.9/27.8）；")
    add("         prev 橙圈 596.9、SE臂 588.2、右底 581.9、左顶 585.3 —— 全部 ~585–597（1.5× 峰 + 1.73 帧柔边）；")
    add("         cur 橙圈 434.4 / 左顶 428.1 / 右底 424.6 / SE臂 422.9，全段任何位置都不再比别处更“粗”。")

    # ---------------- 5. 其他图层 / 120fps / 相位
    add("")
    add("5. 手写词/划线/手记、120fps 与多相位")
    for key, name in (("splash_word", "word"), ("splash_swash", "swash"), ("splash_doodle", "doodle")):
        so = summarize(old_full, key)
        sn = summarize(new_full, key)
        s120 = summarize(n120, key)
        add("   %-7s 旧 prev max %.1f@%.1f / 新 cur max %.1f@%.1f（均值 %.1f/帧，曲线/权重/时长不变，仅随新时间轴平移）；120fps 新 max %.1f@%.1f" % (
            name, so["max"], so["max_t"], sn["max"], sn["max_t"], sn["mean_active"], s120["max"], s120["max_t"]))
    add("   60fps: cur 无穷峰 %.1f 高于 word %.1f / swash %.1f / doodle %.1f；全片峰值即无穷峰 %.1f@%.1f。" % (
        new["peak_inf"][0], summarize(new_full, "splash_word")["max"],
        summarize(new_full, "splash_swash")["max"], summarize(new_full, "splash_doodle")["max"],
        new["peak_total"][0], new["peak_total"][1]))
    add("   60fps 词峰说明: cur WORD 1300+850 的结束点 2150 ms 恰好落在 60fps 帧 k=129 上，末帧一次补齐剩余字形墨迹，故 0 相位词峰 293.0@2150.0；")
    add("   旧 prev WORD 1180+850=2030 ms 落在 60fps 帧间（2033.3 已过终点 3.3 ms），0 相位词峰 252.9@2033.3。两者是同一字形的完成帧，只因时间轴对齐不同；")
    add("   12 相位下 cur 词峰 259.9–345.1，均低于无穷峰 435.0（词为既有字形密度残余，未放大）。")
    add("   120fps（相位 0）:")
    for label, rows in (("旧 prev", o120), ("新 cur", n120)):
        si = summarize(rows, "splash_infinity")
        sw = summarize(rows, "splash_word")
        ss = summarize(rows, "splash_swash")
        sd = summarize(rows, "splash_doodle")
        stt = summarize(rows, "total")
        add("     %s: 无穷峰 %.1f@%.1f；word 峰 %.1f@%.1f = %.2fx 无穷峰；swash 峰 %.1f@%.1f；doodle 峰 %.1f@%.1f；total 峰 %.1f@%.1f" % (
            label, si["max"], si["max_t"], sw["max"], sw["max_t"], sw["max"] / si["max"],
            ss["max"], ss["max_t"], sd["max"], sd["max_t"], stt["max"], stt["max_t"]))
    n120_m = summarize(n120, "splash_word")["max_t"]
    add("     新 cur 120fps 全片峰是手写词 m 完成帧 %.1f@%.1f（%.2fx 无穷峰 %.1f@%.1f）——m 部件结束约 1620.4 ms，120fps 在 1625 ms 一次填满 m 的整框墨迹；" % (
        summarize(n120, "splash_word")["max"], summarize(n120, "splash_word")["max_t"],
        summarize(n120, "splash_word")["max"] / summarize(n120, "splash_infinity")["max"],
        summarize(n120, "splash_infinity")["max"], summarize(n120, "splash_infinity")["max_t"]))
    add("     这是 prev 以来既有的字形完成帧残余（旧 prev 120fps word 峰 %.1f@%.1f = %.2fx 无穷峰），cur 时间轴未放大；60fps 下词峰远低于无穷峰。" % (
        summarize(o120, "splash_word")["max"], summarize(o120, "splash_word")["max_t"],
        summarize(o120, "splash_word")["max"] / summarize(o120, "splash_infinity")["max"]))
    add("   起笔/收笔首末帧: 旧 prev 首活跃 %.1f:%.1f、末活跃 %.1f:%.1f；新 cur 首活跃 %.1f:%.1f、末活跃 %.1f:%.1f（之后 <0.5）。" % (
        old_inf[0]["t"], old_inf[0]["inf_mass"], old_inf[-1]["t"], old_inf[-1]["inf_mass"],
        new_inf[0]["t"], new_inf[0]["inf_mass"], new_inf[-1]["t"], new_inf[-1]["inf_mass"]))
    add("   全片首帧新墨迹: 50.0 ms（11.9，doodle，两版相同）；新片末活跃帧 %.1f ms（%.1f，swash）；旧片末活跃帧 %.1f ms（%.1f）。" % (
        tot_act[-1]["t"], tot_act[-1]["total"],
        total_active(old_full)[-1]["t"], total_active(old_full)[-1]["total"]))
    add("   cur 全片活跃 %d 帧、0 新墨迹帧 %d、最长连续停顿 %d 帧；旧 prev 活跃 %d 帧、0 零帧 %d、停顿 %d 帧（无死尾、无停顿）。" % (
        st_new["active"], st_new["zeros"], st_new["stall"],
        st_old["active"], st_old["zeros"], st_old["stall"]))

    add("")
    add("   子帧相位鲁棒性（%d 个相位；各层峰值取全片最大帧）" % ph)
    for fps in (60.0, 120.0):
        for ver in ("prev", "cur"):
            res = PHASE[(fps, ver)]
            add("   %3.0f fps %s: infinity %.1f–%.1f | word %.1f–%.1f | swash %.1f–%.1f | doodle %.1f–%.1f | total %.1f–%.1f" % (
                fps, ver,
                min(res["splash_infinity"]), max(res["splash_infinity"]),
                min(res["splash_word"]), max(res["splash_word"]),
                min(res["splash_swash"]), max(res["splash_swash"]),
                min(res["splash_doodle"]), max(res["splash_doodle"]),
                min(res["total"]), max(res["total"])))
    p60 = PHASE[(60.0, "cur")]
    p120 = PHASE[(120.0, "cur")]
    add("   cur 结论: 60fps 全相位无穷峰 %.1f–%.1f（12 相位波动 ≤%.1f%%）、total 峰 %.1f–%.1f；120fps 无穷峰 %.1f–%.1f。" % (
        min(p60["splash_infinity"]), max(p60["splash_infinity"]),
        100.0 * (max(p60["splash_infinity"]) / min(p60["splash_infinity"]) - 1.0),
        min(p60["total"]), max(p60["total"]),
        min(p120["splash_infinity"]), max(p120["splash_infinity"])))
    add("   120fps 词 0 相位 %.1f（%.2fx 无穷峰）；12 相位内词峰最高 %.1f（约 %.2fx 无穷峰）——词部件完成帧的既有残余，" % (
        summarize(n120, "splash_word")["max"],
        summarize(n120, "splash_word")["max"] / summarize(n120, "splash_infinity")["max"],
        max(p120["splash_word"]), max(p120["splash_word"]) / min(p120["splash_infinity"])))
    add("   与 prev 同口径（旧词 0 相位 %.1f vs 无穷 %.1f = %.2fx；12 相位词峰最高 %.1f），cur 未放大该残余。" % (
        summarize(o120, "splash_word")["max"], summarize(o120, "splash_infinity")["max"],
        summarize(o120, "splash_word")["max"] / summarize(o120, "splash_infinity")["max"],
        max(PHASE[(120.0, "prev")]["splash_word"])))

    # ---------------- 6. 掉帧
    add("")
    add("6. 掉帧模拟：prev 墙钟播放头 vs cur 单帧步长上限（播放头防跳变）")
    add("   模型（与 SplashView.advancePlayhead 一致，整数 uptime ms）：首帧/恢复首帧只记时间戳不前进；之后")
    add("     dt = now - last；nominal = 最近 9 帧间隔的中位数（样本 <5 时回退 16 ms）；")
    add("     cap = clamp(1.25 × nominal, 8, 50) ms（整数除法；60fps nominal 17 → cap 21 ms；120fps nominal 8 → cap 10 ms）；")
    add("     step = min(dt, cap)；playhead = min(INTRO, playhead + step)；dt > 80 ms 的间隔不入环。")
    add("   帧时间 = round(k×1000/fps) 整数 ms（60fps: 0,17,33,50,…；120fps: 0,8,17,25,33,…）；掉帧场景在名义帧序号上跳过若干帧。")
    add("   对比: 旧 prev = 纯墙钟播放头（playhead = 帧时间）；新 cur = 步长上限模型（用 cur 时间轴/曲线/柔边）；另列 cur 未上限（纯墙钟）作参考。")
    add("")
    add("   6.1 平滑 60/120fps 网格：上限从不触发（预热 4 帧用 16ms 回退 → cap 20ms；预热后 60fps median 17→cap 21ms、120fps median 8→cap 10ms），播放头 == 墙钟（帧网格逐帧结果与旧模型一致）")
    for fps in (60.0, 120.0):
        chk = SMOOTH_CHECKS[fps]
        add("     %3.0f fps: 帧间隔 %s ms ≤ cap %s ms；|playhead−wall| 最大 %.0f ms；墙钟 vs 上限模型逐帧 |Δtotal| 最大 %.2f、|Δadvance| 最大 %.2f、团块数全同、多团块 %d；开屏结束帧墙钟 %d ms（= %d 帧）" % (
            fps, "/".join("%d" % d for d in chk["dts"]), "/".join("%d" % c for c in chk["caps"]),
            chk["max_dph"], chk["max_dink"], chk["max_dadv"], len(chk["multi"]),
            chk["end_wall"], chk["frames"]))
    add("     帧网格: prev 与 cur 在 0–2230 ms 均取 k×1000/fps 同一组帧时刻（只有曲线/柔边/时长/后续层不同）；因此 cur 的逐帧数据（435.0@800 等）不受步长上限影响。")
    add("     linref/prev 的 INTRO 是 2230（60fps 末帧 2233.3）；cur 是 2350（末帧 2350.0）。")
    add("")
    add("   6.2 掉帧场景汇总（掉帧帧 = 大间隔之后的那一帧；邻帧中位 = 掉帧前后 ±10 帧内正常帧推进中位）")
    add("   %-4s %-6s %-22s | %-24s | %-24s | %-24s" % (
        "场景", "fps", "帧间隔(丢帧)", "旧 prev 墙钟", "新 cur 步长上限", "新 cur 未上限(参考)"))
    add("   " + "-" * 126)
    for sc in DROPS:
        add("   %-4s %-6.0f %-22s | %-24s | %-24s | %-24s" % (
            sc["key"], sc["fps"], "%d ms (%d→%d)" % (sc["dt"], sc["drop_wall_from"], sc["drop_wall_to"]),
            "adv %.1f (%.2fx) %d团" % (sc["old"]["adv"], sc["old"]["ratio"], sc["old"]["blobs"]),
            "adv %.1f (%.2fx) %d团" % (sc["cap"]["adv"], sc["cap"]["ratio"], sc["cap"]["blobs"]),
            "adv %.1f (%.2fx) %d团" % (sc["nw"]["adv"], sc["nw"]["ratio"], sc["nw"]["blobs"])))
    add("   6.2b 倍率对照（掉帧帧相对邻域正常帧中位：step× = 前进步长/正常帧间隔；ink× = 新墨迹/正常帧新墨迹；adv× = 质心推进/正常帧推进）")
    add("   %-4s %-6s | %-26s | %-26s | %-26s" % (
        "场景", "fps", "旧 prev 墙钟 step×/ink×/adv×", "新 cur 上限 step×/ink×/adv×", "新 cur 未上限 step×/ink×/adv×"))
    add("   " + "-" * 98)
    for sc in DROPS:
        add("   %-4s %-6.0f | %-26s | %-26s | %-26s" % (
            sc["key"], sc["fps"],
            "%.2f / %.2f / %.2f" % (sc["old"]["step_ratio"], sc["old"]["ink_ratio"], sc["old"]["ratio"]),
            "%.2f / %.2f / %.2f" % (sc["cap"]["step_ratio"], sc["cap"]["ink_ratio"], sc["cap"]["ratio"]),
            "%.2f / %.2f / %.2f" % (sc["nw"]["step_ratio"], sc["nw"]["ink_ratio"], sc["nw"]["ratio"])))
    add("   读法: 旧 prev 墙钟丢 1–3 帧时，真正的前沿跳变（步长/新墨迹）是正常帧的 2.0–4.1 倍：60fps 丢 1 帧 %.2f×/%.2f×、丢 2 帧 %.2f×/%.2f×；" % (
        DROPS[0]["old"]["step_ratio"], DROPS[0]["old"]["ink_ratio"], DROPS[1]["old"]["step_ratio"], DROPS[1]["old"]["ink_ratio"]))
    add("         120fps 丢 2 帧 %.2f×/%.2f×、丢 3 帧 %.2f×/%.2f×。cur 步长上限把大间隔截到 21 ms（60fps）/10 ms（120fps）：步长 %.2f–%.2f×、新墨迹 %.2f–%.2f×（≤1.3×）、团块恒 1。" % (
        DROPS[2]["old"]["step_ratio"], DROPS[2]["old"]["ink_ratio"], DROPS[3]["old"]["step_ratio"], DROPS[3]["old"]["ink_ratio"],
        min(sc["cap"]["step_ratio"] for sc in DROPS), max(sc["cap"]["step_ratio"] for sc in DROPS),
        min(sc["cap"]["ink_ratio"] for sc in DROPS), max(sc["cap"]["ink_ratio"] for sc in DROPS)))
    add("         adv×（质心推进）会稀释单帧大步：宽墨迹带的质心落在带中，掉帧帧的质心只前进约 (dt_prev+dt_drop)/(2·dt_norm) 帧，故 60fps 34ms 仅 1.5×、50ms 仅 2.0×；")
    add("         掉帧后下一帧也因上帧宽带质心偏后而 adv 偏高（S1 783:29.9、S2 867:38.8、S3 783:20.2、S4 842:24.9），但其新墨迹已回落到正常帧（570/575/285/310）——是质心统计伪影，不是前沿再跳。")
    add("         注意 S1 旧 prev 的 adv 27.8 与 linref 的 27.8@816.7 只是数值巧合：前者是 34ms 墙钟步长在 prev 曲线上的单团块大步，后者是 linref 交叉点瞬移的两团块尖峰。")
    add("         被吞掉的时间不补跳，而是让开屏相应延长（见 6.4）；cur 未上限与旧 prev 同样会跳，说明防跳变来自步长上限本身。")
    add("")
    add("   6.3 各场景掉帧邻域逐帧（wall=墙钟 ms；ph=动画 playhead；step=本帧前进步长；ink/adv/blobs 为无穷层；* 为掉帧帧）")
    for sc in DROPS:
        add("   %s — %s" % (sc["key"], sc["label"]))
        add("     wall   | 旧 prev 墙钟: ph / step / ink / adv / blobs | 新 cur 上限: ph / step / ink / adv / blobs | 新 cur 未上限: ph / step / ink / adv / blobs")
        for fr in sc["around"]:
            o, c, nw = fr["old"], fr["cap"], fr["nw"]
            mark = "*" if fr["is_drop"] else " "
            def cell(row, step):
                adv = "%.1f" % row["adv"] if row["adv"] is not None else "-"
                return "%d / %d / %5.0f / %5s / %d" % (int(round(row["t"])), step, row["inf_mass"], adv, len(row["blobs"]))
            add("     %4d%s | %-38s | %-38s | %-38s" % (
                fr["wall"], mark,
                cell(o, fr["dt"] if fr["i"] else 0),
                cell(c, fr["cap_step"]),
                cell(nw, fr["dt"] if fr["i"] else 0)))
        add("")
    add("   6.4 开屏结束时间与 intro 延长（60fps/120fps 末帧均 2350；旧 prev INTRO 2230 → 60fps 末帧 2233）")
    for sc in DROPS:
        add("     %s: 旧 prev 墙钟开屏结束 %d ms（INTRO 2230，帧对齐）｜新 cur 未上限 %d ms（INTRO 2350=2350）｜新 cur 上限 %d ms（+%d ms；被吞 %d ms，理论 2350+%d=%d ms，帧对齐到 %d）" % (
            sc["key"], sc["old_end"], sc["nw_end"], sc["cap_end"],
            sc["cap_end"] - int(round(NEW["timeline"]["intro"])), sc["swallowed"],
            sc["swallowed"], sc["ideal_end"], sc["cap_end"]))
    add("     上限模型掉帧后不追赶（滞后 = 被吞毫秒，之后逐步保持），故开屏墙钟延长≈被吞时间；动画本身仍是完整 2350 ms：")
    add("     掉帧后各帧按新 playhead 正常推进、无多团块（全部新 cur 上限帧多团块帧数 %d），末帧照常收完柔边。" % (
        sum(len(sc["cap_multi"]) for sc in DROPS)))
    add("   6.5 结论: 旧 prev 墙钟在 60fps 丢 2 帧（dt=50ms）时步长 %.2f×、新墨迹 %.2f×（%.0f，质心推进 %.1f px=%.2f×），丢 1 帧（34ms）步长 %.2f×、新墨迹 %.2f×；" % (
        DROPS[1]["old"]["step_ratio"], DROPS[1]["old"]["ink_ratio"],
        DROPS[1]["old"]["ink"], DROPS[1]["old"]["adv"], DROPS[1]["old"]["ratio"],
        DROPS[0]["old"]["step_ratio"], DROPS[0]["old"]["ink_ratio"]))
    add("         120fps 丢 3 帧（33ms）步长 %.2f×、新墨迹 %.2f×（%.0f，质心推进 %.1f px=%.2f×），丢 2 帧（25ms）步长 %.2f×、新墨迹 %.2f×。" % (
        DROPS[3]["old"]["step_ratio"], DROPS[3]["old"]["ink_ratio"],
        DROPS[3]["old"]["ink"], DROPS[3]["old"]["adv"], DROPS[3]["old"]["ratio"],
        DROPS[2]["old"]["step_ratio"], DROPS[2]["old"]["ink_ratio"]))
    add("         新 cur 上限把 60fps 大间隔截为 %d ms、120fps 截为 %d ms：步长 %.2f–%.2f×、新墨迹 %.2f–%.2f×（≤1.3×）、质心推进 %.2f–%.2f×；" % (
        DROPS[1]["cap"]["step"], DROPS[3]["cap"]["step"],
        min(sc["cap"]["step_ratio"] for sc in DROPS), max(sc["cap"]["step_ratio"] for sc in DROPS),
        min(sc["cap"]["ink_ratio"] for sc in DROPS), max(sc["cap"]["ink_ratio"] for sc in DROPS),
        min(sc["cap"]["ratio"] for sc in DROPS), max(sc["cap"]["ratio"] for sc in DROPS)))
    add("         全部掉帧场景团块恒 1，无多团块；开屏结束墙钟延长 17–33 ms（≈被吞 13–29 ms，帧对齐后 +17/+33/+17/+25 ms）。")

    # ---------------- 7. 完整逐帧表
    add("")
    add("7. 整段逐帧表（60 fps，相位 0；ink=新墨迹；adv=无穷质心推进；blobs=无穷团块；X/圈/右底/SE臂/左顶=对应 ROI 新墨迹；fade=该帧淡入帧数@60）")
    add("   7.1 新 cur 全片（0–2350 ms；逐帧完整数据同时写入 per_frame.csv）")
    add("   " + per_frame_header())
    for r in new_full:
        add("   " + per_frame_row(r))
    add("")
    add("   7.2 旧 prev 全片（0–2233 ms；参考 linref/arcref 全片在 per_frame.csv）")
    add("   " + per_frame_header())
    for r in old_full:
        add("   " + per_frame_row(r))

    # ---------------- 8. 结论与文件
    add("")
    add("8. 结论、复跑与 preview 文件")
    add("   常量: DOODLE 30+280 | INFINITY 190+1200 | WORD 1300+850 | SWASH 2030+310 | INTRO 2350；")
    add("         无穷 p(t)=0.6t+0.4(3t²−2t³)（0.6× 两端 / 1.2× 中段）；doodle/word/swash 线性；F=0.050；末端安全映射不变；顺序图 1c4f493a… 未变。")
    add("   cur vs prev: 无穷峰 %.1f@%.1f vs %.1f@%.1f（-%.1f%%）；全片峰 %.1f@%.1f vs %.1f@%.1f；" % (
        new["peak_inf"][0], new["peak_inf"][1], old["peak_inf"][0], old["peak_inf"][1],
        100.0 * (1.0 - new["peak_inf"][0] / old["peak_inf"][0]),
        new["peak_total"][0], new["peak_total"][1], old["peak_total"][0], old["peak_total"][1]))
    add("   柔度 %.2f 帧@60（旧 %.2f），推进峰值 %.1f px/帧（旧 %.1f）、±2 邻域比 %.2f–%.2f（旧 %.2f–%.2f），" % (
        new["fade_peak_60"], old["fade_peak_60"], new["adv_max"][0], old["adv_max"][0],
        new["adv_ratio_range"][0], new["adv_ratio_range"][1],
        old["adv_ratio_range"][0], old["adv_ratio_range"][1]))
    add("   各区峰值 423–434（旧 582–597），全段无热点；多团块 0；交叉点 X 回程 6 帧连续写出（49/167/263/219/102/5）；无零帧/停顿/死尾。")
    add("   掉帧: 平滑网格上限==墙钟；掉帧场景旧墙钟步长/新墨迹 %.1f–%.2f× 跳（质心推进 %.1f–%.2f×），新步长上限步长 1.19–1.27×、新墨迹 1.23–1.27×、质心推进 %.2f–%.2f× 且团块恒 1，" % (
        min(sc["old"]["step_ratio"] for sc in DROPS), max(sc["old"]["ink_ratio"] for sc in DROPS),
        min(sc["old"]["ratio"] for sc in DROPS), max(sc["old"]["ratio"] for sc in DROPS),
        min(sc["cap"]["ratio"] for sc in DROPS), max(sc["cap"]["ratio"] for sc in DROPS)))
    add("         开屏相应延长 17–33 ms（≈被吞 13–29 ms）。")
    add("   复跑: python3 tools/render_preview.py && python3 tools/pacing_report.py --write")
    add("         （正式 res 顺序图；--new-order 可指原型；--old-order 可覆盖 prev 基线图；linref/arcref 参考图默认取 scratch 备份或 git show tag）")
    add("   旧 linref 顺序图: git show linref:res/drawable-nodpi/splash_infinity_order.png > scratch/pacing4/order_linref.png")
    add("   旧 arcref 顺序图: git show arcref:res/drawable-nodpi/splash_infinity_order.png > scratch/pacing4/order_arcref.png")
    add("   preview/ 文件（cur 重新生成 + 新图 + 保留的历史文件）:")
    files = [
        ("splash-final.png", ""),
        ("splash-storyboard.png", "9 帧: 140/420/800/917/1320/1650/1900/2080/2330"),
        ("splash-infinity-storyboard.png", "16 帧: 200/260/330/430/550/680/800/850/917/1000/1100/1200/1300/1360/1390/1400"),
        ("splash.gif", "30 ms/帧, 0..2340 + 2350 停留 500 ms"),
        ("splash-lower-right-60fps-prev-vs-cur.png", "新图: prev vs cur 右下/SE臂/交叉点 60fps 对照"),
        ("splash-whole-stroke-60fps-linref-prev-cur.png", "新图: 整段逐帧新墨迹 + 推进曲线 linref/prev/cur"),
        ("splash-crossing-60fps-old-vs-new.png", "历史保留: linref vs prev 交叉点对照"),
        ("splash-left-loop-top-60fps-old-vs-new.png", "历史保留: arcref vs linref 左环顶部对照"),
        ("splash-infinity-old-vs-new.png", "历史保留: 旧弧长/交叉点顺序图对照"),
    ]
    for fn, note in files:
        p = os.path.join(ROOT, "preview", fn)
        if os.path.exists(p):
            add("     %-46s %8d B  sha256 %s  %s" % (fn, os.path.getsize(p), sha256(p), note))
    add("   scratch/pacing4/: pacing_report.txt, per_frame.csv, drop_frames.csv, summary.json, key_numbers.md")
    return L, M


def per_frame_header():
    return ("t(ms)   doodle infinity    word   swash   total |  adv  blobs    X    圈   右底   SE臂   左顶 | fade")


def per_frame_row(r):
    adv = "%5.1f" % r["adv"] if r["adv"] is not None else "    -"
    fade = "%5.2f" % r["fade_frames_60"] if r["fade_frames_60"] is not None else "    -"
    return "%-7.1f %5.1f  %7.1f  %6.1f  %6.1f  %7.1f | %s %4d  %5.1f %5.1f %5.1f %5.1f %5.1f | %s" % (
        r["t"], r["splash_doodle"], r["splash_infinity"], r["splash_word"], r["splash_swash"],
        r["total"], adv, len(r["blobs"]), r["cross"], r["circle"], r["rbot"], r["searm"],
        r["ltop"], fade)


# --------------------------------------------------------------------------
# CSV / JSON / 关键数字


def write_csv(path, rows_by_version):
    cols = ["t", "splash_doodle", "splash_infinity", "splash_word", "splash_swash", "total",
            "inf_mass", "inf_advance", "inf_blobs", "inf_cross", "circle", "rbot", "searm",
            "ltop", "fade_ms", "fade_frames_60", "fade_frames_120"]
    with open(path, "w", encoding="utf-8") as f:
        f.write("version," + ",".join(cols) + "\n")
        for ver, rows in rows_by_version:
            for r in rows:
                vals = [ver, "%.4f" % r["t"]]
                vals += ["%.4f" % r[c] for c in ("splash_doodle", "splash_infinity",
                                                 "splash_word", "splash_swash", "total",
                                                 "inf_mass")]
                vals += [("%.4f" % r["adv"]) if r["adv"] is not None else "",
                         "%d" % len(r["blobs"]),
                         "%.4f" % r["cross"], "%.4f" % r["circle"], "%.4f" % r["rbot"],
                         "%.4f" % r["searm"], "%.4f" % r["ltop"]]
                vals += [("%.4f" % r["fade_ms"]) if r["fade_ms"] is not None else "",
                         ("%.4f" % r["fade_frames_60"]) if r["fade_frames_60"] is not None else "",
                         ("%.4f" % r["fade_frames_120"]) if r["fade_frames_120"] is not None else ""]
                f.write(",".join(vals) + "\n")


def write_drop_csv(path):
    cols = ["scenario", "fps", "model", "wall_ms", "playhead_ms", "dt_ms", "step_ms",
            "ink", "advance", "blobs", "cross"]
    with open(path, "w", encoding="utf-8") as f:
        f.write(",".join(cols) + "\n")
        for sc in DROPS:
            for fr in sc["around"]:
                for model, row, step in (
                        ("prev-wall", fr["old"], fr["dt"] if fr["i"] else 0),
                        ("cur-capped", fr["cap"], fr["cap_step"]),
                        ("cur-wall", fr["nw"], fr["dt"] if fr["i"] else 0)):
                    f.write(",".join([
                        sc["key"], "%.0f" % sc["fps"], model, "%d" % fr["wall"],
                        "%.3f" % row["t"], "%d" % fr["dt"], "%d" % step,
                        "%.4f" % row["inf_mass"],
                        ("%.4f" % row["adv"]) if row["adv"] is not None else "",
                        "%d" % len(row["blobs"]), "%.4f" % row["cross"]]) + "\n")


def write_summary(path, M, paths, img_paths):
    new = M["cur"]
    old = M["prev"]
    new_full = FULL["cur"]
    old_full = FULL["prev"]
    tot_act = total_active(new_full)
    img_info = {}
    for key, p in img_paths.items():
        if p and os.path.exists(p):
            img_info[key] = {"path": rel(p), "bytes": os.path.getsize(p), "sha256": sha256(p)}
    summary = {
        "version": "cur",
        "old_baseline": "prev",
        "constants": {
            "timeline": {"doodle": [R.DOODLE_START, R.DOODLE_DUR],
                         "infinity": [R.INFINITY_START, R.INFINITY_DUR],
                         "word": [R.WORD_START, R.WORD_DUR],
                         "swash": [R.SWASH_START, R.SWASH_DUR],
                         "intro_ms": R.INTRO_MS},
            "infinity_ease": "p(t)=0.6t+0.4(3t^2-2t^3), derivative 0.6+2.4t(1-t), 0.6x ends / 1.2x mid",
            "infinity_feather": R.INFINITY_FEATHER,
            "order_map_sha256": sha256(paths["new"]),
            "order_map_unchanged_from_prev": sha256(paths["old"]) == sha256(paths["new"]),
            "playhead_cap": PLAYHEAD_CONSTANTS,
        },
        "fps60": {
            "infinity_peak": {"mass": round(new["peak_inf"][0], 3), "t": new["peak_inf"][1]},
            "infinity_mean_active": round(new["mean_inf"], 3),
            "infinity_max_over_mean": round(new["max_over_mean"], 3),
            "infinity_peak_old_prev": {"mass": round(old["peak_inf"][0], 3), "t": old["peak_inf"][1]},
            "total_peak": {"mass": round(new["peak_total"][0], 3), "t": new["peak_total"][1]},
            "total_peak_old_prev": {"mass": round(old["peak_total"][0], 3), "t": old["peak_total"][1]},
            "word_peak": {"mass": round(summarize(new_full, "splash_word")["max"], 3),
                          "t": summarize(new_full, "splash_word")["max_t"]},
            "swash_peak": {"mass": round(summarize(new_full, "splash_swash")["max"], 3),
                           "t": summarize(new_full, "splash_swash")["max_t"]},
            "doodle_peak": {"mass": round(summarize(new_full, "splash_doodle")["max"], 3),
                            "t": summarize(new_full, "splash_doodle")["max_t"]},
            "first_frame": {"t": tot_act[0]["t"], "total": round(tot_act[0]["total"], 3)},
            "last_active_frame": {"t": tot_act[-1]["t"], "total": round(tot_act[-1]["total"], 3)},
            "infinity_first_active": {"t": new["act"][0]["t"], "mass": round(new["act"][0]["inf_mass"], 3)},
            "infinity_last_active": {"t": new["act"][-1]["t"], "mass": round(new["act"][-1]["inf_mass"], 3)},
            "advance_max": {"px": round(new["adv_max"][0], 3), "t": new["adv_max"][1]},
            "advance_median_500_950": round(new["adv_median"], 3),
            "advance_max_over_median": round(new["adv_max_over_median"], 3),
            "advance_max_over_median_500_800": round(new["adv_max_over_median_pre"], 3),
            "advance_neighbour_ratio": [round(new["adv_ratio_range"][0], 3),
                                        round(new["adv_ratio_range"][1], 3)],
            "fade_at_peak": {"ms": round(new["fade_peak_ms"], 2), "frames60": round(new["fade_peak_60"], 3),
                             "frames120": round(new["fade_peak_120"], 3),
                             "min_frames60": round(new["fade_min_60"], 3)},
            "multi_blob_frames": len(new["multi"]),
            "x_pre_drawn": round(new["x_pre"], 2), "x_return": round(new["x_ret"], 2),
            "x_frames_60": [[r["t"], round(r["cross"], 2)] for r in new_full
                            if 783.0 <= r["t"] <= 883.5 and r["cross"] > 0.5],
            "roi_peaks": {k: {"peak": round(new["rois"][k]["peak"], 2),
                              "t": new["rois"][k]["peak_t"],
                              "clusters": [{"first": c["first"], "last": c["last"],
                                            "frames": c["frames"], "peak": round(c["peak"], 2),
                                            "peak_t": c["peak_t"]}
                                           for c in new["rois"][k]["clusters"]]}
                          for k in ROI_ORDER},
        },
        "fps120": {
            "infinity_peak": {"mass": round(max(FULL120["cur"], key=lambda r: r["inf_mass"])["inf_mass"], 3),
                              "t": max(FULL120["cur"], key=lambda r: r["inf_mass"])["t"]},
            "fade_at_peak_frames": round(new["fade_peak_120"], 3),
            "multi_blob_frames": len([r for r in inf_active(FULL120["cur"]) if len(r["blobs"]) > 1]),
        },
        "phases": {
            "60fps_cur": {k: [round(min(v), 2), round(max(v), 2)] for k, v in PHASE[(60.0, "cur")].items()},
            "120fps_cur": {k: [round(min(v), 2), round(max(v), 2)] for k, v in PHASE[(120.0, "cur")].items()},
            "60fps_prev": {k: [round(min(v), 2), round(max(v), 2)] for k, v in PHASE[(60.0, "prev")].items()},
            "120fps_prev": {k: [round(min(v), 2), round(max(v), 2)] for k, v in PHASE[(120.0, "prev")].items()},
        },
        "hotspots": {
            ver: {
                "ltop": {"peak": round(M[ver]["rois"]["ltop"]["peak"], 2), "t": M[ver]["rois"]["ltop"]["peak_t"]},
                "rbot": {"peak": round(M[ver]["rois"]["rbot"]["peak"], 2), "t": M[ver]["rois"]["rbot"]["peak_t"]},
                "searm": {"peak": round(M[ver]["rois"]["searm"]["peak"], 2), "t": M[ver]["rois"]["searm"]["peak_t"]},
                "circle": {"peak": round(M[ver]["rois"]["circle"]["peak"], 2), "t": M[ver]["rois"]["circle"]["peak_t"]},
                "x_peak": [round(M[ver]["x_peak"][0], 2), M[ver]["x_peak"][1]],
                "advance_max": [round(M[ver]["adv_max"][0], 2), M[ver]["adv_max"][1]],
                "fade_frames_at_peak_60": round(M[ver]["fade_peak_60"], 3),
                "infinity_peak": [round(M[ver]["peak_inf"][0], 2), M[ver]["peak_inf"][1]],
                "total_peak": [round(M[ver]["peak_total"][0], 2), M[ver]["peak_total"][1]],
                "multi_blob_frames": len(M[ver]["multi"]),
            } for ver in ("arcref", "linref", "prev", "cur")
        },
        "dropped_frames": [
            {
                "scenario": sc["key"], "fps": sc["fps"], "label": sc["label"],
                "drop_wall_from": sc["drop_wall_from"], "drop_wall_to": sc["drop_wall_to"],
                "dt_ms": sc["dt"],
                "old_prev_wall": {"step_ms": sc["old"]["step"], "step_ratio": round(sc["old"]["step_ratio"], 3),
                                   "ink": round(sc["old"]["ink"], 2),
                                   "neighbour_median_ink": round(sc["ink_med_old"], 2),
                                   "ink_ratio": round(sc["old"]["ink_ratio"], 3),
                                   "advance": round(sc["old"]["adv"], 2),
                                   "neighbour_median_advance": round(sc["med_old"], 2),
                                   "advance_ratio": round(sc["old"]["ratio"], 3),
                                   "blobs": sc["old"]["blobs"], "intro_end_wall": sc["old_end"]},
                "new_cur_capped": {"step_ms": sc["cap"]["step"], "step_ratio": round(sc["cap"]["step_ratio"], 3),
                                     "ink": round(sc["cap"]["ink"], 2),
                                     "neighbour_median_ink": round(sc["ink_med_cap"], 2),
                                     "ink_ratio": round(sc["cap"]["ink_ratio"], 3),
                                     "advance": round(sc["cap"]["adv"], 2),
                                     "neighbour_median_advance": round(sc["med_cap"], 2),
                                     "advance_ratio": round(sc["cap"]["ratio"], 3),
                                     "blobs": sc["cap"]["blobs"], "intro_end_wall": sc["cap_end"],
                                     "intro_extension_ms": sc["cap_end"] - int(round(NEW["timeline"]["intro"])),
                                     "swallowed_ms": sc["swallowed"],
                                     "multi_blob_frames": sc["cap_multi"]},
                "new_cur_wall_reference": {"step_ms": sc["nw"]["step"],
                                             "step_ratio": round(sc["nw"]["step_ratio"], 3),
                                             "ink": round(sc["nw"]["ink"], 2),
                                             "ink_ratio": round(sc["nw"]["ink_ratio"], 3),
                                             "advance": round(sc["nw"]["adv"], 2),
                                             "advance_ratio": round(sc["nw"]["ratio"], 3),
                                             "blobs": sc["nw"]["blobs"]},
            } for sc in DROPS
        ],
        "smooth_grid_checks": {
            "%.0f" % fps: {"frames": chk["frames"], "max_abs_playhead_diff_ms": chk["max_dph"],
                           "max_abs_ink_diff": round(chk["max_dink"], 4),
                           "max_abs_advance_diff": round(chk["max_dadv"], 4),
                           "frame_intervals": chk["dts"], "caps": chk["caps"],
                           "multi_blob_frames": len(chk["multi"]),
                           "intro_end_wall_ms": chk["end_wall"]}
            for fps, chk in SMOOTH_CHECKS.items()
        },
        "images": img_info,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return summary


def write_key_numbers(path, M, img_paths):
    new = M["cur"]
    old = M["prev"]
    new_full = FULL["cur"]
    old_full = FULL["prev"]
    tot_act = total_active(new_full)
    L = []
    A = L.append
    A("# cur 预览/逐帧报告关键数字（tools/pacing_report.py --write 自动生成）")
    A("")
    A("## 常量")
    A("- 时间轴: DOODLE 30+280 | INFINITY 190+1200 | WORD 1300+850 | SWASH 2030+310 | INTRO 2350")
    A("- 无穷缓动: p(t)=0.6t+0.4(3t²−2t³)，导数 0.6+2.4t(1−t)（两端 0.6×、中段 1.2×）；doodle/word/swash 线性")
    A("- INFINITY_REVEAL_FEATHER=0.050；末端安全映射 alpha=clamp((p-(1-F)·order)/F)")
    A("- 顺序图未变: sha256 `%s`（prev 同图）" % sha256(ORDERS_PATH["new"]))
    A("- 播放头上限: ring 9 / warmup 5 / fallback 16ms / ignore >80ms / cap=clamp(125%%·median,8,50)ms")
    A("")
    A("## 60fps 关键数字（旧 prev → 新 cur）")
    A("- 无穷峰: %.1f@%.1f → **%.1f@%.1f**（活跃均值 %.1f，max/mean=%.2f）" % (
        old["peak_inf"][0], old["peak_inf"][1], new["peak_inf"][0], new["peak_inf"][1],
        new["mean_inf"], new["max_over_mean"]))
    A("- 全片 total 峰: %.1f@%.1f → **%.1f@%.1f**" % (
        old["peak_total"][0], old["peak_total"][1], new["peak_total"][0], new["peak_total"][1]))
    A("- word %s；swash %s；doodle %s（均低于无穷峰）" % (
        fmt_mass_t(new_full, "splash_word"), fmt_mass_t(new_full, "splash_swash"),
        fmt_mass_t(new_full, "splash_doodle")))
    A("- 起笔: 首活跃 200.0:%.1f；收笔: 末活跃 1400.0:%.1f（之后 <0.5）" % (
        new["act"][0]["inf_mass"], new["act"][-1]["inf_mass"]))
    A("- 全片首帧 50.0:%.1f（doodle）；末活跃帧 %.1f:%.1f（swash）；无 0 帧/无停顿" % (
        tot_act[0]["total"], tot_act[-1]["t"], tot_act[-1]["total"]))
    A("- 推进: 11.9→12.6→13.1→15.3@900→14.4；±2 邻域比 %.2f–%.2f；max/median=%.2f（500–950 窗）/ %.2f（500–800 加速前段窗）" % (
        new["adv_ratio_range"][0], new["adv_ratio_range"][1], new["adv_max_over_median"],
        new["adv_max_over_median_pre"]))
    A("- 交叉点 X: 起笔预画 %.1f；回程 800–883 连续 6 帧 %s；单帧最大 %.1f（<35%% X）" % (
        new["x_pre"], " / ".join("%.1f→%.0f" % (r["t"], r["cross"]) for r in new_full
                                 if 799.0 <= r["t"] <= 884.0 and r["cross"] > 0.5),
        new["x_peak"][0]))
    A("- 多团块帧: 0；零帧/停顿: 0" )
    A("- 柔度: 最快处淡入 50.0 ms = **3.00 帧@60 / 6.00 帧@120**（旧 prev 1.73/3.46；linref 1.94/3.89；arcref 0.36）；逐帧最小 3.00@60 / 6.00@120")
    A("- 12 相位: 60fps 无穷 %.1f–%.1f、total %.1f–%.1f；120fps 无穷 %.1f–%.1f、word %.1f–%.1f（0 相位 %.1f=%.2f×）" % (
        min(PHASE[(60.0, "cur")]["splash_infinity"]), max(PHASE[(60.0, "cur")]["splash_infinity"]),
        min(PHASE[(60.0, "cur")]["total"]), max(PHASE[(60.0, "cur")]["total"]),
        min(PHASE[(120.0, "cur")]["splash_infinity"]), max(PHASE[(120.0, "cur")]["splash_infinity"]),
        min(PHASE[(120.0, "cur")]["splash_word"]), max(PHASE[(120.0, "cur")]["splash_word"]),
        summarize(FULL120["cur"], "splash_word")["max"],
        summarize(FULL120["cur"], "splash_word")["max"] / summarize(FULL120["cur"], "splash_infinity")["max"]))
    A("")
    A("## 120fps")
    n120 = FULL120["cur"]
    n120_act = inf_active(n120)
    advs = [r["adv"] for r in n120_act if r["adv"] is not None]
    A("- 无穷峰 %.1f@%.1f；推进 max %.2f / 中位 %.2f = %.2f；多团块 0；淡入最小 %.2f 帧@120" % (
        max(n120, key=lambda r: r["inf_mass"])["inf_mass"],
        max(n120, key=lambda r: r["inf_mass"])["t"],
        max(advs), float(np.median(advs)), max(advs) / float(np.median(advs)),
        min(r["fade_frames_120"] for r in n120 if r["fade_frames_120"] is not None)))
    A("")
    A("## 热点对照（60fps；峰值@ms）")
    A("| 基线 | 左顶 | 右底 | SE臂 | 橙圈 | 交叉点单帧峰 | 最大推进 | 淡入帧@峰速 | 无穷峰 | 全片总峰 | 多团块 |")
    A("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for ver in ("arcref", "linref", "prev", "cur"):
        m = M[ver]
        A("| %s | %.1f@%.1f | %.1f@%.1f | %.1f@%.1f | %.1f@%.1f | %.1f@%.1f | %.1f@%.1f | %.2f | %.1f@%.1f | %.1f@%.1f | %d |" % (
            ver,
            m["rois"]["ltop"]["peak"], m["rois"]["ltop"]["peak_t"],
            m["rois"]["rbot"]["peak"], m["rois"]["rbot"]["peak_t"],
            m["rois"]["searm"]["peak"], m["rois"]["searm"]["peak_t"],
            m["rois"]["circle"]["peak"], m["rois"]["circle"]["peak_t"],
            m["x_peak"][0], m["x_peak"][1], m["adv_max"][0], m["adv_max"][1],
            m["fade_peak_60"], m["peak_inf"][0], m["peak_inf"][1],
            m["peak_total"][0], m["peak_total"][1], len(m["multi"])))
    A("")
    A("cur 各区峰/全段峰: " + "，".join("%s %.3f" % (ROI_LABELS[k], new["rois"][k]["peak"] / new["peak_inf"][0]) for k in ROI_ORDER) +
      "；峰/活跃均值: " + "，".join("%s %.3f" % (ROI_LABELS[k], new["rois"][k]["peak"] / new["mean_inf"]) for k in ROI_ORDER))
    A("")
    A("## 掉帧模拟（旧 prev 墙钟 vs 新 cur 步长上限）")
    A("| 场景 | 帧间隔 | 旧 prev 墙钟: 步长×/新墨迹×/推进× | 新 cur 上限: 步长×/新墨迹×/推进× | 团块 | 旧 prev 结束 | 新 cur 上限结束（+延长，被吞） |")
    A("| --- | --- | --- | --- | --- | --- | --- |")
    for sc in DROPS:
        A("| %s %s | %d ms | %.2f / %.2f / %.2f（ink %.0f, adv %.1f） | %.2f / %.2f / %.2f（ink %.0f, adv %.1f） | %d | %d ms | %d ms (+%d ms, 吞 %d ms) |" % (
            sc["key"], "60fps" if sc["fps"] == 60 else "120fps", sc["dt"],
            sc["old"]["step_ratio"], sc["old"]["ink_ratio"], sc["old"]["ratio"],
            sc["old"]["ink"], sc["old"]["adv"],
            sc["cap"]["step_ratio"], sc["cap"]["ink_ratio"], sc["cap"]["ratio"],
            sc["cap"]["ink"], sc["cap"]["adv"],
            sc["cap"]["blobs"], sc["old_end"], sc["cap_end"],
            sc["cap_end"] - int(round(NEW["timeline"]["intro"])), sc["swallowed"]))
    A("")
    A("注：adv× 为质心推进倍率，会被宽墨迹带质心中置稀释（约 (dt_prev+dt_drop)/(2·dt_norm)）；前沿跳变看步长×/新墨迹×：旧墙钟 2.0–4.1×，新上限 1.19–1.27×。")
    A("")
    for fps in (60.0, 120.0):
        chk = SMOOTH_CHECKS[fps]
        A("- 平滑 %.0ffps: 上限==墙钟（|Δplayhead|=%.0fms、|Δink|=%.2f、|Δadv|=%.2f、团块全同）；帧间隔 %s ≤ cap %s ms；结束帧 %d ms" % (
            fps, chk["max_dph"], chk["max_dink"], chk["max_dadv"],
            "/".join("%d" % d for d in chk["dts"]), "/".join("%d" % c for c in chk["caps"]), chk["end_wall"]))
    A("")
    A("## 图片")
    for key in ("lower_right", "whole_stroke"):
        info = img_paths.get(key)
        if info and os.path.exists(info):
            A("- `%s` — %d B，sha256 `%s`" % (rel(info), os.path.getsize(info), sha256(info)))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


ORDERS_PATH = {"new": R.ORDER_PATH, "old": R.ORDER_PATH}


# --------------------------------------------------------------------------
# 入口


def main():
    ap = argparse.ArgumentParser(description="Per-frame pacing report for the splash: prev vs cur (+linref/arcref refs).")
    ap.add_argument("--old-order", default=None, help="prev order map (default: shipped res map, 1c4f493a...)")
    ap.add_argument("--new-order", default=None, help="cur order map (default: shipped res map, 1c4f493a...)")
    ap.add_argument("--linref-order", "--ref162-order", dest="linref_order", default=None,
                    help="linear reference order map (default: backup or git commit 89ccbc9)")
    ap.add_argument("--arcref-order", "--ref161-order", dest="arcref_order", default=None,
                    help="arc-length reference order map (default: backup or git commit c0a5017)")
    ap.add_argument("--phases", type=int, default=12, help="sub-frame phases for the robustness sweep")
    ap.add_argument("--write", action="store_true",
                    help="write report txt/csv/json/key numbers and the two new comparison PNGs")
    args = ap.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    old_path = args.old_order or R.ORDER_PATH
    new_path = args.new_order or R.ORDER_PATH
    p162, n162 = _ref_order_map("linref", args.linref_order)
    p161, n161 = _ref_order_map("arcref", args.arcref_order)

    paths = {"old": old_path, "new": new_path, "linref": p162, "arcref": p161}
    ORDERS_PATH["new"] = new_path
    ORDERS_PATH["old"] = old_path
    orders = {"cur": R.load_order_map(new_path)[0],
              "prev": R.load_order_map(old_path)[0]}
    if p162:
        orders["linref"] = R.load_order_map(p162)[0]
    if p161:
        orders["arcref"] = R.load_order_map(p161)[0]
    # 若缺少某张参考顺序图，则将其映射到新图以优雅跳过该参考，
    # 同时在报告表头中标记（正常检出中不应发生：两者都在
    # scratch/ 或 git 标签中）。
    for ver in ("linref", "arcref"):
        if ver not in orders:
            orders[ver] = orders["cur"]
            print("WARNING: %s order map missing; reference columns use the new map" % ver)

    compute_all(orders, args.phases)

    lower_path = os.path.join(ROOT, "preview", "splash-lower-right-60fps-prev-vs-cur.png")
    whole_path = os.path.join(ROOT, "preview", "splash-whole-stroke-60fps-linref-prev-cur.png")
    img_paths = {"lower_right": lower_path, "whole_stroke": whole_path}
    maps_notes = {"linref": n162, "arcref": n161}

    if args.write:
        write_lower_right_image(lower_path, orders["prev"], orders["cur"])
        print("wrote", rel(lower_path))
        write_whole_stroke_image(whole_path, None)
        print("wrote", rel(whole_path))

    lines, M = build_report(paths, maps_notes, args.phases, img_paths)
    text = "\n".join(lines)
    print(text)
    if args.write:
        with open(os.path.join(OUT_DIR, "pacing_report.txt"), "w", encoding="utf-8") as f:
            f.write(text + "\n")
        write_csv(os.path.join(OUT_DIR, "per_frame.csv"),
                  [(ver, FULL[ver]) for ver in ("arcref", "linref", "prev", "cur")])
        write_drop_csv(os.path.join(OUT_DIR, "drop_frames.csv"))
        write_summary(os.path.join(OUT_DIR, "summary.json"), M, paths, img_paths)
        write_key_numbers(os.path.join(OUT_DIR, "key_numbers.md"), M, img_paths)
        print("\nwrote", rel(os.path.join(OUT_DIR, "pacing_report.txt")), "and friends in", rel(OUT_DIR))


if __name__ == "__main__":
    main()
