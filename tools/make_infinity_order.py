#!/usr/bin/env python3
"""构建一笔画成无穷符号动画的显露顺序图。

开屏从不重绘或描出新的曲线：每个可见像素都是网站原始无穷符号美术图（``splash_infinity.png``）中的像素。一支圆形画笔写出整个标记。随包发布的笔画（``--start ne``）落在 NE 臂上、距交叉点 ``NE_START_OFFSET`` = 28 px 处（起点约为 (277.2, 167.6)），然后沿闭合的 8 字形前进：NE 臂 -> 右环 -> SE 臂 -> 交叉点 -> NW 臂 -> 左环 -> SW 臂 -> 交叉点 -> 沿 NE 臂回到起点并在此闭合。起笔圆帽从 NE 臂径向绽放。交叉点本身不会被预先画出：起点只铺下圆帽能触及的 NE 臂短段（交叉点圆盘中约 904 alpha 加权像素里的约 99 个），交叉点 X 则是在笔回程到达时连续写出。收笔段覆盖在 NE 短段上，其中大部分已被起笔圆帽覆盖，因此几乎不增加墨迹；圆帽未覆盖的少数短段像素（约 6 alpha 加权像素）就是最末尾的“晚出”缺口。

为什么不在交叉点起笔：从交叉点起笔的顺序图会在进度 0 时预先画出整个交叉点 X，导致回程经过交叉点时不再新增任何墨迹。在面积均匀的时钟下，可见前沿会瞬移穿过交叉点：60 fps 的一帧中出现两个不连通的新墨迹团块，质心步长约 25-28 px，而正常应为 12-18 px。将起点移到 NE 臂 28 px 处，把唯一的预画交叉点墨迹移入圆帽的 NE 短段，让回程像其他弧线一样写出 X。

脚本从美术图测量笔的中心线，一路将其贴合到墨迹中央，根据测得的臂中心线重建交叉点（两条臂在 X 中央的单一交点相交，而不是旧的手工拟合 Bezier 接合处），并为每个像素计算局部半宽的圆形画笔首次覆盖它时的原始到达值：

    raw(pixel) = min_s [ s - sqrt(r(s)^2 - |pixel - P(s)|^2) ]

``P(s)`` 是中心线，``r(s)`` 是测得的墨迹半宽，``s`` 是弧长（因此画笔两端为圆帽，前沿是圆弧而不是矩形擦除）。``raw`` 保持不截断：负值是起笔圆帽已在 ``s = 0`` 之后覆盖到的像素（圆帽从起点向后延伸），表现为从交叉点径向绽放，而不是瞬间弹出。对路径的所有采样取最小值让交叉点保持干净：每一遍真正到达时才覆盖自己的墨迹，先到的一遍取得共享墨迹，无需分支分配，因此不会出现预映射的块状区域或对角接缝。

顺序图按墨迹面积排序，而不是按弧长。沿弧线移动的笔揭示墨迹的面积速率并不均匀：起笔圆帽在笔移动前就覆盖了一大片区域，而环的较细部分每像素覆盖的面积很小。相反，每个像素的顺序是它原始到达时的 alpha 加权累计墨迹面积：

    order(pixel) = ( sum_{raw(q) < raw(pixel)} alpha(q) + alpha(pixel) / 2 )
                   / sum_q alpha(q)

其中 alpha 在 0..1 之间。墨迹周围 4 px 的顺序边距 alpha = 0；这些像素也参与排序，因此双线性过滤采样时图中不会在墨迹旁出现顺序为 0 的孤岛。将像素自身 alpha 的一半放在其前、一半放在其后，使每个等宽顺序区间都揭示相等的墨迹质量。于是起笔圆帽在顺序的前约 4.5% 内从 NE 臂起点径向绽放，交叉点 X 分散在回程中写出，每个进度区间都会新增墨迹，而不会在起点、交叉点或结尾停滞。该图只依赖几何，与回放所用的缓动和柔边无关。

只使用原始美术图中的像素；末帧就是原始位图。

顺序图格式（与 SplashView 的资源契约）
-------------------------------------------
``splash_infinity_order.png`` 是与美术图同一画板上的 512x512 不透明 PNG。它用两个通道保存 16 位显露顺序：

    R = 高字节，G = 低字节，B = 0，A = 255（不透明）
    order = (R + G / 256) / 255          范围 [0, 1]
    alpha = clamp((progress - (1 - feather) * order) / feather, 0, 1)

``order`` 是累计墨迹面积比例，而不是弧长比例；16 位编码保持不变。顺序覆盖完整的 0..1 范围，渲染器将柔和前沿偏移 ``1 - feather``：最后一条柔边带恰好在进度 1 时完成，因此进度 1 时遮罩完全变为不透明，与 progress >= 1 时直接绘制原始位图的分支一致；末帧就是未经处理的原始美术图，不需要任何帧追赶。若使用普通的 ``progress - order`` 前沿，最后一条柔边带在进度 1 时仍在淡入，完成帧会跳变剩余部分；tools/verify_infinity_order.py 会报告这两种映射。

当前时间轴：INFINITY 从 190 ms 开始并持续 600 ms（790 ms 结束）。无穷符号进度使用温和混合 ``p(u) = 0.6*u + 0.4*smoothstep(u)``（两端为 0.6x，中段为 1.2x；其他图层保持线性），INFINITY_REVEAL_FEATHER 为 0.050。顺序图本身不依赖缓动：verify_infinity_order.py 使用随包发布的混合窗口以 60 和 120 fps 回放它。回放数值（60 fps，alpha 加权墨迹质量）：开头几帧 27.9/191.2/415.2/571.8/610.6/646.6，在 500 ms 处有一个平滑峰值 870.0（可见均值 670.2），尾部 639.6/603.1/557.6/366.4/152.4/12.1 位于 716.7..800 ms；120 fps 峰值为 491.7 ms 处的 435.0。最快速处柔边持续 25 ms（F*D/v_peak = 0.050*600/1.2），即 60 fps 下 1.5 帧 / 120 fps 下 3.0 帧，因此前沿永远不会跑过自己的柔边。交叉点圆盘由回程在三个 60 fps 帧内连续写出（500-533 ms：133.5/489.4/182.1），逐帧新墨迹始终只有一个团块，且各区域峰值彼此相差在 4% 以内（右环底部 849.6，SE 臂 835.9，橙色圆圈 865.2，左环顶部 852.8）。旧的 smoothstep 1.5x 时间轴无法通过当前检查（峰值/均值 1.52）；旧的交叉点起笔顺序图仍会复现多团块帧和质心尖峰。

仅看 R 通道仍可作为 8 位图使用（order ~= R/255，会提前显露 <= 1/255），但在随包的 feather 0.050 下，8 位顺序在柔边前沿上仅跨约 10 个 alpha 阶，前沿会出现可见的阶梯；G 通道中的低字节消除了这种条带。如果所有位置 G == R，渲染器可以将其视为仅 R 通道图。
预览和 SplashView 都使用 ``1 - feather`` 的前沿映射，INFINITY_REVEAL_FEATHER = 0.050、INFINITY_DURATION = 600 ms 以及混合无穷符号进度（verify_infinity_order.py 的默认值）；当前时间轴为 30+280 / 190+600 / 700+850 / 1430+310 / INTRO 1750。
这两个字节能经受 aapt2 资源压缩：R == G == B 的图会被压缩成 8 位灰度，R != G 的图保持 24 位 RGB 且保留 R 与 G。

在项目根目录运行：
    python3 tools/make_infinity_order.py
    python3 tools/verify_infinity_order.py
    # 在随包顺序图上回放旧的 smoothstep 1.5x 时间轴（必须失败：峰值/均值热点）
    python3 tools/verify_infinity_order.py --duration-ms 1080 --feather 0.040 --ease smoothstep
    # 旧的交叉点起笔顺序图（必须失败：预画 X、多团块、质心尖峰）
    python3 tools/verify_infinity_order.py --start crossing \
        --order scratch/round2/order_crossing.png

``--start ne``（默认）是随包发布的 NE 臂起笔。``--start crossing`` 复现旧的交叉点起笔顺序图（笔从交叉点起笔；X 被预先画出，回程不增加交叉点墨迹）；``--start top`` 从右环顶部起笔（旧的右环顶部接缝）。这两个选项仅用于 A/B 对比，不会随包发布。
"""
import argparse
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "res", "drawable-nodpi", "splash_infinity.png")
OUT = os.path.join(ROOT, "res", "drawable-nodpi", "splash_infinity_order.png")

# 回放契约（仅作说明：顺序图只依赖笔画几何，
# 从不依赖缓动、柔边或时间轴）。这些常量与
# SplashView.java / render_preview.py / verify_infinity_order.py 保持一致，
# 并由 verify_infinity_order.py 的默认值打印出来。
REPLAY_INTRO_MS = 1750.0
REPLAY_DOODLE = (30.0, 280.0)
REPLAY_INFINITY = (190.0, 600.0)
REPLAY_WORD = (700.0, 850.0)
REPLAY_SWASH = (1430.0, 310.0)
REPLAY_FEATHER = 0.050
REPLAY_EASE = "blend"  # p(t) = 0.6t + 0.4(3t^2 - 2t^3)：两端 0.6x，中段 1.2x

# 随包发布的起笔位置：从交叉点沿 NE 臂量起的弧长
# （下面的基础路径从交叉点出发并沿 NE 臂离开）。
# 28 px 让起笔圆帽大部分落在 NE 臂上：它只预画交叉点圆盘的
# NE 短段（约 904 alpha 加权像素中的约 99 个），使回程能连续
# 写出交叉点 X，而不是让它提前存在。测试过 22-38 的偏移量；
# 28 能把 NE 晚出缺口保持在约 6 px。
NE_START_OFFSET = 28.0

# 从美术图测得的基础中心线。基础路径从交叉点出发：
# NE 臂 -> 右环 -> SE 臂 -> 交叉点 -> NW 臂 -> 左环
# -> SW 臂 -> 回到交叉点。随包发布的 ``ne`` 起点把这条基础路径
# 向前滚动 NE_START_OFFSET；``crossing`` 直接使用原路径，
# ``top`` 滚动到旧的右环顶部接缝。每个元组是一条三次
# Bezier 曲线 (p0, p1, p2, p3)。种子只是起点：下方的墨迹会
# 重新测量臂中心线与交叉点。
SEED_CURVES = [
    ((253.81, 189.74), (283.41, 158.15), (321.65, 132.47), (350.63, 125.37)),  # 交叉点 -> 右环顶部
    ((350.73, 125.34), (382.92, 114.57), (409.75, 135.08), (410.42, 166.03)),  # 右环顶部
    ((410.43, 166.12), (413.05, 193.75), (405.48, 229.57), (367.48, 243.10)),  # 右环侧边
    ((367.36, 243.14), (327.00, 261.00), (288.73, 219.64), (254.79, 191.24)),  # 右环底部 -> 交叉点
    ((254.68, 191.14), (230.44, 160.49), (204.45, 125.26), (163.25, 132.78)),  # 交叉点 -> 左环顶部
    ((163.14, 132.80), (138.96, 138.10), (120.72, 142.15), (110.58, 186.81)),  # 左环顶部
    ((110.57, 186.94), (102.78, 226.72), (135.91, 272.55), (172.45, 245.30)),  # 左环侧边
    ((172.55, 245.24), (201.30, 224.96), (225.25, 212.92), (253.72, 189.83)),  # 左环底部 -> 交叉点
]

SAMPLES_PER_CURVE = 900
# 法线射线若长达此值，说明它在交叉点撞入了另一条臂；
# 这些半宽不是局部测量值，改由邻近样本插值填充。
MAX_VALID_HALF_WIDTH = 20.5
# 不要相信距交叉点经过位置这一弧长距离以内的垂直测量
# （另一条臂的墨迹会挡路）。
CROSSING_CLEARANCE = 30.0
# 重建交叉区域使用的半宽，以及回到测得中心线时的混合长度。
CROSSING_ZONE = 30.0
CROSSING_BLEND = 10.0
# 顺序采样的间距为 0.25 px；笔路径最终也采用相同间距。
PATH_STEP = 0.25
# 画笔比测得的半宽略胖一点，以覆盖抗锯齿边缘像素（下方有检查）。
# 1.2px 的余量覆盖所有 alpha >= 128 的像素；画笔唯一到达不了的墨迹
# 是内侧凹口尖端处几个近乎透明的边缘像素，它们回退到
# 最近中心线的到达值（亚像素级，不可见）。
BRUSH_MARGIN = 1.2
# 在计算顺序前先膨胀墨迹，避免图中墨迹边缘的双线性过滤
# 把顺序与 0 混合。
ORDER_MARGIN = 4


def cubic_points(curve, samples):
    p0, p1, p2, p3 = [np.array(p, dtype=np.float64) for p in curve]
    ts = np.linspace(0.0, 1.0, samples)
    mt = 1.0 - ts
    return (mt ** 3)[:, None] * p0 + 3.0 * (mt * mt * ts)[:, None] * p1 \
        + 3.0 * (mt * ts * ts)[:, None] * p2 + (ts ** 3)[:, None] * p3


def arc_length(points):
    steps = np.linalg.norm(np.diff(points, axis=0), axis=1)
    return np.concatenate([[0.0], np.cumsum(steps)])


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def smooth_periodic(values, sigma_px, spacing):
    """对闭合序列进行高斯平滑；sigma 单位为像素。"""
    sigma = max(sigma_px / max(spacing, 1e-9), 1e-6)
    radius = int(sigma * 4.0) + 1
    kernel = np.exp(-0.5 * (np.arange(-radius, radius + 1) / sigma) ** 2)
    kernel /= kernel.sum()
    padded = np.concatenate([values[-radius:], values, values[:radius]])
    return np.convolve(padded, kernel, mode="valid")


def morph_periodic(points, sigma_px, spacing):
    out = np.empty_like(points)
    for axis in range(2):
        out[:, axis] = smooth_periodic(points[:, axis], sigma_px, spacing)
    return out


def tangents_normals(points):
    """闭合折线的平滑切向量与左法向量。"""
    tangent = np.roll(points, -3, axis=0) - np.roll(points, 3, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    normal = np.stack([-tangent[:, 1], tangent[:, 0]], axis=1)
    return tangent, normal


def crossing_distance(cum, total, positions):
    """到最近一次经过交叉点的位置的弧长距离。"""
    positions = np.atleast_1d(np.asarray(positions, dtype=np.float64))
    distance = np.full(cum.shape, np.inf)
    for position in positions:
        gap = np.abs(cum - position)
        distance = np.minimum(distance, np.minimum(gap, total - gap))
    return distance


def raycast(points, normal, sign, ink, limit=45.0, step=0.2):
    """沿 +-法线从各点到墨迹边缘（alpha > 0）的距离。"""
    height, width = ink.shape
    out = np.empty(len(points), dtype=np.float64)
    for i in range(len(points)):
        nx, ny = normal[i] * sign
        x, y = points[i]
        distance = 0.0
        while distance < limit:
            px = int(np.floor(x + nx * distance))
            py = int(np.floor(y + ny * distance))
            if px < 0 or py < 0 or px >= width or py >= height or not ink[py, px]:
                break
            distance += step
        out[i] = distance
    return out


def interpolate_missing(values, valid):
    """用闭合路径上最近的合法采样填充非法采样。"""
    count = len(values)
    indexes = np.arange(count)
    known = np.where(valid)[0]
    filled = np.interp(indexes, np.concatenate([known - count, known, known + count]),
                       np.concatenate([values[known], values[known], values[known]]))
    return np.where(valid, values, filled)


def fit_arm(points, cum, total, s_cross, selector, near=24.0, far=110.0, degree=3):
    """拟合交叉点附近一条近似直线臂的 x(tau)、y(tau)。

    tau 是相对交叉点的带符号弧长位置；重建区域内的采样
    （|tau| < near）会被排除，避免拟合被旧的
    手工拟合几何污染。
    """
    cd = crossing_distance(cum, total, [0.0, s_cross])
    mask = selector & (cd > near) & (cd < far)
    s = cum[mask]
    tau = np.where(np.abs(s - s_cross) < np.minimum(s, total - s), s - s_cross,
                   np.where(s < total / 2.0, s, s - total))
    basis = np.stack([tau ** k for k in range(degree + 1)], axis=1)
    fit_x = np.linalg.lstsq(basis, points[mask, 0], rcond=None)[0]
    fit_y = np.linalg.lstsq(basis, points[mask, 1], rcond=None)[0]
    residual = np.stack([basis @ fit_x - points[mask, 0],
                         basis @ fit_y - points[mask, 1]], axis=1)
    rms = float(np.sqrt((residual ** 2).sum(axis=1).mean()))
    return (fit_x, fit_y), rms


def eval_fit(fit, tau):
    tau = np.asarray(tau, dtype=np.float64)
    out = np.zeros(tau.shape + (2,))
    for axis, coeffs in enumerate(fit):
        value = np.zeros(tau.shape)
        for k in range(len(coeffs) - 1, -1, -1):
            value = value * tau + coeffs[k]
        out[..., axis] = value
    return out


def deriv_fit(fit, tau):
    out = np.zeros(np.asarray(tau).shape + (2,))
    for axis, coeffs in enumerate(fit):
        value = np.zeros(np.asarray(tau).shape)
        for k in range(len(coeffs) - 1, 0, -1):
            value = value * tau + k * coeffs[k]
        out[..., axis] = value
    return out


def solve_crossing(fit_a, fit_b):
    """两条臂中心线的交点，以及该点在各自臂上的 tau。"""
    tau_a = tau_b = 0.0
    for _ in range(60):
        pa = eval_fit(fit_a, tau_a)
        pb = eval_fit(fit_b, tau_b)
        ja = deriv_fit(fit_a, tau_a)
        jb = deriv_fit(fit_b, tau_b)
        jac = np.stack([ja, -jb], axis=1)
        delta = np.linalg.solve(jac.T @ jac + 1e-9 * np.eye(2), -jac.T @ (pa - pb))
        tau_a += delta[0]
        tau_b += delta[1]
        if np.linalg.norm(delta) < 1e-12:
            break
    cross = 0.5 * (eval_fit(fit_a, tau_a) + eval_fit(fit_b, tau_b))
    return cross, float(tau_a), float(tau_b)


def shift_fit(fit, tau, target):
    """平移一条拟合曲线，使其在 tau 处恰好经过 target。"""
    offset = target - eval_fit(fit, tau)
    x, y = fit[0].copy(), fit[1].copy()
    x[0] += offset[0]
    y[0] += offset[1]
    return (x, y)


def resample_arc(points, cum, s0, s1, step):
    s = np.arange(s0, s1, step)
    x = np.interp(s, cum, points[:, 0])
    y = np.interp(s, cum, points[:, 1])
    return np.stack([x, y], axis=1)


def rebuild_path(seed_points, seed_cum, s_cross_seed, fit_slash, fit_back,
                 tau_slash, tau_back):
    """新的闭合中心线：交叉点 -> 右环 -> 交叉点 -> 左环。

    交叉区域是两条拟合臂中心线在 `cross` 处相交的部分；环使用
    重新居中的种子路径；两者在 10 px 内混合。
    """
    total = seed_cum[-1]
    # 种子曲线按旋转后的顺序连接。A = 斜臂（右下 -> 交叉点 -> 左上），
    # B = 回臂（左下 -> 交叉点 -> 右上）。
    # 采样索引：c7 [0,S), c0 [S,2S), c1 [2S,3S), c2 [3S,4S),
    #                 c3 [4S,5S), c4 [5S,6S), c5 [6S,7S), c6 [7S,8S)
    boundaries = [k * SAMPLES_PER_CURVE for k in range(9)]
    boundaries[-1] = len(seed_points) - 1
    s_join = seed_cum[boundaries[1]]                       # c7 -> c0
    s_c1_end = seed_cum[boundaries[3]]                     # c1 -> c2
    s_c3_end = seed_cum[boundaries[5]]                     # c3 -> c4
    s_c5_end = seed_cum[boundaries[7]]                     # c5 -> c6
    zone = CROSSING_ZONE
    blend = CROSSING_BLEND

    def actual_back(tau):
        """回臂上带符号 tau 处的种子路径（正为 c7，负为 c6）。"""
        s = np.where(tau >= 0.0, tau, total + tau)
        s = np.mod(s, total)
        return np.stack([np.interp(s, seed_cum, seed_points[:, 0]),
                         np.interp(s, seed_cum, seed_points[:, 1])], axis=1)

    def actual_slash(tau):
        """斜臂上带符号 tau 处的种子路径（正为 c3，负为 c2）。"""
        s = np.mod(s_cross_seed + tau, total)
        return np.stack([np.interp(s, seed_cum, seed_points[:, 0]),
                         np.interp(s, seed_cum, seed_points[:, 1])], axis=1)

    def blend_fit(fit, actual, tau0, tau1, fit_first):
        tau = np.arange(tau0, tau1, PATH_STEP)
        weight = smoothstep((tau - tau0) / (tau1 - tau0))
        if not fit_first:
            weight = 1.0 - weight
        return weight[:, None] * eval_fit(fit, tau) + (1.0 - weight)[:, None] * actual(tau)

    parts = []
    # 1. 从交叉点开始，沿回臂（NE）离开直到重建区域，
    #    平滑过渡到测得的右环，绕过整个环后沿斜臂（SE）
    #    回到重建区域。
    parts.append(eval_fit(fit_back, np.arange(tau_back, zone, PATH_STEP)))
    parts.append(blend_fit(fit_back, actual_back, zone, zone + blend, True))
    parts.append(resample_arc(seed_points, seed_cum, zone + blend, s_join, PATH_STEP))
    parts.append(resample_arc(seed_points, seed_cum, s_join, s_c1_end, PATH_STEP))
    parts.append(resample_arc(seed_points, seed_cum, s_c1_end,
                              s_cross_seed - zone - blend, PATH_STEP))
    parts.append(blend_fit(fit_slash, actual_slash, -zone - blend, -zone, False))
    parts.append(eval_fit(fit_slash, np.arange(-zone, tau_slash, PATH_STEP)))
    # 2. 穿过交叉点，沿斜臂（NW）离开，平滑过渡到
    #    测得的左环，绕过左环后沿回臂（SW）返回。
    parts.append(eval_fit(fit_slash, np.arange(tau_slash, zone, PATH_STEP)))
    parts.append(blend_fit(fit_slash, actual_slash, zone, zone + blend, True))
    parts.append(resample_arc(seed_points, seed_cum, s_cross_seed + zone + blend,
                              s_c3_end, PATH_STEP))
    parts.append(resample_arc(seed_points, seed_cum, s_c3_end, s_c5_end, PATH_STEP))
    parts.append(resample_arc(seed_points, seed_cum, s_c5_end,
                              total - zone - blend, PATH_STEP))
    parts.append(blend_fit(fit_back, actual_back, -zone - blend, -zone, False))
    parts.append(eval_fit(fit_back, np.arange(-zone, tau_back, PATH_STEP)))
    path = np.concatenate(parts, axis=0)
    # 去掉接缝处的重复采样。
    keep = np.concatenate([[True], np.linalg.norm(np.diff(path, axis=0), axis=1) > 1e-7])
    return path[keep]


def recentre(points, ink, iterations, sigma_px, taper_lo, taper_hi,
             s_cross_index=None, crossing_clearance=CROSSING_CLEARANCE):
    """把闭合中心线贴合到墨迹中央，然后平滑。"""
    for _ in range(iterations):
        cum = arc_length(points)
        total = cum[-1]
        count = len(points)
        if s_cross_index is not None:
            s_cross = cum[s_cross_index]
        normal = tangents_normals(points)[1]
        left = raycast(points, normal, 1.0, ink)
        right = raycast(points, normal, -1.0, ink)
        cd = crossing_distance(cum, total, [0.0, s_cross])
        valid = (left <= MAX_VALID_HALF_WIDTH) & (right <= MAX_VALID_HALF_WIDTH) \
            & (cd > crossing_clearance)
        offset = interpolate_missing((left - right) / 2.0, valid)
        trial = smoothstep((cd - taper_lo) / (taper_hi - taper_lo))
        points = points + normal * (offset * trial)[:, None]
        points = morph_periodic(points, sigma_px, total / count)
    return points


def build_path(ink):
    """从美术图测量中心线；返回 path、arc、crossing。"""
    seed = np.concatenate([cubic_points(c, SAMPLES_PER_CURVE) for c in SEED_CURVES], axis=0)
    cross_index = 4 * SAMPLES_PER_CURVE  # c2/c3 接合处 = 旧的交叉点
    seed = recentre(seed, ink, 5, 4.0, 18.0, 30.0, s_cross_index=cross_index)
    seed_cum = arc_length(seed)
    total = seed_cum[-1]
    s_cross_seed = seed_cum[cross_index]
    indexes = np.arange(len(seed))
    slash = (indexes >= 3 * SAMPLES_PER_CURVE) & (indexes < 5 * SAMPLES_PER_CURVE)
    back = (indexes >= 7 * SAMPLES_PER_CURVE) | (indexes < SAMPLES_PER_CURVE)
    fit_slash, rms_slash = fit_arm(seed, seed_cum, total, s_cross_seed, slash)
    fit_back, rms_back = fit_arm(seed, seed_cum, total, s_cross_seed, back)
    cross, tau_slash, tau_back = solve_crossing(fit_slash, fit_back)
    fit_slash = shift_fit(fit_slash, tau_slash, cross)
    fit_back = shift_fit(fit_back, tau_back, cross)
    path = rebuild_path(seed, seed_cum, s_cross_seed, fit_slash, fit_back,
                        tau_slash, tau_back)
    # 重建路径的第二个交叉点是最接近 `cross` 的采样，
    # 忽略首尾环绕。
    d2 = ((path - cross) ** 2).sum(axis=1)
    quarter = len(path) // 4
    d2[:quarter] = np.inf
    d2[-quarter:] = np.inf
    cross_index = int(np.argmin(d2))
    path = recentre(path, ink, 4, 2.0, 30.0, 44.0, s_cross_index=cross_index)
    cum = arc_length(path)
    d2 = ((path - cross) ** 2).sum(axis=1)
    d2[:len(path) // 4] = np.inf
    d2[-len(path) // 4:] = np.inf
    cross_index = int(np.argmin(d2))
    return path, cum, cross, cross_index, (tau_slash, tau_back, rms_slash, rms_back)


def measure_radius(path, cum, ink, cross_positions):
    """圆形画笔半径 r(s)：局部半宽，在交叉点处插值。"""
    total = cum[-1]
    normal = tangents_normals(path)[1]
    left = raycast(path, normal, 1.0, ink)
    right = raycast(path, normal, -1.0, ink)
    cd = crossing_distance(cum, total, cross_positions)
    valid = (left <= MAX_VALID_HALF_WIDTH) & (right <= MAX_VALID_HALF_WIDTH) \
        & (cd > CROSSING_CLEARANCE)
    radius = interpolate_missing(np.maximum(left, right), valid)
    radius = smooth_periodic(radius, 1.5, total / len(path))
    return radius, left, right, valid


def compute_arrivals(path, cum, radius, ink):
    """每个墨迹像素及 4px 边距的原始首次接触弧长位置。

    到达值为 ``s - sqrt(r(s)^2 - d^2)``：圆形画笔首次覆盖该像素时的
    弧长位置。它在起笔圆帽下方（s = 0 之后）为负数，并且这里故意不截断；
    调用方会把原始到达值转换为墨迹面积顺序。画笔永远到达不了的两个
    近乎透明的边缘像素，回退到最近中心线的到达值。
    """
    dilated = Image.fromarray(ink.astype(np.uint8) * 255, "L").filter(
        ImageFilter.MaxFilter(ORDER_MARGIN * 2 + 1))
    region = np.array(dilated) > 0
    ys, xs = np.where(region)
    pixels = np.stack([xs, ys], axis=1).astype(np.float64)
    reach_radius = radius + BRUSH_MARGIN
    best = np.full(len(pixels), np.inf)
    nearest_centre = np.full(len(pixels), np.inf)
    r2 = reach_radius ** 2
    for start in range(0, len(pixels), 1024):
        chunk = pixels[start:start + 1024]
        dx = chunk[:, None, 0] - path[None, :, 0]
        dy = chunk[:, None, 1] - path[None, :, 1]
        d2 = dx * dx + dy * dy
        inside = d2 <= r2[None, :]
        arrival = np.where(inside, cum[None, :] - np.sqrt(np.maximum(r2[None, :] - d2, 0.0)),
                           np.inf)
        best[start:start + 1024] = arrival.min(axis=1)
        nearest_centre[start:start + 1024] = cum[d2.argmin(axis=1)]
    covered = np.isfinite(best)
    raw = np.where(covered, best, nearest_centre)
    return xs, ys, raw, covered


def area_orders(raw, weight):
    """原始到达值的 alpha 加权墨迹面积 CDF，范围为 (0, 1)。

    按原始到达值对区域中的每个像素排序，并将其顺序放在它之前的墨迹质量与
    它自身贡献质量的中点。零权重边距像素沿用其前方墨迹的顺序，因此图中
    墨迹旁不会出现顺序为 0 的孤岛。结果相对原始到达值单调，且相等的
    顺序区间揭示相等的墨迹质量。
    """
    index = np.argsort(raw, kind="stable")
    sorted_weight = weight[index]
    cumulative = np.cumsum(sorted_weight)
    total = cumulative[-1]
    if total <= 0.0:
        raise ValueError("the artwork has no ink")
    midpoint = cumulative - 0.5 * sorted_weight
    order = np.empty(len(raw), dtype=np.float64)
    order[index] = midpoint / total
    return order


def encode(order):
    """16 位顺序 -> R 高字节、G 低字节、B = 0、不透明。"""
    q = order * 255.0
    high = np.floor(q + 1e-9)
    low = np.rint((q - high) * 256.0)
    carry = low >= 256.0
    high = high + carry
    low = np.where(carry, 0.0, low)
    high = np.clip(high, 0.0, 255.0).astype(np.uint8)
    low = np.clip(low, 0.0, 255.0).astype(np.uint8)
    return high, low


def roll_to_offset(path, cum, offset):
    """滚动闭合路径，使笔在沿弧长 ``offset`` px 处开始。

    闭合的 8 字形保持不变；只是移动 s = 0。随包发布的 NE 臂
    起点就是这样从交叉点起笔的基础路径构造出来的。
    """
    total = cum[-1]
    start = int(np.searchsorted(cum, offset))
    rolled = np.concatenate([path[start:], path[:start]], axis=0)
    rolled_cum = np.concatenate([cum[start:] - cum[start],
                                 total - cum[start] + cum[:start]])
    return rolled, rolled_cum


def roll_to_top(path, cum, cross_index):
    """重新参数化闭合路径，使其从右环顶部开始。

    保持同一个测得的 8 字形，但从旧设计的起点（右环平坦的顶部）
    起笔，因此闭合接缝在那里而不是在交叉点。仅用于
    A/B 起点对比。
    """
    top = np.array([350.73, 125.34])  # 种子中右环顶部的接合点
    d2 = ((path - top) ** 2).sum(axis=1)
    start = int(np.argmin(d2))
    count = len(path)
    total = cum[-1]
    order = (np.arange(count) + start) % count
    rolled = path[order]
    rolled_cum = (cum[order] - cum[start]) % total
    rolled_cum[0] = 0.0
    rolled_cum = np.maximum.accumulate(rolled_cum)
    rolled_cross = (cross_index - start) % count
    return rolled, rolled_cum, rolled_cross, start


def prepare_stroke(ink, start="ne"):
    """测量中心线并把它滚动到选定的起笔位置。

    返回 ``(path, cum, cross, cross_index, cross_positions, start_point,
    fit_info)``。``start`` 为 ``"ne"``（随包发布：NE 臂上距交叉点
    NE_START_OFFSET px 处；起笔圆帽只预画交叉点圆盘的 NE 短段）、
    ``"crossing"``（交叉点起点；整个交叉点由起笔圆帽预先画出，
    回程不增加交叉点墨迹）或 ``"top"``（旧的右环顶部 A/B 起点）。
    ``cross_positions`` 是滚动后的坐标系中两次经过交叉点的弧长位置；
    measure_radius 用它们跳过交叉点附近受到污染的垂直测量。
    """
    path, cum, cross, cross_index, fit_info = build_path(ink)
    total = cum[-1]
    if start == "ne":
        cross_s = cum[cross_index]
        path, cum = roll_to_offset(path, cum, NE_START_OFFSET)
        cross_positions = [total - NE_START_OFFSET, cross_s - NE_START_OFFSET]
    elif start == "top":
        path, cum, cross_index, rolled = roll_to_top(path, cum, cross_index)
        cross_positions = [cum[(-rolled) % len(path)], cum[cross_index]]
    else:
        cross_positions = [0.0, cum[cross_index]]
    return path, cum, cross, cross_index, cross_positions, path[0].copy(), fit_info


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--start", choices=("ne", "crossing", "top"), default="ne",
                        help="where the pen touches down and closes: the NE arm "
                             "NE_START_OFFSET px past the crossing (default; the "
                             "crossing is then written on the return pass), the "
                             "crossing (A/B crossing start) or the top of the right loop "
                             "(old A/B)")
    parser.add_argument("--out", default=OUT,
                        help="output PNG (default: res/drawable-nodpi/splash_infinity_order.png)")
    args = parser.parse_args()

    source = np.array(Image.open(SRC).convert("RGBA"))
    alpha = source[:, :, 3]
    ink = alpha > 0
    height, width = ink.shape
    alpha_fraction = alpha.astype(np.float64) / 255.0

    path, cum, cross, cross_index, cross_positions, start_point, fit_info = \
        prepare_stroke(ink, args.start)
    total = cum[-1]
    radius, left, right, valid = measure_radius(path, cum, ink, cross_positions)

    # 半径合理性检查：射线合法的地方，中心线应位于正中。
    midpoint_error = np.abs((left - right) / 2.0)[valid]
    inside = ink[np.clip(np.floor(path[:, 1]).astype(int), 0, height - 1),
                 np.clip(np.floor(path[:, 0]).astype(int), 0, width - 1)]

    xs, ys, raw, covered = compute_arrivals(path, cum, radius, ink)
    weight = alpha_fraction[ys, xs]
    order = area_orders(raw, weight)
    high, low = encode(order)
    out = np.empty((height, width, 4), dtype=np.uint8)
    out[:, :, 0] = 0
    out[:, :, 1] = 0
    out[:, :, 2] = 0
    out[:, :, 3] = 255
    out[ys, xs, 0] = high
    out[ys, xs, 1] = low
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    Image.fromarray(out, "RGBA").save(args.out)

    # --- 验证 ---------------------------------------------------------------
    is_ink = ink[ys, xs]
    ink_total = int(is_ink.sum())
    ink_covered = int((covered & is_ink).sum())
    ink_core = is_ink & (alpha[ys, xs] >= 128)
    core_uncovered = int((~covered & ink_core).sum())
    decoded = (high.astype(np.float64) + low.astype(np.float64) / 256.0) / 255.0
    quant_error = float(np.abs(decoded - order).max())
    ink_order = order[is_ink]
    ink_weight = weight[is_ink]
    ink_mass = float(ink_weight.sum())
    # 每个 1% 顺序区间包含相等墨迹质量是这张图的要点。
    bin_index = np.minimum((decoded[is_ink] * 100.0).astype(int), 99)
    bin_mass = np.bincount(bin_index, weights=ink_weight, minlength=100)
    # 起笔圆帽的原始到达值 < 0，从交叉点向外绽放。
    cap_mass = float(weight[raw < 0.0].sum()) / float(weight.sum())
    sorted_index = np.argsort(raw, kind="stable")
    monotone = bool(np.all(np.diff(order[sorted_index]) >= -1e-12))
    # 远离交叉区域与起笔圆帽接缝处的空间平滑度。
    # 交叉点处两遍会合（起笔圆帽的 NE 短段、回程与收笔段），
    # 闭合时的晚出缺口位于圆帽边缘；这些跳变属于动画本身，
    # 而不是预映射块接缝。其他位置图中数值应平滑变化。
    grid = np.full((height, width), np.nan)
    grid[ys, xs] = order
    yy, xx = np.mgrid[0:height, 0:width]
    away = (np.hypot(xx - start_point[0], yy - start_point[1]) > 32.0) \
        & (np.hypot(xx - cross[0], yy - cross[1]) > 32.0)
    jumps = []
    for a, b, mask in ((grid[:, :-1], grid[:, 1:], ink[:, :-1] & ink[:, 1:] & away[:, :-1] & away[:, 1:]),
                       (grid[:-1, :], grid[1:, :], ink[:-1, :] & ink[1:, :] & away[:-1, :] & away[1:, :])):
        keep = mask & np.isfinite(a) & np.isfinite(b)
        jumps.append(np.abs(a[keep] - b[keep]))
    jump = np.concatenate(jumps)

    print("wrote", os.path.relpath(args.out, ROOT))
    print("stroke %.1f px, %d samples, start/end at %s (%.2f, %.2f)" %
          (total, len(path), args.start, start_point[0], start_point[1]))
    if args.start == "ne":
        print("start offset %.1f px along the NE arm from the crossing (%.2f, %.2f)" %
              (NE_START_OFFSET, cross[0], cross[1]))
    print("crossing measured at (%.2f, %.2f), tau slash %.2f px, tau back %.2f px "
          "(arm fit rms %.2f / %.2f px)" % (cross[0], cross[1], fit_info[0],
                                            fit_info[1], fit_info[2], fit_info[3]))
    print("centre line inside ink: %s; half-width %.1f..%.1f px; "
          "centre-line midpoint error mean %.2f px" %
          ("yes" if inside.all() else "NO", radius.min() - BRUSH_MARGIN,
           radius.max() - BRUSH_MARGIN, midpoint_error.mean()))
    fringe_uncovered = int((~covered & is_ink & ~ink_core).sum())
    print("ink pixels covered by the brush: %d / %d (%.2f%%); core (alpha>=128) "
          "uncovered: %d; fringe (alpha<128) uncovered: %d" %
          (ink_covered, ink_total, 100.0 * ink_covered / ink_total, core_uncovered,
           fringe_uncovered))
    print("raw arrival %.2f..%.2f px (unclipped); start cap (raw < 0) is %.2f%% "
          "of the ink mass" % (raw.min(), raw.max(), 100.0 * cap_mass))
    print("ink order range %.6f..%.6f; ink mass %.1f px; 16-bit encode error <= %.2e; "
          "order monotone in raw arrival: %s" %
          (ink_order.min(), ink_order.max(), ink_mass, quant_error,
           "yes" if monotone else "NO"))
    print("1%% order bins: ink mass %.1f..%.1f (mean %.1f, max/mean %.3f, empty %d); "
          "max neighbour jump away from start cap %.4f" %
          (bin_mass.min(), bin_mass.max(), bin_mass.mean(),
           bin_mass.max() / bin_mass.mean(), int((bin_mass == 0).sum()), jump.max()))
    if core_uncovered:
        raise SystemExit("some opaque ink is not reached by the brush")
    if not inside.all():
        raise SystemExit("centre line left the ink")
    if not monotone:
        raise SystemExit("order is not monotone in raw arrival")
    if (bin_mass == 0.0).any():
        raise SystemExit("empty 1% order bin; ink area is not spread over the map")
    if bin_mass.max() / bin_mass.mean() > 1.05:
        raise SystemExit("ink mass per 1% order bin is not uniform")
    if cap_mass <= 0.0:
        raise SystemExit("the opening round cap has no ink; the start bloom was clipped")


if __name__ == "__main__":
    main()
