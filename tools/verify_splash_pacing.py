#!/usr/bin/env python3
"""Limitless 开屏动画的独立节奏校验器。

本脚本有意不导入预览或顺序图生成器中的任何时间轴/节奏辅助函数。它直接从
``src/cn/net/limitless/SplashView.java``（读取工作区或 ``HEAD`` 等 git ref）
读取所需常量，自行解码 ``splash_infinity_order.png``，加载四张原始美术图层并
逐帧重放动画。只有在交叉校验预览渲染器是否与同一 Java 公式一致时，才会加载
该预览渲染器。

它回答两个问题：

1. 旧动画（HEAD）在哪里出现明显停顿 / 突现，特别是用户圈出的左环顶部？
2. 新动画是否真的在 60 fps 与 120 fps 下都逐帧均匀显现等量墨迹，且没有新的
   突现、停顿、光晕或生硬收尾？

用法
----
基线（修复前，从 git ``HEAD`` 读取）::

    python3 tools/verify_splash_pacing.py --ref HEAD --label old \
        --out-dir scratch/verify/old

当前工作区::

    python3 tools/verify_splash_pacing.py --label new \
        --out-dir scratch/verify/new

新旧视觉对比与报告::

    python3 tools/verify_splash_pacing.py --compare \
        scratch/verify/old scratch/verify/new

测量内容
--------
* 逐帧 ``new ink mass``（新墨迹质量）：对像素求和 ``layer_alpha * (mask(t) -
  mask(t-1))``，即 alpha 加权的本帧新可见 logo 像素（px*alpha）。
  四层均计入总量；无穷符号单独报告。各层墨迹互不相交（已检查），因此总量
  可相加。
* ``left-top`` / ``left-arc`` 区域：用户的橙圈为源图 x=117..316, y=107..207
  （包含交叉点）；``left-arc`` 为 x=117..225, y=107..200，排除交叉点，以便
  单独测量左环经过段。
* ``front advance``（前沿推进，px/帧）：前沿沿 order 场移动。对于单帧跨过的
  像素，顺序图的局部梯度给出 ``|grad order|``（每源像素的 order 单位），因此
  覆盖距离为 ``delta_progress / median(|grad order|)``。对弧长顺序图而言，
  这恰好等于 ``delta_arc``；对面积均匀顺序图而言，它表示显现相同墨迹质量所
  对应的距离。
* ``soft edge``（柔边）：空间宽度 = ``feather / median(|grad order|)``（px）。
  单像素的时间渐变 = 其 order 值与 ``order + feather`` 之间的时间；也就是
  前沿将一个像素淡入所需的时间（ms 及 60/120 fps 下的帧数）。
* ``order bins``（order 分箱）：每 1% order 区间的墨迹质量。面积均匀顺序图
  每个分箱的质量相等；弧长顺序图则不然。
* 停顿 / 凹陷 / 爆发：图层活跃窗口内的逐帧增量，与窗口均值及局部（±3 帧）
  中位数比较。
* 末帧：INTRO_MS 时所有图层遮罩必须完整，合成帧必须与四张源图层以及
  ``assets-src/icon-512.png`` 一致。
* 预览：在隔离的资源根目录中运行 tools/render_preview.py（图层 + 顺序图取自
  同一 ref），按相同采样时刻以 512x512 渲染，并与本独立渲染器比较；预览自身
  的常量与显现曲线也与 Java 版本比较。
* 顺序图契约：512x512 不透明，B=0，R 为高字节 / G 为低字节（16 位），
  检测规则与 SplashView 相同（G != R），order=0 的墨迹质量，progress=1 时其
  柔边会被截断的墨迹质量，以及紧邻墨迹却携带 order=0 的非墨迹像素（双线性
  滤波预回声 / 光晕）。

当前还包含串行页面加载 + 轻量加载态，并用同一独立模型检查：
`MainActivity.onCreate` 在 `loadInitialPage` 前等待
`SplashView.whenIntroComplete`，而 `loadInitialPage` 在 `webView.loadUrl`
前调用 `startLoading()`（静态源码与字节码检查）；加载态每帧只绘制一个
无穷符号位图，不使用 saveLayer/ColorMatrix，在 300 ms 内溶解手写词/下划线/
手记，同时无穷符号滑向视图中心（480 ms，缩放 0.92），绕素材的 alpha 加权
质心以每 1500 ms 一圈旋转；t=0 等于开屏末帧。加载时钟沿用同一个带掉帧上限
的播放头，从 INTRO_MS 之后继续推进到 PLAYHEAD_MAX_MS = INTRO_MS +
LOADING_MAX_MS，因此平滑 60/120 fps 网格跟随墙钟，掉帧时限制旋转步长，
暂停则冻结；旋转会持续整个 420 ms 淡出直到 `gone`。缺少串行交接或加载态的历史 `--ref`
基线会在这些检查中 FAIL（属预期）；其历史开屏检查仍可复现旧行为。

动画时钟本身（首个可见帧、暂停/恢复）由 JVM 代码验证；本脚本验证的是时间轴
公式的节奏。

输出（写入 --out-dir）：meta.json、frames_{fps}.npz、frames_{fps}.csv、
curves_{fps}.png、lefttop_60fps_{label}.png、leftarc_peak_{label}.png、
storyboard_{label}.png、final_{label}.png 以及 report_{label}.md。

本脚本对项目只读：仅在 --out-dir 内写入。
"""
import argparse
import csv
import hashlib
import inspect
import io
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FLOAT_RE = r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?"

BG = (0xEF, 0xEF, 0xEF)
ART = 512
LAYER_KEYS = ("doodle", "infinity", "word", "swash")
LAYER_FILES = {
    "doodle": "splash_doodle.png",
    "infinity": "splash_infinity.png",
    "word": "splash_word.png",
    "swash": "splash_swash.png",
}
# 用户截图中橙圈的位置，以源画板像素计。
LEFT_TOP_BOX = (117, 107, 316, 207)   # 包含交叉点
LEFT_ARC_BOX = (117, 107, 225, 200)   # 左环顶部，不含交叉点
CROP_BOX = (100, 95, 335, 222)        # 特写图的留白范围
# 右环下部 / 交叉点 ROI，来自用户第二次截图。
CROSS_BOX = (250, 150, 490, 330)
STORY_TIMES = [0, 25, 60, 150, 200, 250, 300, 350, 400, 433, 467, 500, 533,
               566, 600, 650, 700, 750, 790, 850, 1000, 1200, 1430, 1600,
               1730]
PREVIEW_SAMPLE_TIMES = [0, 25, 60, 150, 190, 200, 217, 250, 300, 350, 400,
                        450, 483, 500, 517, 533, 550, 600, 650, 700, 733, 750,
                        767, 790, 800, 850, 900, 1000, 1150, 1300, 1450, 1550,
                        1650, 1740, 1750]
# 连续性与交叉点常量。交叉点中心与 17 px
# 圆盘是衡量“交叉点 X 在回程写出”的度量；
# NE 臂框与 order>0.85 阈值来自顺序图任务。
CROSS_X, CROSS_Y, CROSS_R = 255.13, 184.97, 17.0
NE_GAP_BOX = (250, 150, 290, 210)      # x0, y0, x1, y1 含边界
NE_GAP_ORDER = 0.85
CROSS_PREDRAW_ORDER = 0.10             # 起笔 dab 簇；回程 >0.4
BLOB_DN_THR = 0.02                     # 团块判定的逐像素增量 alpha
BLOB_MIN_MASS = 20.0                   # 连通域计入所需的最小质量（与顺序图原型/AGENTS 定义一致；<20px 的微小碎片会在行中报告）
BLOB_FRAME_MIN_MASS = 25.0             # 检查“恰好一个团块”的帧
CROSS_FRAME_MIN_MASS = 3.0             # 每帧交叉点圆盘像素数 = 正在写出
ADV_STEADY_FRAC = (0.22, 0.82)         # 稳态质心推进窗口（按 D 计）
ADV_CROSS_FRAC = (0.342, 0.592)       # 交叉点邻域推进窗口
# 整段 ROI 峰值：右底 / SE 臂 / 用户橙圈 /
# 左环顶部（x0,y0,x1,y1 含边界）。任何 ROI 都不得成为热点。
NEW_ROIS = {
    "right_bottom": (330, 200, 440, 280),
    "se_arm": (270, 195, 350, 250),
    "orange_circle": (269, 165, 476, 312),
    "left_top": (117, 107, 250, 180),
}

THRESHOLDS = {
    # 顺序图：每 1% order 分箱的墨迹质量必须接近均匀
    "order_bin_cv": 0.05,
    "order_bin_low_frac": 0.40,
    "order_zero_mass_frac": 0.01,
    "order_tail_clip_mass_frac": 0.005,
    "tail_frame_max_over_mean": 0.35,
    # 温和缓动：端点斜率 0.6，峰值 1.2；曲线积分检查
    "peak_expected_tol": 0.03,
    "fade_frames_60_min": 1.45,
    "fade_frames_120_min": 2.90,
    "local_outlier_hi": 1.12,
    "local_outlier_lo": 0.90,
    "first_active_max_mass": 30.0,
    "last_active_max_mass": 15.0,
    "tail_gap_max_ms": 40.0,
    "advance_local_max": 1.35,
    "advance_max_over_median": 1.25,
    "advance_cross_max_over_min": 1.35,
    "advance_abs_max_60": 32.0,
    "advance_abs_max_120": 16.0,
    "cross_predraw_max": 110.0,
    "cross_pre_window_max": 115.0,
    "cross_run_start_60": (470.0, 510.0),
    "cross_run_end_60": (525.0, 545.0),
    "cross_run_start_120": (470.0, 505.0),
    "cross_run_end_120": (525.0, 545.0),
    "cross_run_min_frames_60": 3,
    "cross_run_min_frames_120": 6,
    "cross_run_peak_share_max_60": 0.65,
    "cross_run_peak_share_max_120": 0.35,
    "ne_gap_max": 10.0,
    # 整段热点上限（旧 smoothstep 基线：峰值 597.9，
    # ROI 582-597；峰值/均值 1.52）
    "inf_peak_max_60": 880.0,
    "inf_peak_max_120": 440.0,
    "inf_peak_over_mean_max": 1.30,
    "roi_over_peak_max": 1.07,
    "roi_over_mean_max": 1.30,
    "roi_spread_max": 1.05,
    "total_peak_max_60": 880.0,
    "total_peak_max_120": 440.0,
    # 整段开屏
    "gap_max_frames_60": 2,
    "head_dead_ms": 60.0,
    "tail_dead_ms": 40.0,
    "layer_overlap_ms": (40.0, 180.0),
    "wipe_below_inf_peak": 1.00,
    # 公式 / 渲染
    "preview_max_abs_diff": 3.0,
    "preview_mean_abs_diff": 0.30,
    "final_mean_abs_diff": 2.0,
    # 平滑播放头 / 步长上限
    "drop_mass_ratio_max": 1.35,
    "drop_adv_ratio_max": 1.30,
    "stall_mass_ratio_max": 1.35,
    "stall_adv_ratio_max": 1.30,
    # 加载态预览交叉校验：实测最大 2（
    # t=150 时的 alpha 取整），均值 0.0024
    "loading_preview_max_abs_diff": 4.0,
    "loading_preview_mean_abs_diff": 0.30,
    "loading_pivot_tol": 0.01,
}


# --------------------------------------------------------------------------
# 资源 / 解析
# --------------------------------------------------------------------------
def read_bytes(rel, ref=None):
    if ref:
        return subprocess.check_output(
            ["git", "-C", REPO, "show", "%s:%s" % (ref, rel)])
    with open(os.path.join(REPO, rel), "rb") as fh:
        return fh.read()


def read_text(rel, ref=None):
    return read_bytes(rel, ref).decode("utf-8")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def parse_floats(text):
    return [float(x) for x in re.findall(FLOAT_RE, text)]


def _java_number(text, name):
    m = re.search(r"\b%s\s*=\s*(%s)[fFdDlL]?\s*;" % (re.escape(name), FLOAT_RE),
                  text)
    if not m:
        raise SystemExit("SplashView.java: cannot find constant %s" % name)
    return float(m.group(1))


def _eval_java_expr(token, env, progress=None):
    """对 SplashView.java 中的一个 Java float 表达式求值。

    校验器不得硬编码 alpha 公式：它从源码中推导该公式。已知标识符
    会绑定到对应的 Java 值，float 后缀
    会被去掉，唯一的 Java 三目表达式会改写成 Python 形式。
    """
    expr = token.strip()
    expr = re.sub(r"(\d(?:\.\d*)?|\.\d+)[fFdD]\b", r"\1", expr)
    m = re.match(r"^(.+?)\s*\?\s*(.+?)\s*:\s*(.+)$", expr)
    if m:
        expr = "(%s if %s else %s)" % (m.group(2), m.group(1), m.group(3))
    bind = dict(env)
    if progress is not None:
        bind["progress"] = progress
        bind["p"] = progress
    return float(eval(expr, {"__builtins__": {}}, bind))


def _java_env(text, feather):
    """绑定源码中定义的 float 常量与局部 float 变量。

    这样可解析诸如 ``float inverseFeather = 1f / INFINITY_REVEAL_FEATHER;`` 与
    ``float endSafe = 1f - INFINITY_REVEAL_FEATHER;``，从而无需硬编码变量名
    即可求值 alpha 行。
    """
    env = {
        "inverseFeather": 1.0 / feather,
        "feather": feather,
        "INFINITY_REVEAL_FEATHER": feather,
        "F": feather,
        "oneMinusFeather": 1.0 - feather,
        "orderHighPrecision": True,
    }
    for _ in range(6):
        added = False
        for m in re.finditer(r"\bfloat\s+(\w+)\s*=\s*([^;]+);", text):
            name, expr = m.group(1), m.group(2)
            if name in env or name in ("progress", "p"):
                continue
            try:
                env[name] = _eval_java_expr(expr, env)
                added = True
            except Exception:
                continue
        if not added:
            break
    return env


def parse_color_matrix(text, feather):
    """从 SplashView 的 ColorMatrix alpha 行推导 alpha 遮罩。

    SplashView 以 0..255 为单位计算::

        A = cR * R + cG * G + bias(progress),   alpha = clamp(A / 255)

    而预览/校验器模型将 alpha 写为::

        alpha = clamp((progress - orderScale * order) / feather)

    其中 order = (R + G/256) / 255。旧顺序图取 orderScale = 1；对于末端
    安全约定 alpha = clamp((p - (1-F)*order)/F)，有 orderScale =
    1 - F。本函数以数值方式对源码表达式求值并返回推导出的 orderScale，
    因此两种约定均未被硬编码。
    """
    out = {"ok": False, "errors": [], "alpha_row": None}
    m = re.search(r"orderMatrix\.set\(\s*new float\[\]\s*\{(.*?)\}\s*\)\s*;",
                  text, re.S)
    if m:
        tokens = [t.strip() for t in m.group(1).split(",") if t.strip()]
        out["matrix_source"] = "orderMatrix.set(new float[]{...})"
    else:
        # 复用 float[20]：通过 orderMatrixValues[15..19] = ... 填充
        assigns = {}
        for am in re.finditer(r"orderMatrixValues\[(\d+)\]\s*=\s*([^;]+);",
                              text):
            assigns[int(am.group(1))] = am.group(2).strip()
        if not assigns:
            out["errors"].append("orderMatrix alpha row not found")
            return out
        tokens = ["0"] * 20
        for i, expr in assigns.items():
            if 0 <= i < 20:
                tokens[i] = expr
        out["matrix_source"] = "orderMatrixValues[15..19] assignments"
    if len(tokens) < 20:
        out["errors"].append("alpha row not found (tokens=%d)" % len(tokens))
        return out
    alpha = tokens[15:20]
    out["alpha_row"] = alpha
    env = _java_env(text, feather)
    out["java_env"] = {k: _round(float(v), 8) for k, v in env.items()
                       if isinstance(v, (int, float))}
    try:
        c_r = _eval_java_expr(alpha[0], env, 0.0)
        c_r_p1 = _eval_java_expr(alpha[0], env, 1.0)
        c_g = _eval_java_expr(alpha[1], env, 0.0)
        c_b = _eval_java_expr(alpha[2], env, 0.0)
        c_a = _eval_java_expr(alpha[3], env, 0.0)
        b0 = _eval_java_expr(alpha[4], env, 0.0)
        b1 = _eval_java_expr(alpha[4], env, 1.0)
    except Exception as exc:
        out["errors"].append("cannot evaluate alpha row: %r" % (exc,))
        return out
    order_scale = -c_r * feather
    out.update({
        "c_r": c_r, "c_g": c_g, "c_b": c_b, "c_a": c_a,
        "bias_p0": b0, "bias_p1": b1,
        "order_scale": order_scale,
    })
    checks = {
        "r coeff independent of progress": abs(c_r - c_r_p1) < 1e-9,
        "g coeff == r coeff / 256 (16-bit map)": abs(c_g - c_r / 256.0) < 1e-6,
        "b/a coeffs zero": abs(c_b) < 1e-9 and abs(c_a) < 1e-9,
        "bias at progress 0 is 0": abs(b0) < 1e-6,
        "bias slope == 255 / feather": abs((b1 - b0) - 255.0 / feather) < 1e-3,
        "order scale in (0, 1.05]": 0.0 < order_scale <= 1.05,
    }
    out["checks"] = checks
    out["errors"].extend([k for k, v in checks.items() if not v])
    out["ok"] = all(checks.values())
    return out


def _extract_method_body(text, name):
    """返回与花括号配平的 Java 方法体，若未找到则返回 None。"""
    m = re.search(r"\b%s\s*\([^)]*\)\s*\{" % re.escape(name), text)
    if not m:
        return None
    i = m.end() - 1
    depth = 0
    for j in range(i, len(text)):
        ch = text[j]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[i + 1:j]
    return None


def parse_java(text):
    """提取时间轴、遮罩、顺序图契约与逐层显现曲线。"""
    cfg = {}
    for name in ("INTRO_MS", "DOODLE_START", "DOODLE_DURATION",
                 "INFINITY_START", "INFINITY_DURATION", "WORD_START",
                 "WORD_DURATION", "SWASH_START", "SWASH_DURATION",
                 "INFINITY_REVEAL_FEATHER", "ARTBOARD_PX"):
        cfg[name] = _java_number(text, name)
    for name in ("DOODLE_BOX", "SWASH_BOX"):
        m = re.search(r"\b%s\s*=\s*\{([^}]*)\}" % name, text)
        if not m:
            raise SystemExit("SplashView.java: cannot find %s" % name)
        cfg[name] = parse_floats(m.group(1))[:4]
    m = re.search(r"\bWORD_PARTS\s*=\s*\{(.*?)\n\s*\};", text, re.S)
    if not m:
        raise SystemExit("SplashView.java: cannot find WORD_PARTS")
    parts = []
    for row in re.findall(r"\{([^{}]+)\}", m.group(1)):
        vals = parse_floats(row)
        if len(vals) >= 6:
            parts.append(vals[:6])
    if not parts:
        raise SystemExit("SplashView.java: WORD_PARTS is empty")
    cfg["WORD_PARTS"] = parts

    # 逐层显现曲线。reveal() 是共享的线性进度；
    # 缓动辅助函数（easeInOut）只在某个绘制方法用它包裹
    # reveal 时生效。当前 easeInOut = 0.6t + 0.4(3t^2-2t^3)（"balanced"），
    # 仅用于 drawInfinity；doodle/word/swash 保持线性。旧实现曾使用
    # smoothstep；线性模式下所有层均线性。解析器会检查
    # 各方法体并以数值方式识别系数。
    bodies = {}
    for name in ("reveal", "easeInOut", "drawDoodle", "drawInfinity",
                 "drawWord", "drawSwash"):
        body = _extract_method_body(text, name)
        if body is not None:
            bodies[name] = body
    cfg["method_bodies_found"] = sorted(bodies)
    helpers = {}
    ease_body = bodies.get("easeInOut", "")
    for name in ("reveal", "easeInOut"):
        body = bodies.get(name)
        if body is None:
            continue
        if name == "easeInOut" and re.search(r"\b0\.6f?\s*\*\s*t\b", body) \
                and re.search(r"\b0\.4f?\s*\*\s*smooth\b", body):
            helpers[name] = "balanced"
        elif re.search(r"3f?\s*-\s*2f?", body) and re.search(r"t\s*\*\s*t", body):
            helpers[name] = "smoothstep"
        elif re.search(r"return\s+t\s*;", body) and "3f" not in body:
            helpers[name] = "linear"
        else:
            helpers[name] = "unknown"
    base = helpers.get("reveal", "unknown")
    # 显式记录系数，使报告不必依赖注释。
    m_ez = re.search(r"\b0\.6f?\s*\*\s*t\b", ease_body)
    m_em = re.search(r"\b0\.4f?\s*\*\s*smooth\b", ease_body)
    cfg["ease_coefficients"] = {
        "linear_t": 0.6 if m_ez else None,
        "smoothstep": 0.4 if m_em else None,
        "body": " ".join(ease_body.split())[:260],
    }
    curves = {}
    for layer, method in (("doodle", "drawDoodle"), ("infinity", "drawInfinity"),
                          ("word", "drawWord"), ("swash", "drawSwash")):
        body = bodies.get(method, "")
        helper = None
        for h in ("easeInOut", "reveal"):
            if re.search(r"\b%s\s*\(" % re.escape(h), body):
                helper = h
                break
        if method == "drawWord" and helper is None:
            curves[layer] = "linear"
        elif helper:
            curves[layer] = helpers.get(helper, base)
        else:
            curves[layer] = base
    cfg["curves"] = curves
    cfg["curve"] = curves["infinity"]
    cfg["curve_detection"] = {"helpers": helpers, "methods": sorted(bodies),
                              "curves": curves,
                              "ease_coefficients": cfg["ease_coefficients"]}

    # 从 ColorMatrix 的 alpha 行推导 alpha 遮罩及其 order 缩放系数。
    matrix = parse_color_matrix(text, cfg["INFINITY_REVEAL_FEATHER"])
    cfg["matrix_check"] = matrix
    cfg["order_scale"] = float(matrix.get("order_scale", 1.0))
    cfg["has_full_branch"] = bool(re.search(
        r"progress\s*>=\s*1f\s*\|\|[^)]*infinityOrderBitmap\s*==\s*null", text))
    cfg["has_16bit_decode"] = bool(re.search(
        r"orderHighPrecision\s*\?\s*[^;\n]*256", text)
        or "orderHighPrecision" in text and "256" in text)
    cfg["has_high_precision_detect"] = bool(re.search(r"g\s*!=\s*r", text))
    cfg["matrix_reuse"] = bool(
        re.search(r"private\s+final\s+float\[\]\s+orderMatrixValues\s*=\s*"
                  r"new\s+float\[\s*20\s*\]", text)
        and re.search(r"Arrays\.fill\(\s*orderMatrixValues", text)
        and re.search(r"orderMatrix\.set\(\s*orderMatrixValues\s*\)", text)
        and not re.search(r"orderMatrix\.set\(\s*new\s+float\[", text))
    return cfg


def config_from_cfg(cfg):
    """供模型使用的紧凑、可 JSON 序列化的时间轴描述。"""
    return {
        "intro_ms": cfg["INTRO_MS"],
        "feather": cfg["INFINITY_REVEAL_FEATHER"],
        "order_scale": float(cfg.get("order_scale", 1.0)),
        "curve": cfg.get("curve", cfg.get("curves", {}).get("infinity", "linear")),
        "curves": {k: cfg.get("curves", {}).get(k, cfg.get("curve", "linear"))
                   for k in LAYER_KEYS},
        "artboard_px": cfg["ARTBOARD_PX"],
        "start": {
            "doodle": cfg["DOODLE_START"],
            "infinity": cfg["INFINITY_START"],
            "word": cfg["WORD_START"],
            "swash": cfg["SWASH_START"],
        },
        "duration": {
            "doodle": cfg["DOODLE_DURATION"],
            "infinity": cfg["INFINITY_DURATION"],
            "word": cfg["WORD_DURATION"],
            "swash": cfg["SWASH_DURATION"],
        },
        "boxes": {"doodle": cfg["DOODLE_BOX"], "swash": cfg["SWASH_BOX"]},
        "word_parts": cfg["WORD_PARTS"],
    }


def load_layers(ref):
    layers = {}
    for key in LAYER_KEYS:
        rel = "res/drawable-nodpi/" + LAYER_FILES[key]
        data = read_bytes(rel, ref)
        img = Image.open(io.BytesIO(data)).convert("RGBA")
        if img.size != (ART, ART):
            raise SystemExit("%s is %s, expected 512x512" % (rel, img.size))
        layers[key] = {
            "rgba": np.array(img),
            "sha256": sha256(data),
        }
    return layers


def load_order(ref):
    rel = "res/drawable-nodpi/splash_infinity_order.png"
    data = read_bytes(rel, ref)
    img = Image.open(io.BytesIO(data))
    mode = img.mode
    arr = np.array(img.convert("RGBA"))
    r = arr[..., 0].astype(np.float64)
    g = arr[..., 1].astype(np.float64)
    high_precision = not np.array_equal(arr[..., 0], arr[..., 1])
    if high_precision:
        order = (r + g / 256.0) / 255.0
    else:
        order = r / 255.0
    return {
        "order": order.astype(np.float32),
        "raw": arr,
        "mode": mode,
        "size": img.size,
        "high_precision": high_precision,
        "sha256": sha256(data),
        "data": data,
    }


# --------------------------------------------------------------------------
# 时间轴 / 遮罩（SplashView 的独立重新实现）
# --------------------------------------------------------------------------
def reveal_progress(elapsed, start, duration, curve):
    if elapsed <= start:
        return 0.0
    if elapsed >= start + duration:
        return 1.0
    u = (elapsed - start) / float(duration)
    if curve == "linear":
        return u
    if curve == "balanced":
        return 0.6 * u + 0.4 * (3.0 * u * u - 2.0 * u * u * u)
    if curve == "smoothstep":
        return u * u * (3.0 - 2.0 * u)
    raise SystemExit("unsupported reveal curve: %s" % curve)


def inverse_progress(p, curve):
    p = np.clip(np.asarray(p, dtype=np.float64), 0.0, 1.0)
    if curve == "linear":
        return p
    u = np.linspace(0.0, 1.0, 40001)
    if curve == "balanced":
        s = 0.6 * u + 0.4 * (3.0 * u * u - 2.0 * u * u * u)
    else:
        s = u * u * (3.0 - 2.0 * u)
    return np.interp(p, s, u)


def sweep_mask(box, horizontal, progress, feather_fraction, art=ART):
    m = np.zeros((art, art), dtype=np.float32)
    p = max(0.0, min(1.0, float(progress)))
    if p <= 0.0:
        return m
    x0, y0, x1, y1 = box
    start, end = (x0, x1) if horizontal else (y0, y1)
    span = end - start
    if span <= 0:
        return m
    front = start + span * p
    feather = max(2.0, span * feather_fraction)
    tail = max(start, front - feather)
    ar = np.arange(art, dtype=np.float32)
    if horizontal:
        cols = np.clip((front - ar) / max(1e-6, front - tail), 0.0, 1.0)
        cols[ar <= tail] = 1.0
        cols[ar < x0] = 0.0
        cols[ar > x1] = 0.0
        m[:] = cols[None, :]
        m[(ar < y0) | (ar > y1), :] = 0.0
    else:
        rows = np.clip((front - ar) / max(1e-6, front - tail), 0.0, 1.0)
        rows[ar <= tail] = 1.0
        rows[ar < y0] = 0.0
        rows[ar > y1] = 0.0
        m[:] = rows[:, None]
        m[:, (ar < x0) | (ar > x1)] = 0.0
    return m


class Model:
    """SplashView 在 512 源画板上的绘制逻辑。"""

    def __init__(self, cfg, order, layers):
        self.cfg = cfg
        self.order = order
        self.feather = float(cfg["feather"])
        self.order_scale = float(cfg.get("order_scale", 1.0))
        self.curves = {k: cfg.get("curves", {}).get(k, cfg.get("curve", "linear"))
                       for k in LAYER_KEYS}
        self.curve = self.curves["infinity"]
        self.intro_ms = float(cfg["intro_ms"])
        self.ones = np.ones((ART, ART), dtype=np.float32)
        self.zeros = np.zeros((ART, ART), dtype=np.float32)
        self.layers = {}
        for key in LAYER_KEYS:
            arr = layers[key]["rgba"].astype(np.float32)
            self.layers[key] = {
                "rgb": arr[..., :3],
                "alpha": arr[..., 3] / 255.0,
                "alpha_raw": arr[..., 3],
            }
        self.word_parts = [list(p) for p in cfg["word_parts"]]
        self.total_word_weight = sum(p[5] for p in self.word_parts)
        self.regions = {
            "lefttop": self._box_mask(LEFT_TOP_BOX),
            "leftarc": self._box_mask(LEFT_ARC_BOX),
        }
        for _rk, _box in NEW_ROIS.items():
            self.regions[_rk] = self._box_mask(_box)
        self.ink = self.layers["infinity"]["alpha"] > 0.0
        yy_, xx_ = np.mgrid[0:ART, 0:ART]
        self.xx = xx_.astype(np.float64)
        self.yy = yy_.astype(np.float64)
        self.cross_disk = (np.hypot(self.xx - CROSS_X, self.yy - CROSS_Y)
                           <= CROSS_R) & self.ink
        x0, y0, x1, y1 = NE_GAP_BOX
        self.ne_box = np.zeros((ART, ART), dtype=bool)
        self.ne_box[y0:y1 + 1, x0:x1 + 1] = True
        self.ne_box &= self.ink
        self.ink_core = self.layers["infinity"]["alpha"] > 0.5
        gy, gx = np.gradient(self.order.astype(np.float64))
        self.grad = np.hypot(gx, gy).astype(np.float32)
        # 有效场：alpha = clamp((p - order_scale * order) / feather)
        self.order_eff = (self.order_scale * self.order).astype(np.float32)
        self.grad_eff = (self.order_scale * self.grad).astype(np.float32)

    @staticmethod
    def _box_mask(box):
        x0, y0, x1, y1 = box
        m = np.zeros((ART, ART), dtype=bool)
        m[y0:y1 + 1, x0:x1 + 1] = True
        return m

    def progress(self, key, elapsed):
        return reveal_progress(elapsed, self.cfg["start"][key],
                               self.cfg["duration"][key], self.curves[key])

    def mask(self, key, elapsed):
        p = self.progress(key, elapsed)
        if p <= 0.0:
            return None
        if p >= 1.0:
            return self.ones
        if key == "infinity":
            return np.clip((p - self.order_eff) / self.feather, 0.0, 1.0)
        if key == "doodle":
            return sweep_mask(self.cfg["boxes"]["doodle"], True, p, 0.3)
        if key == "swash":
            return sweep_mask(self.cfg["boxes"]["swash"], True, p, 0.06)
        if key == "word":
            return self._word_mask(elapsed)
        raise KeyError(key)

    def _word_mask(self, elapsed):
        in_word = elapsed - self.cfg["start"]["word"]
        duration = self.cfg["duration"]["word"]
        if in_word <= 0.0:
            return None
        if in_word >= duration:
            return self.ones
        written = (in_word / float(duration)) * self.total_word_weight
        mask = np.zeros((ART, ART), dtype=np.float32)
        consumed = 0.0
        for x0, y0, x1, y1, direction, weight in self.word_parts:
            if written >= consumed + weight:
                # Java：drawRect(x0-1, y0-1, x1+1, y1+1)。预览使用同样的
                # 整数切片；保持同一约定，使预览
                # 交叉校验比较的是公式，而不是光栅化器。
                mask[max(0, int(y0) - 1):min(ART, int(y1) + 2),
                     max(0, int(x0) - 1):min(ART, int(x1) + 2)] = 1.0
                consumed += weight
                continue
            local = (written - consumed) / weight
            if local > 0.0:
                horizontal = direction == 1.0
                part = sweep_mask((x0 - 1, y0 - 1, x1 + 1, y1 + 1), horizontal,
                                  local, 0.3 if horizontal else 0.2)
                np.maximum(mask, part, out=mask)
            break
        return mask

    def layer_mass(self, key, elapsed, region=None):
        p = self.progress(key, elapsed)
        if p <= 0.0:
            return 0.0
        w = self.layers[key]["alpha"]
        if region is not None:
            w = w * region
        if key == "infinity":
            if p >= 1.0:
                return float(w.sum())
            return float((w * np.clip((p - self.order_eff) / self.feather,
                                      0.0, 1.0)).sum())
        mask = self.mask(key, elapsed)
        return float((w * mask).sum())

    def render(self, elapsed):
        img = np.empty((ART, ART, 3), dtype=np.float32)
        img[:] = np.array(BG, dtype=np.float32)
        for key in LAYER_KEYS:
            mask = self.mask(key, elapsed)
            if mask is None:
                continue
            a = self.layers[key]["alpha"] * mask
            rgb = self.layers[key]["rgb"]
            img = img * (1.0 - a[..., None]) + rgb * a[..., None]
        return np.clip(np.rint(img), 0, 255).astype(np.uint8)

    def composite_full_layers(self):
        img = np.empty((ART, ART, 3), dtype=np.float32)
        img[:] = np.array(BG, dtype=np.float32)
        for key in LAYER_KEYS:
            a = self.layers[key]["alpha"]
            rgb = self.layers[key]["rgb"]
            img = img * (1.0 - a[..., None]) + rgb * a[..., None]
        return np.clip(np.rint(img), 0, 255).astype(np.uint8)


# --------------------------------------------------------------------------
# 数值辅助
# --------------------------------------------------------------------------
def wmedian(values, weights):
    values = np.asarray(values, dtype=np.float64)
    weights = np.asarray(weights, dtype=np.float64)
    if values.size == 0:
        return float("nan")
    idx = np.argsort(values)
    values = values[idx]
    weights = weights[idx]
    c = np.cumsum(weights)
    if c[-1] <= 0.0:
        return float("nan")
    j = int(np.searchsorted(c, 0.5 * c[-1]))
    return float(values[min(j, len(values) - 1)])


def wquantile(values, weights, q):
    values = np.asarray(values, dtype=np.float64)
    weights = np.asarray(weights, dtype=np.float64)
    if values.size == 0:
        return float("nan")
    idx = np.argsort(values)
    values = values[idx]
    weights = weights[idx]
    c = np.cumsum(weights)
    j = int(np.searchsorted(c, q * c[-1]))
    return float(values[min(j, len(values) - 1)])


def runs(mask):
    """返回 True 连续段的 [(first_index, last_index)]。"""
    out = []
    start = None
    for i, flag in enumerate(mask):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            out.append((start, i - 1))
            start = None
    if start is not None:
        out.append((start, len(mask) - 1))
    return out


def window_indices(times, start, duration):
    """其区间 [t(k-1), t(k)] 与该图层窗口相交的帧。"""
    return [k for k in range(1, len(times))
            if times[k] > start and times[k - 1] < start + duration]


def _round(x, nd=3):
    if x is None:
        return None
    if isinstance(x, float):
        if np.isnan(x) or np.isinf(x):
            return None
        return round(x, nd)
    return x


def _stats(times, vals, idx, fps, start_excl=2, tail_excl=1):
    """活跃窗口内的逐帧统计，包含零延迟帧。

    ``start_excl`` 与 ``tail_excl`` 帧数不计入“内部”统计：柔和的起步
    渐变与柔和的尾部收束本就合理低于稳态速率。它们改在 ``first3`` /
    ``last5`` / ``tail`` 中报告。提前停止显现墨迹的旧顺序图，若死尾长度
    超过一个柔边带，其零帧仍会出现在内部区间，因此这一区分不会掩盖停顿。
    """
    frame = 1000.0 / fps
    if not idx:
        return {"frames": 0}
    v = vals[idx].astype(np.float64)
    t = times[idx]
    n = len(v)
    mean = float(v.mean())
    res = {
        "frames": n,
        "first_t": float(t[0]),
        "last_t": float(t[-1]),
        "mean": _round(mean, 1),
        "max": _round(float(v.max()), 1),
        "max_t": float(t[int(np.argmax(v))]),
        "min": _round(float(v.min()), 1),
        "min_t": float(t[int(np.argmin(v))]),
        "cv": _round(float(v.std() / mean) if mean > 0 else None, 3),
        "max_over_mean": _round(float(v.max() / mean) if mean > 0 else None, 2),
        "zero_frames": int((v < 0.5).sum()),
        "first3": [[float(t[i]), _round(float(v[i]), 1)] for i in range(min(3, n))],
        "last3": [[float(t[i]), _round(float(v[i]), 1)]
                  for i in range(max(0, n - 3), n)],
        "last5": [[float(t[i]), _round(float(v[i]), 1)]
                  for i in range(max(0, n - 5), n)],
        "completion_frame": [_round(float(v[-1]), 1), _round(
            float(v[-1] / mean) if mean > 0 else None, 2)],
        "interior_excludes": {"first_frames": start_excl,
                              "last_frames": tail_excl},
    }
    interior = v[start_excl:n - tail_excl] if n > start_excl + tail_excl + 2 else v
    it = t[start_excl:n - tail_excl] if len(interior) == n - start_excl - tail_excl else t
    imean = float(interior.mean()) if len(interior) else 0.0
    res["interior"] = {
        "frames": len(interior),
        "mean": _round(imean, 1),
        "max": _round(float(interior.max()), 1) if len(interior) else None,
        "max_t": float(it[int(np.argmax(interior))]) if len(interior) else None,
        "min": _round(float(interior.min()), 1) if len(interior) else None,
        "min_t": float(it[int(np.argmin(interior))]) if len(interior) else None,
        "max_over_mean": _round(
            float(interior.max() / imean) if imean > 0 else None, 2),
        "min_over_mean": _round(
            float(interior.min() / imean) if imean > 0 else None, 2),
        "cv": _round(float(interior.std() / imean) if imean > 0 else None, 3),
    }
    # 严格位于内部区间的近静止帧连续段
    low = interior < max(1.0, 0.35 * mean)
    base = start_excl if len(interior) == n - start_excl - tail_excl else 0
    res["low_runs"] = [
        {"frames": b - a + 1,
         "start_t": float(t[base + a]),
         "end_t": float(t[base + b]),
         "ms": _round((t[base + b] - t[base + a] + frame), 1)}
        for a, b in runs(low)
    ]
    # 尾部收束：完成帧及其之前的若干帧
    tail_n = min(n, max(3, tail_excl + 1))
    tv = v[-tail_n:]
    tt = t[-tail_n:]
    res["tail"] = {
        "frames": int(tail_n),
        "deltas": [_round(float(x), 1) for x in tv],
        "times": [float(x) for x in tt],
        "non_increasing": bool(all(
            tv[i + 1] <= tv[i] * 1.02 + 0.5 for i in range(len(tv) - 1))),
        "completion_over_interior_mean": _round(
            float(tv[-1] / imean) if imean > 0 else None, 2),
        "max_over_interior_mean": _round(
            float(tv.max() / imean) if imean > 0 else None, 2),
    }
    return res


def local_outliers(vals, times, idx, half=3, hi=1.6, lo=0.5):
    """与其 ±half 邻域中位数相差很远的帧（包含两端）。"""
    v = vals[idx].astype(np.float64)
    t = times[idx]
    peaks, dips = [], []
    for i in range(len(v)):
        win_parts = []
        for j in range(max(0, i - half), min(len(v), i + half + 1)):
            if j != i:
                win_parts.append(v[j])
        if len(win_parts) < 2:
            continue
        med = float(np.median(win_parts))
        if med <= 0:
            continue
        ratio = float(v[i] / med)
        item = {"t": float(t[i]), "value": _round(float(v[i]), 1),
                "neighbour_median": _round(med, 1), "ratio": _round(ratio, 2)}
        if ratio >= hi:
            peaks.append(item)
        elif ratio <= lo:
            dips.append(item)
    peaks.sort(key=lambda d: -d["ratio"])
    dips.sort(key=lambda d: d["ratio"])
    return {"peaks": peaks[:6], "dips": dips[:6],
            "peak_count": len(peaks), "dip_count": len(dips)}


def order_checks(order, alpha, raw, feather, order_scale=1.0):
    ink = alpha > 0
    o = order[ink].astype(np.float64)
    w = alpha[ink].astype(np.float64)
    total = float(w.sum())
    out = {"ink_mass_px": _round(total, 1),
           "ink_pixels": int(ink.sum()),
           "order_scale": order_scale,
           "order_min_on_ink": float(o.min()),
           "order_max_on_ink": float(o.max()),
           "effective_order_min": float((order_scale * o).min()),
           "effective_order_max": float((order_scale * o).max())}
    out["mass_order_zero"] = _round(float(w[o <= 0.0].sum()), 1)
    out["mass_order_zero_frac"] = _round(
        float(w[o <= 0.0].sum()) / total, 4)
    out["mass_order_le_0p001"] = _round(float(w[o <= 0.001].sum()), 1)
    out["mass_order_le_0p001_frac"] = _round(
        float(w[o <= 0.001].sum()) / total, 4)
    out["mass_order_le_0p01_frac"] = _round(
        float(w[o <= 0.01].sum()) / total, 4)
    out["mass_tail_clipped"] = _round(
        float(w[order_scale * o + feather > 1.0].sum()), 1)
    out["mass_tail_clipped_frac"] = _round(
        float(w[order_scale * o + feather > 1.0].sum()) / total, 4)
    # 柔边公式在 progress=1 时必须已经完全不透明；
    # 否则 SplashView 的 p>=1 整图分支会使剩余柔边带突然跳出。
    eff_all = np.clip((1.0 - order_scale * order) / feather, 0.0, 1.0)
    out["formula_mask_min_at_p1"] = float(eff_all[ink].min())
    out["formula_mask_full_at_p1"] = bool(
        float(eff_all[ink].min()) >= 1.0 - 1e-5)
    bins = np.clip((o * 100.0).astype(int), 0, 99)
    bm = np.bincount(bins, weights=w, minlength=100)
    mean = float(bm.mean())
    out["bins"] = {
        "count": 100,
        "mean_mass": _round(mean, 1),
        "min_mass": _round(float(bm.min()), 1),
        "max_mass": _round(float(bm.max()), 1),
        "cv": _round(float(bm.std() / mean) if mean > 0 else None, 3),
        "max_over_mean": _round(float(bm.max() / mean) if mean > 0 else None, 2),
        "min_over_mean": _round(float(bm.min() / mean) if mean > 0 else None, 2),
        "bins_below_40pct": int((bm < 0.4 * mean).sum()),
        "bins_above_200pct": int((bm > 2.0 * mean).sum()),
        "first_bin_mass": _round(float(bm[0]), 1),
        "last_bin_mass": _round(float(bm[-1]), 1),
        "first10": [_round(float(x), 0) for x in bm[:10]],
        "last10": [_round(float(x), 0) for x in bm[-10:]],
    }
    # 光晕 / 双线性预回声：紧邻墨迹的非墨迹像素 order 为 0，而该墨迹
    # 的 order 已经 > 0.02。生成器会把 order 图膨胀 4 px；
    # 此处检查该留边确实存在。
    zero = (order <= 0.0) & ~ink
    ink_hi = ink & (order > 0.02)
    contaminated = np.zeros_like(ink)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0:
                continue
            shifted = np.zeros_like(ink)
            ys0, ys1 = max(0, -dy), min(ART, ART - dy)
            xs0, xs1 = max(0, -dx), min(ART, ART - dx)
            shifted[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx] = \
                ink_hi[ys0:ys1, xs0:xs1]
            contaminated |= shifted & zero
    out["halo_zero_ring_pixels"] = int(contaminated.sum())
    out["halo_zero_ring_ink_mass"] = _round(
        float(alpha[contaminated].sum()), 2)
    # --- 交叉点圆盘 / NE 臂 / 起笔圆头 -------------------------
    ink_all = alpha > 0
    a_all = alpha.astype(np.float64)
    yy, xx = np.mgrid[0:ART, 0:ART]
    disk = (np.hypot(xx - CROSS_X, yy - CROSS_Y) <= CROSS_R) & ink_all
    disk_order = order[disk]
    disk_mass = float(a_all[disk].sum())
    pre_drawn = float(a_all[disk & (order <= CROSS_PREDRAW_ORDER)].sum())
    return_pass = float(a_all[disk & (order > 0.30)].sum())
    out["crossing"] = {
        "center": [CROSS_X, CROSS_Y], "radius": CROSS_R,
        "ink_mass": _round(disk_mass, 1),
        "order_min": float(disk_order.min()) if disk_order.size else None,
        "order_max": float(disk_order.max()) if disk_order.size else None,
        "order_quantiles": [_round(float(q), 4) for q in
                            np.quantile(disk_order, [0.0, 0.05, 0.25, 0.5,
                                                     0.75, 0.95, 1.0])]
        if disk_order.size else [],
        "pre_drawn_mass": _round(pre_drawn, 1),
        "pre_drawn_order_le": CROSS_PREDRAW_ORDER,
        "pre_drawn_frac": _round(pre_drawn / disk_mass if disk_mass else None, 4),
        "return_pass_mass_order_gt_0p30": _round(return_pass, 1),
        "return_order_min": _round(float(disk_order[disk_order > 0.30].min()), 4)
        if (disk_order > 0.30).any() else None,
    }
    x0, y0, x1, y1 = NE_GAP_BOX
    ne_box = np.zeros((ART, ART), dtype=bool)
    ne_box[y0:y1 + 1, x0:x1 + 1] = True
    ne_sel = ne_box & ink_all
    out["ne_gap"] = {
        "box": list(NE_GAP_BOX), "order_gt": NE_GAP_ORDER,
        "ink_mass": _round(float(a_all[ne_sel].sum()), 1),
        "late_mass": _round(float(a_all[ne_sel & (order > NE_GAP_ORDER)].sum()), 1),
        "order_min": float(order[ne_sel].min()) if ne_sel.any() else None,
        "order_max": float(order[ne_sel].max()) if ne_sel.any() else None,
    }
    start_sel = ink_all & (order <= 0.05)
    sw = a_all[start_sel]
    scx = float((sw * xx[start_sel]).sum() / sw.sum()) if sw.sum() > 0 else None
    scy = float((sw * yy[start_sel]).sum() / sw.sum()) if sw.sum() > 0 else None
    out["start_cap"] = {
        "order_le": 0.05,
        "mass": _round(float(sw.sum()), 1),
        "centroid": [_round(scx, 1), _round(scy, 1)] if sw.sum() > 0 else None,
        "on_ne_arm": bool(scx is not None and 265.0 <= scx <= 295.0
                          and 150.0 <= scy <= 180.0),
        "crossing_disc_mass_in_cap": _round(
            float(a_all[start_sel & (np.hypot(xx - CROSS_X, yy - CROSS_Y)
                                     <= CROSS_R)].sum()), 1),
    }
    out["raw"] = {
        "mode": raw["mode"],
        "shape": list(raw["raw"].shape),
        "alpha_all_255": bool((raw["raw"][..., 3] == 255).all()),
        "blue_all_zero": bool((raw["raw"][..., 2] == 0).all()),
        "green_equals_red": bool(np.array_equal(raw["raw"][..., 0],
                                                raw["raw"][..., 1])),
        "high_precision_16bit": bool(raw["high_precision"]),
    }
    return out


def ramp_stats(model, box, fps):
    region = model.regions[box] if box in model.regions else model._box_mask(box)
    alpha = model.layers["infinity"]["alpha"]
    sel = region & (alpha > 0.05)
    o = model.order_eff[sel].astype(np.float64)
    w = alpha[sel].astype(np.float64)
    if o.size == 0:
        return {}
    f = model.feather
    start = model.cfg["start"]["infinity"]
    dur = model.cfg["duration"]["infinity"]
    curve = model.curves.get("infinity", model.curve)
    u0 = inverse_progress(o, curve)
    u1 = inverse_progress(np.minimum(1.0, o + f), curve)
    t0 = start + u0 * dur
    t1 = start + u1 * dur
    ramp = t1 - t0
    frame = 1000.0 / fps
    res = {
        "ink_mass": _round(float(w.sum()), 1),
        "ink_mass_frac": _round(float(w.sum() / model.layers["infinity"]["alpha"].sum()), 4),
        "ramp_ms": {
            "p10": _round(wquantile(ramp, w, 0.1), 2),
            "p50": _round(wquantile(ramp, w, 0.5), 2),
            "p90": _round(wquantile(ramp, w, 0.9), 2),
            "mean": _round(float((ramp * w).sum() / w.sum()), 2),
            "max": _round(float(ramp.max()), 2),
        },
        "ramp_frames_60": _round(
            wquantile(ramp, w, 0.5) * 60.0 / 1000.0, 2),
        "ramp_frames_120": _round(
            wquantile(ramp, w, 0.5) * 120.0 / 1000.0, 2),
        "mass_ramp_under_1frame_60": _round(
            float(w[ramp < 1000.0 / 60.0].sum() / w.sum()), 3),
        "mass_ramp_under_1frame_120": _round(
            float(w[ramp < 1000.0 / 120.0].sum() / w.sum()), 3),
    }
    return res


def geometry_stats(model, times, progress, delta, idx, box, fps):
    """某区域经过段中的前沿推进（px/帧）与柔边宽度（px）。"""
    region = model.regions[box]
    alpha = model.layers["infinity"]["alpha"]
    core = region & (alpha > 0.5)
    order = model.order_eff
    grad = model.grad_eff  # d(有效 order)/dx，有效 order = scale*order
    frame = 1000.0 / fps
    advances, widths, rows = [], [], []
    for k in idx:
        p_prev = float(progress[k - 1])
        p_cur = float(progress[k])
        if p_cur <= p_prev:
            continue
        band = core & (order > p_prev) & (order <= p_cur)
        if not band.any():
            continue
        g = wmedian(grad[band], alpha[band])
        if not np.isfinite(g) or g <= 1e-9:
            continue
        adv = (p_cur - p_prev) / g
        width = model.feather / g
        advances.append(adv)
        widths.append(width)
        rows.append({"t": float(times[k]), "advance_px": _round(adv, 2),
                     "soft_width_px": _round(width, 2),
                     "delta_mass": _round(float(delta[k]), 1)})
    if not advances:
        return {}
    a = np.array(advances)
    wd = np.array(widths)
    ratio = wd / np.maximum(a, 1e-9)
    peak_i = int(np.argmax(delta[idx]))
    peak_k = idx[peak_i]
    peak_row = None
    for row in rows:
        if abs(row["t"] - float(times[peak_k])) < 1e-6:
            peak_row = row
            break
    return {
        "band_frames": len(advances),
        "advance_px": {
            "median": _round(float(np.median(a)), 2),
            "p90": _round(float(np.quantile(a, 0.9)), 2),
            "max": _round(float(a.max()), 2),
            "min": _round(float(a.min()), 2),
        },
        "soft_width_px": {
            "median": _round(float(np.median(wd)), 2),
            "min": _round(float(wd.min()), 2),
            "max": _round(float(wd.max()), 2),
        },
        "soft_over_advance": {
            "median": _round(float(np.median(ratio)), 2),
            "min": _round(float(ratio.min()), 2),
        },
        "advance_over_soft": {
            "median": _round(float(np.median(a / wd)), 2),
            "max": _round(float((a / wd).max()), 2),
        },
        "peak_frame": {
            "t": float(times[peak_k]),
            "delta_mass": _round(float(delta[peak_k]), 1),
            "advance_px": peak_row["advance_px"] if peak_row else None,
            "soft_width_px": peak_row["soft_width_px"] if peak_row else None,
        },
        "rows": rows,
    }


def pass_stats(times, vals, idx, fps):
    """某区域中墨迹到达的最大连续段。"""
    frame = 1000.0 / fps
    v = vals[idx].astype(np.float64)
    t = times[idx]
    if len(v) == 0:
        return {}
    active = v > 0.05
    r = runs(active)
    if not r:
        return {}
    r.sort(key=lambda ab: v[ab[0]:ab[1] + 1].sum(), reverse=True)
    a, b = r[0]
    seg = v[a:b + 1]
    ts = t[a:b + 1]
    mean = float(seg.mean())
    return {
        "run_frames": int(b - a + 1),
        "start_t": float(ts[0]),
        "end_t": float(ts[-1]),
        "total_mass": _round(float(seg.sum()), 1),
        "mean": _round(mean, 1),
        "max": _round(float(seg.max()), 1),
        "max_t": float(ts[int(np.argmax(seg))]),
        "max_over_mean": _round(float(seg.max() / mean) if mean > 0 else None, 2),
        "cv": _round(float(seg.std() / mean) if mean > 0 else None, 3),
        "min_over_mean": _round(float(seg.min() / mean) if mean > 0 else None, 2),
        "peak_local_index": int(a + int(np.argmax(seg))),
        "run_start_index": int(a),
        "run_end_index": int(b),
        "deltas": [_round(float(x), 1) for x in seg],
        "times": [float(x) for x in ts],
    }


# --------------------------------------------------------------------------
# 序列
# --------------------------------------------------------------------------
def compute_series(model, fps):
    frame = 1000.0 / fps
    n = int(np.ceil(model.intro_ms / frame)) + 2
    times = np.arange(n + 1) * frame
    keys = ("total",) + LAYER_KEYS + ("lefttop", "leftarc") + tuple(NEW_ROIS)
    delta = {k: np.zeros(len(times)) for k in keys}
    progress = {k: np.zeros(len(times)) for k in LAYER_KEYS}
    prev = {k: 0.0 for k in keys}
    for k, t in enumerate(times):
        for key in LAYER_KEYS:
            p = model.progress(key, t)
            progress[key][k] = p
            m = model.layer_mass(key, t)
            delta[key][k] = max(0.0, m - prev[key])
            prev[key] = m
        for box in ("lefttop", "leftarc") + tuple(NEW_ROIS):
            m = model.layer_mass("infinity", t, region=model.regions[box])
            delta[box][k] = max(0.0, m - prev[box])
            prev[box] = m
        delta["total"][k] = float(sum(delta[key][k] for key in LAYER_KEYS))
    return {"times": times, "delta": delta, "progress": progress}


# --------------------------------------------------------------------------
# 分析
# --------------------------------------------------------------------------
def _inf_mass(model, t, scale):
    """给定显式 order 缩放时，时刻 t 的无穷符号墨迹质量。"""
    p = model.progress("infinity", t)
    if p <= 0.0:
        return 0.0
    w = model.layers["infinity"]["alpha"]
    if p >= 1.0:
        return float(w.sum())
    return float((w * np.clip((p - scale * model.order) / model.feather,
                              0.0, 1.0)).sum())


def infinity_phase_sweep(model, fps, phases=24):
    """各帧相位下的最坏完成帧 / 内部均匀性。

    真实设备不会把帧时钟对齐到图层起点的整数倍，因此进度到达 1 之前的
    最后一帧可能落在 [0, 一帧] 内的任意位置。本函数在一个帧长内铺开
    多个相位重放无穷图层，并报告完成帧质量以及内部 max/mean 的范围，
    覆盖实际发布的映射，也覆盖未映射 order scale=1 的反事实情形
    （即没有 ``(1-F)`` 映射时尾部会怎样）。
    """
    frame = 1000.0 / fps
    f = model.feather
    start = model.cfg["start"]["infinity"]
    dur = model.cfg["duration"]["infinity"]
    ramp_frames = f * dur * fps / 1000.0
    excl = max(2, int(np.ceil(ramp_frames)) + 1)
    out = {"phases": phases, "excluded_frames": excl,
           "ramp_frames": _round(ramp_frames, 2)}
    for group, scale in (("actual", model.order_scale),
                         ("counterfactual_k1", 1.0)):
        comp, comp_ratio = [], []
        inner_max, inner_min = [], []
        tail_ok = True
        tail_max = []
        first_frame = []
        for ph in np.linspace(0.0, frame, phases, endpoint=False):
            times = ph + np.arange(0, int(np.ceil((start + dur) / frame)) + 2) * frame
            masses = np.array([_inf_mass(model, float(t), scale) for t in times])
            delta = np.diff(np.concatenate([[0.0], masses]))
            idx = window_indices(times, start, dur)
            v = delta[idx]
            if len(v) < excl + 4:
                continue
            inner = v[excl:len(v) - excl]
            imean = float(inner.mean())
            inner_max.append(float(inner.max() / imean))
            inner_min.append(float(inner.min() / imean))
            comp.append(float(v[-1]))
            comp_ratio.append(float(v[-1] / imean) if imean > 0 else float("nan"))
            tail = v[-min(len(v), max(3, excl + 1)):]
            tail_max.append(float(tail.max() / imean))
            tail_ok = tail_ok and all(
                tail[i + 1] <= tail[i] * 1.02 + 0.5 for i in range(len(tail) - 1))
            first_frame.append(float(v[0]))
        out[group] = {
            "completion_px": [_round(min(comp), 1), _round(max(comp), 1)],
            "completion_over_interior_mean": [
                _round(min(comp_ratio), 2), _round(max(comp_ratio), 2)],
            "interior_max_over_mean": [
                _round(min(inner_max), 3), _round(max(inner_max), 3)],
            "interior_min_over_mean": [
                _round(min(inner_min), 3), _round(max(inner_min), 3)],
            "max_tail_over_interior_mean": [
                _round(min(tail_max), 2), _round(max(tail_max), 2)],
            "tail_non_increasing_all_phases": bool(tail_ok),
            "first_frame_px": [_round(min(first_frame), 1),
                               _round(max(first_frame), 1)],
        }
    return out


def curve_value(curve, u):
    if curve == "linear":
        return u
    if curve == "balanced":
        return 0.6 * u + 0.4 * (3.0 * u * u - 2.0 * u * u * u)
    if curve == "smoothstep":
        return u * u * (3.0 - 2.0 * u)
    raise SystemExit("unsupported curve %r" % (curve,))


def curve_velocity(curve, u):
    if curve == "linear":
        return 1.0
    if curve == "balanced":
        return 0.6 + 2.4 * u * (1.0 - u)
    if curve == "smoothstep":
        return 6.0 * u * (1.0 - u)
    raise SystemExit("unsupported curve %r" % (curve,))


def curve_metrics(curve):
    """解析斜率/积分指标：峰值斜率、端点斜率、单调性。"""
    us = np.linspace(0.0, 1.0, 4001)
    vs = np.array([curve_value(curve, u) for u in us])
    dv = np.diff(vs) / np.diff(us)
    h = 1e-4
    slope_start = (curve_value(curve, h) - curve_value(curve, 0.0)) / h
    slope_end = (curve_value(curve, 1.0) - curve_value(curve, 1.0 - h)) / h
    vels = np.array([curve_velocity(curve, u) for u in us])
    integral_v = float(np.sum((vels[:-1] + vels[1:]) * 0.5 * np.diff(us)))
    integral_p = float(np.sum((vs[:-1] + vs[1:]) * 0.5 * np.diff(us)))
    return {"curve": curve,
            "max_slope": round(float(dv.max()), 4),
            "min_slope": round(float(dv.min()), 4),
            "slope_start": round(float(slope_start), 4),
            "slope_end": round(float(slope_end), 4),
            "monotone": bool(np.all(dv >= -1e-9)),
            "p0": round(float(curve_value(curve, 0.0)), 6),
            "p1": round(float(curve_value(curve, 1.0)), 6),
            "integral_v": round(integral_v, 5),
            "integral_p": round(integral_p, 5),
            "mean_p": round(integral_p, 5)}


def _blob_components(dn, thr=BLOB_DN_THR, min_mass=BLOB_MIN_MASS):
    """delta alpha > thr 的像素组成的 8 邻域连通域。

    返回墨迹质量至少为 min_mass 的连通域。该连通域遮罩是单帧的 *新墨迹*，
    因此两个团块意味着前沿在同一帧内于两处之间跳跃（旧交叉点起笔会这样）。
    """
    mask = dn > thr
    ys, xs = np.where(mask)
    seen = np.zeros_like(mask)
    out = []
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if seen[y0, x0]:
            continue
        stack = [(y0, x0)]
        seen[y0, x0] = True
        pix = []
        while stack:
            y, x = stack.pop()
            pix.append((y, x))
            for dy in (-1, 0, 1):
                ny = y + dy
                if ny < 0 or ny >= ART:
                    continue
                for dx in (-1, 0, 1):
                    nx = x + dx
                    if 0 <= nx < ART and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        wm = 0.0
        wxs = 0.0
        wys = 0.0
        for y, x in pix:
            w = float(dn[y, x])
            wm += w
            wxs += w * x
            wys += w * y
        if wm >= min_mass:
            out.append({"mass": round(wm, 1), "x": round(wxs / wm, 1),
                        "y": round(wys / wm, 1)})
    out.sort(key=lambda b: -b["mass"])
    return out


def infinity_continuity(model, fps):
    """无穷符号显现的逐帧连续性：团块、质心、交叉点。

    独立于逐层质量统计：逐帧重放精确的逐像素增量墨迹，对其运行连通域，
    跟踪新墨迹的 alpha 加权质心，并测量有多少新墨迹落入 17 px 交叉点圆盘。
    交叉点圆盘不允许被起笔 dab 预画，且必须在回程中以短连续段写出。
    """
    frame = 1000.0 / fps
    start = model.cfg["start"]["infinity"]
    dur = model.cfg["duration"]["infinity"]
    curve = model.curves["infinity"]
    f = model.feather
    k = model.order_scale
    alpha = model.layers["infinity"]["alpha"].astype(np.float64)
    order = model.order
    n = int(np.ceil((start + dur) / frame)) + 2
    prev = np.zeros((ART, ART), dtype=np.float32)
    rows = []
    last = None
    for kk in range(1, n + 1):
        t = kk * frame
        p = reveal_progress(t, start, dur, curve)
        if p <= 0.0:
            a = np.zeros((ART, ART), dtype=np.float32)
        elif p >= 1.0:
            a = model.ones
        else:
            a = np.clip((p - k * order) / f, 0.0, 1.0).astype(np.float32)
        dn = alpha * np.maximum(a - prev, 0.0)
        mass = float(dn.sum())
        if mass > 0.5:
            cx = float((dn * model.xx).sum() / mass)
            cy = float((dn * model.yy).sum() / mass)
            adv = float(np.hypot(cx - last[0], cy - last[1])) if last else 0.0
            blobs = _blob_components(dn)
            cross = float((dn * model.cross_disk).sum())
            rows.append({
                "t": round(float(t), 2), "mass": round(mass, 2),
                "cx": round(cx, 2), "cy": round(cy, 2),
                "advance": round(adv, 3), "cross": round(cross, 2),
                "components": len(blobs), "blobs": blobs,
            })
            last = (cx, cy)
        prev = a
    out = {"fps": fps, "frame_ms": frame, "curve": curve,
           "ink_mass_total": round(float(alpha.sum()), 2),
           "rows_count": len(rows), "rows": rows}
    if not rows:
        return out
    masses = np.array([r["mass"] for r in rows])
    ts = np.array([r["t"] for r in rows])
    peak_i = int(np.argmax(masses))
    peak = float(masses[peak_i])
    peak_t = float(ts[peak_i])
    out["first6"] = [[r["t"], r["mass"]] for r in rows[:6]]
    out["last6"] = [[r["t"], r["mass"]] for r in rows[-6:]]
    out["peak"] = round(peak, 2)
    out["peak_t"] = round(peak_t, 2)
    out["first_active_t"] = float(rows[0]["t"])
    out["last_active_t"] = float(rows[-1]["t"])

    # --- 连通域 / 团块 --------------------------------------
    multi = [{"t": r["t"], "mass": r["mass"], "components": r["components"],
              "blobs": r["blobs"]}
             for r in rows
             if r["mass"] >= BLOB_FRAME_MIN_MASS and r["components"] > 1]
    zero = [{"t": r["t"], "mass": r["mass"]} for r in rows
            if r["mass"] >= BLOB_FRAME_MIN_MASS and r["components"] == 0]
    checked = [r for r in rows if r["mass"] >= BLOB_FRAME_MIN_MASS]
    out["blobs"] = {
        "dn_thr": BLOB_DN_THR, "min_component_mass": BLOB_MIN_MASS,
        "frame_min_mass": BLOB_FRAME_MIN_MASS,
        "checked_frames": len(checked),
        "multi_frames": multi,
        "zero_component_frames": zero,
        "all_single": len(multi) == 0 and len(zero) == 0,
    }

    # --- 质心推进 --------------------------------------------------
    adv_rows = [r for r in rows if r["mass"] >= 20.0]

    def adv_block(sel):
        if len(sel) < 2:
            return {}
        a = np.array([r["advance"] for r in sel])
        med = float(np.median(a))
        ratios = []
        for i, r in enumerate(sel):
            win = [sel[j]["advance"] for j in range(max(0, i - 3),
                                                    min(len(sel), i + 4))
                   if j != i]
            if len(win) >= 2:
                m = float(np.median(win))
                if m > 0.05:
                    ratios.append((r["advance"] / m, r["t"], r["advance"], m))
        ratios.sort(key=lambda x: -x[0])
        return {
            "n": len(sel), "min": round(float(a.min()), 2),
            "max": round(float(a.max()), 2), "median": round(med, 2),
            "max_over_median": round(float(a.max() / med) if med else None, 2),
            "min_over_median": round(float(a.min() / med) if med else None, 2),
            "max_local_ratio": round(float(ratios[0][0]), 2) if ratios else None,
            "max_local_t": ratios[0][1] if ratios else None,
            "max_local_value": round(float(ratios[0][2]), 2) if ratios else None,
            "max_local_neighbour_median": round(float(ratios[0][3]), 2)
            if ratios else None,
            "top_local": [[round(x[0], 2), x[1]] for x in ratios[:4]],
        }

    t0 = start + ADV_STEADY_FRAC[0] * dur
    t1 = start + ADV_STEADY_FRAC[1] * dur
    steady = [r for r in adv_rows if t0 <= r["t"] <= t1]
    cross_t0 = start + ADV_CROSS_FRAC[0] * dur
    cross_t1 = start + ADV_CROSS_FRAC[1] * dur
    cross_win = [r for r in adv_rows if cross_t0 <= r["t"] <= cross_t1]
    out["advance"] = {
        "steady_window": [round(t0, 1), round(t1, 1)],
        "steady": adv_block(steady),
        "crossing_window": [round(cross_t0, 1), round(cross_t1, 1)],
        "crossing": adv_block(cross_win),
    }
    if cross_win:
        a = np.array([r["advance"] for r in cross_win])
        out["advance"]["crossing"]["max_over_min"] = round(
            float(a.max() / a.min()) if a.min() > 0 else None, 2)
    out["advance"]["series"] = [[r["t"], r["advance"], r["mass"]]
                                for r in adv_rows]
    # 交叉点窗口推进范围的可读摘要（新版：约 17.7-21.0）
    if cross_win:
        a = np.array([r["advance"] for r in cross_win])
        out["advance"]["crossing_range"] = [round(float(a.min()), 2),
                                            round(float(a.max()), 2)]

    # --- 回程写出的交叉点圆盘 -------------------------
    cross_rows = [(r["t"], r["cross"], r["mass"]) for r in rows]
    flags = [c >= CROSS_FRAME_MIN_MASS for _, c, _ in cross_rows]
    runs = []
    a = None
    for i, fl in enumerate(flags + [False]):
        if fl and a is None:
            a = i
        elif not fl and a is not None:
            runs.append((a, i - 1))
            a = None
    run_list = []
    for a, b in runs:
        seg = [cross_rows[i][1] for i in range(a, b + 1)]
        run_list.append({
            "start_t": cross_rows[a][0], "end_t": cross_rows[b][0],
            "frames": b - a + 1, "total": round(float(sum(seg)), 1),
            "peak": round(float(max(seg)), 1),
            "peak_share": round(float(max(seg) / sum(seg)), 3) if sum(seg) else None,
            "per_frame": [[cross_rows[i][0], cross_rows[i][1]]
                          for i in range(a, b + 1)],
        })
    main = max(run_list, key=lambda r: r["total"]) if run_list else None
    main_run = max(run_list, key=lambda r: r["total"]) if run_list else None
    if main_run:
        main_run = dict(main_run)
        main_run["per_frame"] = main_run.get("per_frame")
    pre_cut = start + 0.45 * dur
    out["crossing_run"] = {
        "frame_threshold": CROSS_FRAME_MIN_MASS,
        "runs": run_list,
        "main": main,
        "main_per_frame": main_run.get("per_frame") if main_run else None,
        "pre700_mass": round(float(sum(c for t, c, _ in cross_rows
                                      if t < pre_cut)), 1),
        "pre_window_mass": round(float(sum(c for t, c, _ in cross_rows
                                          if t < pre_cut)), 1),
        "post850_mass": round(float(sum(c for t, c, _ in cross_rows
                                       if t > start + 0.9 * dur)), 1),
        "series_690_840": [[t, c] for t, c, _ in cross_rows
                           if start + 0.35 * dur <= t <= start + 0.75 * dur],
        "series_780_900": [[t, c] for t, c, _ in cross_rows
                           if start + 0.40 * dur <= t <= start + 0.65 * dur],
        "all_series": [[t, c] for t, c, _ in cross_rows],
    }

    # --- 缓动曲线检查（解析期望 + 形状） ----------------
    cm = curve_metrics(curve)
    max_slope = cm["max_slope"]
    expected_peak = (float(alpha.sum()) / k) * max_slope * (frame / dur)
    fade_ms = f * dur / max_slope if max_slope > 0 else None
    body_lo = start + 0.175 * dur
    body_hi = start + 0.80 * dur
    inner = [i for i in range(len(rows))
             if body_lo <= rows[i]["t"] <= body_hi]
    ratios = []
    for i in inner:
        win = [masses[j] for j in range(max(0, i - 2), min(len(rows), i + 3))
               if j != i]
        if len(win) >= 2:
            med = float(np.median(win))
            if med > 0:
                ratios.append((float(masses[i] / med), rows[i]["t"]))
    ratios.sort(key=lambda x: -x[0])
    up_ok = all(masses[i + 1] >= masses[i] * 0.97 - 0.5 for i in range(peak_i))
    down_ok = all(masses[i + 1] <= masses[i] * 1.03 + 0.5
                  for i in range(peak_i, len(masses) - 1))
    first6 = [r["mass"] for r in rows[:6]]
    last6 = [r["mass"] for r in rows[-6:]]
    trailing_ms = (start + dur) - float(rows[-1]["t"])
    # 逐帧局部淡入 = F*D/v(t)；取当前 fps 所有活跃帧的最小值
    fade_min = None
    for r in rows:
        u = (float(r["t"]) - start) / dur
        u = min(max(u, 0.0), 1.0)
        v = curve_velocity(curve, u)
        fm = f * dur / v if v > 0 else float("inf")
        fr = fm * fps / 1000.0
        if fade_min is None or fr < fade_min[0]:
            fade_min = (fr, float(r["t"]), fm, v)
    out["ease"] = {
        "curve": curve, "max_slope": max_slope,
        "mean": round(float(masses.mean()), 2),
        "fade_frames_min": round(fade_min[0], 2) if fade_min else None,
        "fade_frames_min_t": fade_min[1] if fade_min else None,
        "fade_ms_min": round(fade_min[2], 2) if fade_min else None,
        "fade_v_min": round(fade_min[3], 3) if fade_min else None,
        "expected_peak": round(expected_peak, 2),
        "peak_over_expected": round(peak / expected_peak, 4)
        if expected_peak > 0 else None,
        "unimodal_up": bool(up_ok), "unimodal_down": bool(down_ok),
        "local_max_ratio": round(ratios[0][0], 3) if ratios else None,
        "local_max_t": ratios[0][1] if ratios else None,
        "local_min_ratio": round(ratios[-1][0], 3) if ratios else None,
        "local_min_t": ratios[-1][1] if ratios else None,
        "local_top": [[round(x[0], 3), x[1]] for x in ratios[:4]],
        "local_bottom": [[round(x[0], 3), x[1]] for x in ratios[-4:]],
        "first6": first6, "last6": last6,
        "first_increasing": bool(all(first6[i + 1] > first6[i]
                                     for i in range(len(first6) - 1))),
        "last_decreasing": bool(all(last6[i + 1] < last6[i]
                                    for i in range(len(last6) - 1))),
        "first_active_mass": first6[0] if first6 else None,
        "last_active_mass": last6[-1] if last6 else None,
        "trailing_ms_after_last_active": round(float(trailing_ms), 1),
        "fade_ms": round(fade_ms, 2) if fade_ms is not None else None,
        "fade_frames": round(fade_ms * fps / 1000.0, 2)
        if fade_ms is not None else None,
    }
    return out


def analyze(model, series, fps, order_info):
    times = series["times"]
    delta = series["delta"]
    progress = series["progress"]
    frame = 1000.0 / fps
    res = {"fps": fps, "frame_ms": frame, "layers": {}, "regions": {}}
    cfg = model.cfg

    # 各图层在其时间窗口内的节奏
    for key in LAYER_KEYS:
        start = cfg["start"][key]
        dur = cfg["duration"][key]
        idx = window_indices(times, start, dur)
        if key == "infinity":
            ramp_frames = model.feather * dur * fps / 1000.0
            ex = max(2, int(np.ceil(ramp_frames)) + 1)
            start_excl, tail_excl = ex, ex
        else:
            start_excl, tail_excl = 2, 1
        st = _stats(times, delta[key], idx, fps, start_excl, tail_excl)
        st["window"] = {"start": start, "end": start + dur}
        n = len(idx)
        if key == "infinity":
            out_idx = idx[start_excl:n - tail_excl]
        else:
            # 擦除类图层：完成帧会填满剩余的柔边
            # 带，因此也纳入峰值检测。
            out_idx = idx[min(2, n):]
        lo = local_outliers(delta[key], times, out_idx)
        st["local_outliers"] = lo
        st["peaks"] = lo["peaks"]
        res["layers"][key] = st
    res["infinity_phase_sweep"] = infinity_phase_sweep(model, fps)

    # 整段开屏
    k_max = int(np.ceil(model.intro_ms / frame)) + 1
    idx_total = [k for k in range(1, min(len(times), k_max + 1))
                 if times[k] <= model.intro_ms + frame + 1e-6]
    total = _stats(times, delta["total"], idx_total, fps)
    tv = delta["total"]
    ink_idx = [k for k in idx_total if tv[k] > 0.5]
    if ink_idx:
        first_k, last_k = ink_idx[0], ink_idx[-1]
        gaps = []
        dead = tv[first_k:last_k + 1] < 0.5
        for a, b in runs(dead):
            gaps.append({"start_t": float(times[first_k + a]),
                         "end_t": float(times[first_k + b]),
                         "ms": _round((times[first_k + b] - times[first_k + a]
                                       + frame), 1)})
        total["first_ink_t"] = float(times[first_k])
        total["last_ink_t"] = float(times[last_k])
        total["head_dead_ms"] = _round(float(times[first_k]), 1)
        total["tail_dead_ms"] = _round(
            max(0.0, model.intro_ms - float(times[last_k])), 1)
        total["dead_runs"] = gaps
        total["longest_dead_run_ms"] = _round(
            max((g["ms"] for g in gaps), default=0.0), 1)
    total["local_outliers"] = local_outliers(tv, times, idx_total)
    # 图层交接
    order_keys = list(LAYER_KEYS)
    overlaps = []
    for i in range(len(order_keys) - 1):
        a, b = order_keys[i], order_keys[i + 1]
        ea = cfg["start"][a] + cfg["duration"][a]
        sb = cfg["start"][b]
        overlaps.append({"from": a, "to": b,
                         "overlap_ms": _round(ea - sb, 1)})
    ends = {key: cfg["start"][key] + cfg["duration"][key] for key in LAYER_KEYS}
    total["layer_overlaps"] = overlaps
    total["layer_ends"] = ends
    total["max_layer_end"] = max(ends.values())
    total["intro_slack_ms"] = _round(model.intro_ms - max(ends.values()), 1)
    res["total"] = total

    # 用户区域经过段 + 柔边 / 推进
    for box in ("lefttop", "leftarc"):
        idx = [k for k in range(1, len(times))
               if delta[box][k] > 0.05 or delta[box][k - 1] > 0.05]
        ps = pass_stats(times, delta[box], idx, fps)
        if ps:
            ps["soft_edge"] = ramp_stats(model, box, fps)
            all_idx = [k for k in range(1, len(times))
                       if delta[box][k] > 0.05]
            ps["geometry"] = geometry_stats(model, times, progress["infinity"],
                                            delta[box], all_idx, box, fps)
        res["regions"][box] = ps

    # 整段 ROI 峰值（无右底 / SE 臂热点）
    roi_peaks = {}
    for rk in NEW_ROIS:
        idx = [k for k in range(1, len(times)) if delta[rk][k] > 0.05]
        if idx:
            seg = delta[rk][idx]
            mi = int(np.argmax(seg))
            roi_peaks[rk] = {"peak": _round(float(seg[mi]), 2),
                             "t": float(times[idx[mi]]),
                             "total": _round(float(seg.sum()), 1)}
    res["roi_peaks"] = roi_peaks

    # 顺序图检查（仅需无穷图层 + 顺序图）
    res["order"] = order_checks(model.order, model.layers["infinity"]["alpha"],
                                order_info, model.feather, model.order_scale)

    # 全局有效 order 尺度：每单位有效 order 对应的像素数
    g = model.grad_eff[model.ink_core]
    med = float(np.median(g))
    res["order_scale_px"] = _round(1.0 / med if med > 0 else None, 1)
    res["curves"] = dict(model.curves)
    res["curve_metrics"] = {k: curve_metrics(model.curves[k]) for k in LAYER_KEYS}
    res["continuity"] = infinity_continuity(model, fps)
    return res


# --------------------------------------------------------------------------
# 平滑播放头 + 单帧步长上限
# --------------------------------------------------------------------------
PLAYHEAD_CONSTANTS = {
    "FRAME_INTERVAL_RING": 9,
    "FRAME_INTERVAL_WARMUP": 5,
    "FRAME_INTERVAL_FALLBACK_MS": 16,
    "FRAME_INTERVAL_IGNORE_MS": 80,
    "FRAME_STEP_CAP_PERCENT": 125,
    "FRAME_STEP_CAP_MIN_MS": 8,
    "FRAME_STEP_CAP_MAX_MS": 50,
}


def parse_playhead(java_text):
    """解析当前播放头常量、方法语义、时钟重置以及加载时钟生命周期
    （同一播放头，上限扩展到 PLAYHEAD_MAX_MS = INTRO_MS + LOADING_MAX_MS）。"""
    out = {"errors": [], "constants": {}, "method_body": None,
           "follow": {}, "supported": False}
    for name, exp in PLAYHEAD_CONSTANTS.items():
        m = re.search(r"\b%s\s*=\s*(%s)[fFdDlL]?\s*;" % (
            re.escape(name), FLOAT_RE), java_text)
        if not m:
            out["errors"].append("missing constant %s" % name)
            continue
        out["constants"][name] = float(m.group(1))
        if abs(float(m.group(1)) - exp) > 1e-9:
            out["errors"].append("%s=%s != %s" % (name, m.group(1), exp))
    # 播放头上限从 INTRO_MS 移到 PLAYHEAD_MAX_MS。该
    # 常量在源码中由 INTRO_MS + LOADING_MAX_MS 推导。
    # 仅含步长上限但上限仍为 INTRO_MS 的旧源码在此仍被接受，使其
    # 历史播放头检查仍可通过；仅新增的加载 /
    # 串行检查对它失败。更早的源码（无步长上限）仍按“墙钟”处理。
    for name in ("INTRO_MS", "LOADING_MAX_MS"):
        m = re.search(r"\b%s\s*=\s*(%s)[fFdDlL]?\s*;" % (
            re.escape(name), FLOAT_RE), java_text)
        out["constants"][name] = float(m.group(1)) if m else None
    # PLAYHEAD_MAX_MS 声明为 INTRO_MS + LOADING_MAX_MS，因此直接求值
    # Java 表达式，而不是要求数字字面量。
    m_pm = re.search(r"\bPLAYHEAD_MAX_MS\s*=\s*([^;]+);", java_text)
    env_pm = {}
    if out["constants"].get("INTRO_MS") is not None:
        env_pm["INTRO_MS"] = out["constants"]["INTRO_MS"]
    if out["constants"].get("LOADING_MAX_MS") is not None:
        env_pm["LOADING_MAX_MS"] = out["constants"]["LOADING_MAX_MS"]
    ph_max = None
    if m_pm:
        try:
            ph_max = _eval_java_expr(m_pm.group(1), env_pm)
        except Exception:
            ph_max = None
    intro_v = out["constants"].get("INTRO_MS")
    load_max = out["constants"].get("LOADING_MAX_MS")
    clamp_mode = None
    if (m_pm and ph_max is not None and intro_v is not None
            and load_max is not None
            and abs(ph_max - (intro_v + load_max)) <= 1e-9):
        clamp_mode = "playhead_max"
    elif intro_v is not None and re.search(
            r"playheadMs\s*=\s*Math\.min\(\s*INTRO_MS\s*,\s*playheadMs\s*\+\s*step"
            r"\s*\)", _extract_method_body(java_text, "advancePlayhead") or ""):
        clamp_mode = "intro"  # 旧布局：带步长上限，限制到 INTRO_MS
    elif m_pm and ph_max is not None and intro_v is not None and load_max is not None:
        out["errors"].append(
            "PLAYHEAD_MAX_MS=%s != INTRO_MS(%s)+LOADING_MAX_MS(%s)" % (
                ph_max, intro_v, load_max))
    out["clamp_mode"] = clamp_mode
    out["playhead_max"] = {
        "INTRO_MS": intro_v, "LOADING_MAX_MS": load_max,
        "PLAYHEAD_MAX_MS": ph_max,
    }
    if clamp_mode == "playhead_max":
        out["constants"]["PLAYHEAD_MAX_MS"] = ph_max
    elif clamp_mode == "intro":
        out["constants"]["PLAYHEAD_MAX_MS"] = intro_v
    else:
        out["constants"]["PLAYHEAD_MAX_MS"] = None
    body = _extract_method_body(java_text, "advancePlayhead") or ""
    out["method_body"] = body
    clamp_name = ("PLAYHEAD_MAX_MS" if clamp_mode == "playhead_max"
                  else "INTRO_MS" if clamp_mode == "intro" else "?")
    out["signature"] = {
        "dt = now - lastFrameUptime": bool(re.search(
            r"long\s+dt\s*=\s*now\s*-\s*lastFrameUptime", body)),
        "first frame / resume only records lastFrameUptime": bool(
            re.search(r"lastFrameUptime\s*==\s*0L", body)
            and re.search(r"lastFrameUptime\s*=\s*now\s*;\s*return", body)),
        "nominal = recent median ring": bool(re.search(
            r"nominalFrameIntervalMs\s*\(\s*\)", body)),
        "cap = clamp(nominal*125%, 8, 50)": all(
            k in body for k in ("FRAME_STEP_CAP_PERCENT",
                                "FRAME_STEP_CAP_MIN_MS",
                                "FRAME_STEP_CAP_MAX_MS")),
        "step = min(dt, cap)": bool(re.search(
            r"step\s*=\s*Math\.min\(\s*dt\s*,\s*cap\s*\)", body)),
        "playheadMs += step (clamped to %s)" % clamp_name: bool(
            clamp_mode is not None and re.search(
                r"playheadMs\s*=\s*Math\.min\(\s*%s\s*,\s*playheadMs\s*\+\s*step\s*\)"
                % clamp_name, body)),
        "dt > 80 ms not remembered": bool(
            re.search(r"dt\s*<=\s*FRAME_INTERVAL_IGNORE_MS", body)
            and re.search(r"rememberFrameInterval\s*\(\s*dt\s*\)", body)),
    }
    out["method_ok"] = all(out["signature"].values())
    nom = _extract_method_body(java_text, "nominalFrameIntervalMs") or ""
    out["nominal_ok"] = bool(
        re.search(r"frameIntervalCount\s*<\s*FRAME_INTERVAL_WARMUP", nom)
        and re.search(r"return\s+FRAME_INTERVAL_FALLBACK_MS", nom)
        and re.search(r"frameIntervalSort\s*\[\s*frameIntervalCount\s*/\s*2\s*\]",
                      nom))
    reset_calls = len(re.findall(r"pausePlayhead\s*\(\s*\)", java_text))
    out["reset_ok"] = bool(
        reset_calls >= 4
        and re.search(r"private\s+void\s+pausePlayhead\s*\(\s*\)\s*\{"
                      r"[^}]*lastFrameUptime\s*=\s*0L[^}]*resetFrameIntervals",
                      java_text, re.S)
        and re.search(r"onAttachedToWindow[\s\S]{0,600}lastFrameUptime\s*=\s*0L",
                      java_text, re.S))
    out["reset_calls"] = reset_calls

    # 开屏/UI 生命周期必须跟随播放头，而不是墙钟时间。
    rem = _extract_method_body(java_text, "getRemainingIntroMs") or ""
    fin = _extract_method_body(java_text, "finishIntro") or ""
    dis = _extract_method_body(java_text, "dismiss") or ""
    when = _extract_method_body(java_text, "whenIntroComplete") or ""
    pause = _extract_method_body(java_text, "onHostPause") or ""
    detach = _extract_method_body(java_text, "onDetachedFromWindow") or ""
    vis = _extract_method_body(java_text, "onVisibilityChanged") or ""
    wvis = _extract_method_body(java_text, "onWindowVisibilityChanged") or ""
    resume = _extract_method_body(java_text, "onHostResume") or ""
    attach = _extract_method_body(java_text, "onAttachedToWindow") or ""
    start_loading = _extract_method_body(java_text, "startLoading") or ""
    needs_clock = _extract_method_body(java_text, "needsClock") or ""
    on_draw = _extract_method_body(java_text, "onDraw") or ""
    fade = _extract_method_body(java_text, "startFadeOut") or ""
    core_follow = {
        "getRemainingIntroMs uses playheadMs": ("playheadMs" in rem
                                                and "INTRO_MS" in rem),
        "finishIntro sets playheadMs = INTRO_MS": bool(re.search(
            r"playheadMs\s*=\s*INTRO_MS", fin)),
        "whenIntroComplete callbacks fire in finishIntro": bool(
            "introCallbacks" in when and "introCallbacks" in fin),
        "dismiss waits for finishIntro (pendingDismiss)": bool(
            "pendingDismiss" in dis and "finishIntro" in dis and "pendingDismiss" in fin),
        "onHostPause pauses playhead": "pausePlayhead" in pause,
        "detach/visibility pause playhead": all(
            "pausePlayhead" in x for x in (detach, vis, wvis)),
    }
    loading_follow = {
        # --- 加载时钟 / 生命周期 ---------------------------------
        "needsClock() = startRequested && (!introDone || loading)": bool(
            re.search(r"return\s+startRequested\s*&&\s*\(\s*!introDone\s*\|\|\s*"
                      r"loading\s*\)", needs_clock)),
        "resume/attach/visibility invalidate via needsClock()": all(
            "needsClock()" in x for x in (resume, attach, vis, wvis)),
        "startLoading: loading=true, loadingStart=max(playhead,INTRO), "
        "reset frame clock, invalidate": bool(
            start_loading
            and re.search(r"\bloading\s*=\s*true\s*;", start_loading)
            and re.search(r"loadingStartPlayheadMs\s*=\s*Math\.max\(\s*playheadMs"
                          r"\s*,\s*INTRO_MS\s*\)", start_loading)
            and re.search(r"lastFrameUptime\s*=\s*0L", start_loading)
            and re.search(r"resetFrameIntervals\s*\(\s*\)", start_loading)
            and re.search(r"\binvalidate\s*\(\s*\)", start_loading)),
        "onDraw advances playhead while !introDone || loading": bool(
            re.search(r"else\s+if\s*\(\s*!introDone\s*\|\|\s*loading\s*\)",
                      on_draw)),
        "onDraw draws loading state when introDone && loading with "
        "t = playheadMs - loadingStartPlayheadMs": bool(
            re.search(r"if\s*\(\s*introDone\s*&&\s*loading\s*\)\s*\{\s*"
                      r"drawLoading\(\s*canvas\s*,\s*playheadMs\s*-\s*"
                      r"loadingStartPlayheadMs\s*\)", on_draw)),
        "onDraw keeps spinning during loading/fade only while animating": bool(
            re.search(r"if\s*\(\s*loading\s*&&\s*introDone\s*\)\s*\{[^}]*"
                      r"if\s*\(\s*animating\s*\)\s*\{\s*"
                      r"postInvalidateOnAnimation\s*\(\s*\)", on_draw, re.S)),
        "fade starts when introDone (loading does not delay dismiss)": bool(
            re.search(r"if\s*\(\s*!startRequested\s*\|\|\s*introDone\s*\)\s*"
                      r"\{\s*startFadeOut\s*\(\s*\)", dis)),
        "spin continues through the 420 ms fade; gone stops onDraw": bool(
            re.search(r"if\s*\(\s*gone\s*\|\|\s*released", on_draw)
            and re.search(r"gone\s*=\s*true", fade)
            and re.search(r"setVisibility\(\s*GONE\s*\)", fade)
            and not re.search(r"\bloading\s*=\s*false\b", java_text)),
    }
    out["follow"] = dict(core_follow)
    out["follow"]["loading"] = loading_follow
    out["follow_core"] = core_follow
    out["follow_loading"] = loading_follow
    out["follow_ok"] = bool(all(core_follow.values()) and (
        all(loading_follow.values()) if out.get("clamp_mode") == "playhead_max"
        else True))
    out["supported"] = bool(not out["errors"] and out["method_ok"]
                            and out["nominal_ok"] and out["reset_ok"]
                            and out["follow_ok"]
                            and out.get("clamp_mode") is not None)
    return out


class PlayheadSim:
    """SplashView 平滑播放头的精确整数毫秒模型。"""

    def __init__(self, intro, consts):
        self.intro = int(intro)
        self.ring_n = int(consts["FRAME_INTERVAL_RING"])
        self.warmup = int(consts["FRAME_INTERVAL_WARMUP"])
        self.fallback = int(consts["FRAME_INTERVAL_FALLBACK_MS"])
        self.ignore = int(consts["FRAME_INTERVAL_IGNORE_MS"])
        self.pct = int(consts["FRAME_STEP_CAP_PERCENT"])
        self.cap_min = int(consts["FRAME_STEP_CAP_MIN_MS"])
        self.cap_max = int(consts["FRAME_STEP_CAP_MAX_MS"])
        self.ring = [0] * self.ring_n
        self.count = 0
        self.next = 0
        self.playhead = 0
        self.last = 0
        self.started = False
        self.done = False

    def pause(self):
        self.last = 0
        self.count = 0
        self.next = 0

    def nominal(self):
        if self.count < self.warmup:
            return self.fallback
        return sorted(self.ring[:self.count])[self.count // 2]

    def advance(self, now):
        if self.last == 0:
            self.last = now
            return 0, None, None
        dt = now - self.last
        self.last = now
        if dt <= 0:
            return 0, None, None
        nominal = self.nominal()
        cap = min(self.cap_max, max(self.cap_min, nominal * self.pct // 100))
        step = min(dt, cap)
        self.playhead = min(self.intro, self.playhead + step)
        if dt <= self.ignore:
            self.ring[self.next] = dt
            self.next = (self.next + 1) % self.ring_n
            if self.count < self.ring_n:
                self.count += 1
        return step, nominal, cap

    def draw(self, now):
        info = {"step": 0, "nominal": None, "cap": None, "dt": None}
        if not self.started:
            self.started = True
            self.playhead = 0
            self.last = now
            self.count = 0
            self.next = 0
            self.ring = [0] * self.ring_n
        elif not self.done:
            if self.last != 0:
                info["dt"] = now - self.last
            step, nominal, cap = self.advance(now)
            info.update(step=step, nominal=nominal, cap=cap)
        elapsed = min(self.intro, self.playhead)
        if elapsed >= self.intro:
            self.done = True
            self.playhead = self.intro
            self.last = 0
            self.count = 0
            self.next = 0
        return elapsed, info


def _int_grid(fps, phase_ms=0, end_ms=3000):
    ts = []
    k = 0
    while True:
        v = phase_ms + int(round(k * 1000.0 / fps))
        if v > end_ms:
            break
        ts.append(v)
        k += 1
    return ts


def _playhead_simulate(model, timestamps, mode, consts):
    """返回 [(wall, elapsed, info)]：墙钟旧模型 / 带步长上限的播放头。"""
    base = 10000  # Android uptimeMillis 永远不会为 0；保留 0L 作哨兵值
    intro = int(model.intro_ms)
    p = PlayheadSim(intro, consts)
    out = []
    t0 = timestamps[0]
    for now in timestamps:
        if mode == "new":
            el, info = p.draw(now + base)
        else:
            el = 0 if now == t0 else min(intro, now - t0)
            if now != t0 and now - t0 >= intro:
                el = intro
            info = {"step": el - (out[-1][1] if out else 0)}
        out.append((now, el, info))
    return out


def _inf_frame_delta(model, elapsed, prev):
    p = model.progress("infinity", elapsed)
    if p <= 0.0:
        a = model.zeros
    elif p >= 1.0:
        a = model.ones
    else:
        a = np.clip((p - model.order_eff) / model.feather, 0.0, 1.0).astype(
            np.float32)
    dn = model.layers["infinity"]["alpha"] * np.maximum(a - prev, 0.0)
    return a, dn


def _replay_playhead(model, timestamps, mode, consts):
    prev = np.zeros((ART, ART), dtype=np.float32)
    rows = []
    last = None
    for now, el, info in _playhead_simulate(model, timestamps, mode, consts):
        a, dn = _inf_frame_delta(model, el, prev)
        mass = float(dn.sum())
        row = {"wall": now, "elapsed": int(el), "mass": round(mass, 2),
               "blobs": 0, "adv": 0.0, "cross": 0.0}
        if mass > 0.5:
            cx = float((dn * model.xx).sum() / mass)
            cy = float((dn * model.yy).sum() / mass)
            if last is not None:
                row["adv"] = round(float(np.hypot(cx - last[0], cy - last[1])), 2)
            row["blobs"] = len(_blob_components(dn.astype(np.float32)))
            row["cross"] = round(float((dn * model.cross_disk).sum()), 2)
            last = (cx, cy)
        rows.append(row)
        prev = a
    return rows


def _summarize_drop(rows, intro):
    gaps = [rows[i]["wall"] - rows[i - 1]["wall"] for i in range(1, len(rows))]
    di = int(np.argmax(gaps)) + 1
    delayed = rows[di]
    prev = rows[di - 1]
    normal = [rows[j] for j in range(max(1, di - 4), min(len(rows), di + 5))
              if j != di and rows[j]["mass"] >= 20.0]
    adv_med = float(np.median([r["adv"] for r in normal])) if normal else 0.0
    mass_med = float(np.median([r["mass"] for r in normal])) if normal else 0.0
    finish = next((r["wall"] for r in rows if r["elapsed"] >= intro), None)
    return {
        "interval_ms": delayed["wall"] - prev["wall"],
        "step_ms": delayed["elapsed"] - prev["elapsed"],
        "delayed_mass": delayed["mass"],
        "mass_over_neighbour_median": round(delayed["mass"] / mass_med, 2)
        if mass_med else None,
        "delayed_adv": delayed["adv"],
        "neighbour_adv_median": round(adv_med, 2),
        "adv_ratio": round(delayed["adv"] / adv_med, 2) if adv_med else None,
        "delayed_blobs": delayed["blobs"],
        "delayed_cross": delayed["cross"],
        "finish_wall": finish,
        "multi_blob_frames": [r["wall"] for r in rows
                              if r["mass"] >= BLOB_FRAME_MIN_MASS
                              and r["blobs"] != 1],
    }


def playhead_report(model, java_text, fps_list):
    """重放平滑网格、掉帧、停顿、预热以及暂停/恢复。"""
    parsed = parse_playhead(java_text)
    cfg = model.cfg
    intro = int(model.intro_ms)
    out = {"supported": parsed["supported"], "parse": parsed,
           "smooth": {}, "drops": {}, "stall": {}, "warmup": {},
           "pause": {}, "remaining": {}}
    scenes = [
        ("60fps_drop_2vsync_433", 60, 433, 1),
        ("60fps_drop_3vsync_433", 60, 433, 2),
        ("60fps_drop_2vsync_500", 60, 500, 1),
        ("60fps_drop_3vsync_500", 60, 500, 2),
        ("120fps_drop_25ms_500", 120, 500, 2),
        ("120fps_drop_33ms_500", 120, 500, 3),
    ]
    if not parsed["supported"]:
        # 旧基线（无步长上限）：重放墙钟模型，以复现旧的掉帧跳变。
        consts = {k: int(v) for k, v in PLAYHEAD_CONSTANTS.items()}
        for name, fps, drop_at, skip in scenes:
            ts = _drop_timestamps(fps, drop_at, skip, intro + 100)
            rows = _replay_playhead(model, ts, "old", consts)
            out["drops"][name] = {
                "fps": fps, "old": _summarize_drop(rows, intro), "new": None}
        return out

    consts = {k: int(round(float(parsed["constants"].get(k, v))))
              for k, v in PLAYHEAD_CONSTANTS.items()}

    # (a) 平滑 60/120 网格，12 个整数毫秒相位：播放头 == 墙钟
    for fps in fps_list:
        frame = 1000.0 / fps
        phases = sorted(set(int(round(p))
                            for p in np.linspace(0.0, frame, 12, endpoint=False)))
        mismatches = []
        finish_walls = []
        for ph in phases:
            ts = _int_grid(fps, phase_ms=ph, end_ms=intro + 100)
            new = _playhead_simulate(model, ts, "new", consts)
            old = _playhead_simulate(model, ts, "old", consts)
            diffs = [(t, en, eo) for (t, en, _), (_, eo, _) in zip(new, old)
                     if en != eo]
            if diffs:
                mismatches.append({"phase": ph, "count": len(diffs),
                                   "first": diffs[:4]})
            fin = next((t for t, e, _ in new if e >= intro), None)
            finish_walls.append(fin)
        out["smooth"][str(fps)] = {
            "phases": phases, "frames_per_phase": len(ts),
            "mismatches": mismatches,
            "playhead_equals_wall_clock": len(mismatches) == 0,
            "finish_walls": finish_walls,
        }

    # (b) 掉帧场景：60fps 在 733/800 丢 2/3 个 vsync；120fps 25/33ms
    for name, fps, drop_at, skip in scenes:
        ts = _drop_timestamps(fps, drop_at, skip, intro + 100)
        res = {"fps": fps}
        for mode in ("old", "new"):
            rows = _replay_playhead(model, ts, mode, consts)
            res[mode] = _summarize_drop(rows, intro)
        old_fin = res["old"]["finish_wall"]
        new_fin = res["new"]["finish_wall"]
        res["finish_extension_ms"] = (new_fin - old_fin
                                      if old_fin and new_fin else None)
        res["swallowed_ms"] = (res["new"]["interval_ms"]
                               - res["new"]["step_ms"])
        out["drops"][name] = res

    # (c) 长时间停顿（动画中 >80 ms）：受上限约束，环形缓冲不变
    ts = [t for t in _int_grid(60, end_ms=intro + 100) if t <= 700 or t > 800]
    rows_new = _replay_playhead(model, ts, "new", consts)
    rows_old = _replay_playhead(model, ts, "old", consts)
    p = PlayheadSim(intro, consts)
    before = after = None
    for t in ts:
        if t == 700:
            before = {"ring": p.ring[:], "count": p.count,
                      "nominal": p.nominal()}
        el, info = p.draw(t + 10000)
        if t == 817:
            after = {"ring": p.ring[:], "count": p.count,
                     "nominal": p.nominal(), "step": info["step"],
                     "cap": info["cap"],
                     "dt": (t - 700)}
    out["stall"] = {
        "scene": "60fps, frames 717-800 skipped (700 -> 817 = 117 ms)",
        "new": _summarize_drop(rows_new, intro),
        "old": _summarize_drop(rows_old, intro),
        "ring_before": before, "ring_after": after,
        "ring_unchanged": bool(before and after
                               and before["ring"] == after["ring"]
                               and before["count"] == after["count"]
                               and before["nominal"] == after["nominal"]),
    }

    # (d) 预热：<5 个间隔 -> 16 ms 回退（上限 20 ms）对比后期掉帧
    warm = {}
    for fps, drop_at, skip in ((60, 34, 1), (120, 17, 2)):
        ts = _int_grid(fps, end_ms=intro + 100)
        early = _drop_timestamps(fps, drop_at, skip, intro + 100)
        late = _drop_timestamps(fps, 300, skip, intro + 100)
        e = _summarize_drop(_replay_playhead(model, early, "new", consts), intro)
        l = _summarize_drop(_replay_playhead(model, late, "new", consts), intro)
        warm[str(fps)] = {"early": e, "late": l}
    out["warmup"] = warm

    # (e) 暂停 / 恢复：暂停期间不前进，恢复后的第一帧
    # 只记录时间戳，之后的正常帧跟随 dt。
    p = PlayheadSim(intro, consts)
    log = []
    for t in _int_grid(60, end_ms=500):
        el, info = p.draw(t + 10000)
        log.append({"t": t, "elapsed": el, "step": info["step"],
                    "cap": info["cap"]})
    before_pause = log[-1]["elapsed"]
    p.pause()  # onHostPause() -> pausePlayhead()：暂停播放头
    paused_at = 500
    resume_at = 1517
    el, info = p.draw(resume_at + 10000)
    first_after = {"t": resume_at, "elapsed": el, "step": info["step"]}
    after_rows = []
    for t in _int_grid(60, phase_ms=17, end_ms=intro + 1200):
        if t > resume_at:
            el, info = p.draw(t + 10000)
            after_rows.append({"t": t, "elapsed": el, "step": info["step"],
                               "cap": info["cap"]})
            if el >= intro:
                break
    steps_match = all(
        after_rows[i]["elapsed"] - after_rows[i - 1]["elapsed"]
        == after_rows[i]["t"] - after_rows[i - 1]["t"]
        for i in range(1, len(after_rows)))
    finish = after_rows[-1]["t"] if after_rows and after_rows[-1]["elapsed"] >= intro else None
    out["pause"] = {
        "before_pause": before_pause,
        "paused_interval_ms": resume_at - paused_at,
        "first_draw_after_resume": first_after,
        "paused_did_not_advance": first_after["elapsed"] == before_pause,
        "after_resume_step_equals_dt": steps_match,
        "finish_wall": finish,
        "expected_finish_wall": intro + (resume_at - paused_at),
        "finish_extension_vs_unpaused": (finish - intro) if finish else None,
    }

    # (f) getRemainingIntroMs 跟随 playheadMs
    p = PlayheadSim(intro, consts)
    p.draw(10000)
    after_first = intro - p.playhead
    for t in _int_grid(60, end_ms=100):
        p.draw(t + 10000)
    after_100 = intro - p.playhead
    p.pause()
    paused_remain = intro - p.playhead
    out["remaining"] = {
        "before_start": intro, "after_first_draw": after_first,
        "after_100ms_wall": after_100,
        "paused_remain": paused_remain,
        "paused_remain_after_long_wall": intro - p.playhead,
    }
    return out


def _drop_timestamps(fps, drop_at, skip, end_ms):
    full = _int_grid(fps, end_ms=end_ms)
    idx = min(range(len(full)), key=lambda i: abs(full[i] - drop_at))
    return full[:idx] + full[idx + skip:]


# --------------------------------------------------------------------------
# 检查 / 判定
# --------------------------------------------------------------------------
# --------------------------------------------------------------------------
# 串行页面加载 + 加载态
# --------------------------------------------------------------------------
LOADING_CONSTANTS = {
    "LOADING_DISSOLVE_MS": 300.0,
    "LOADING_MOVE_MS": 480.0,
    "LOADING_SPIN_PERIOD_MS": 1500.0,
    "LOADING_INFINITY_SCALE": 0.92,
    "LOADING_MAX_MS": 60000.0,
}
LOADING_TIMES = [0, 150, 300, 450, 650, 900, 1300, 1700]
EXPECTED_PIVOT = (265.474009, 189.136529)
PIVOT_TOL = 0.05
FADE_MS_EXPECTED = 420.0


def _strip_comments(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def _block_from(text, pos):
    """花括号配平的 {...} 块，其左花括号是位置 >= pos 的首个 '{'。"""
    i = text.find("{", pos)
    if i < 0:
        return None, -1
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return text[i + 1:j], j
    return None, -1


def parse_serial(main_text):
    """对 MainActivity.java 的静态检查：首次页面加载是串行的（仅在
    开屏结束后），startLoading 先于 loadUrl，并且每条退出路径仍会
    关闭开屏。"""
    out = {"available": bool(main_text), "checks": {}, "detail": {},
           "errors": []}
    if not main_text:
        out["errors"].append("MainActivity.java missing")
        return out
    s = _strip_comments(main_text)
    bodies = {}
    for name in ("onCreate", "loadInitialPage", "schedulePrivacyPrompt",
                 "showPrivacyDialog", "scheduleSplashDismiss",
                 "onPageFinished", "onReceivedError", "onReceivedSslError",
                 "showErrorView"):
        bodies[name] = _extract_method_body(s, name) or ""
    missing = [k for k, v in bodies.items() if not v]
    if missing:
        out["errors"].append("methods not found: %s" % missing)
    oc = bodies["onCreate"]
    lip = bodies["loadInitialPage"]
    ck = out["checks"]
    dt = out["detail"]

    # --- onCreate：已同意隐私 + animateSplash -> 仅走 whenIntroComplete
    priv = oc.find("if (AppSettings.isPrivacyAgreed(this))")
    priv_block, priv_end = _block_from(oc, priv) if priv >= 0 else (None, -1)
    anim_true = anim_false = None
    if priv_block is not None:
        anim = priv_block.find("if (animateSplash)")
        if anim >= 0:
            anim_true, aend = _block_from(priv_block, anim)
            m_else = re.compile(r"\}\s*else\s*\{").search(priv_block, aend)
            if m_else:
                anim_false, _ = _block_from(priv_block, m_else.start())
    ck["privacy_agreed_waits_for_intro"] = bool(
        anim_true is not None
        and re.search(r"whenIntroComplete\s*\(\s*new\s+Runnable\s*\(\s*\)\s*\{"
                      r"\s*@Override\s+public\s+void\s+run\s*\(\s*\)\s*\{\s*"
                      r"loadInitialPage\s*\(\s*\)\s*;\s*\}\s*\}\s*\)", anim_true)
        and "loadUrl" not in anim_true)
    ck["animate_splash_false_loads_immediately"] = bool(
        anim_false is not None and "loadInitialPage();" in anim_false)
    ck["oncreate_no_loadUrl"] = ("loadUrl" not in oc)
    ck["oncreate_two_loadInitialPage_calls"] = (
        len(re.findall(r"\bloadInitialPage\s*\(\s*\)", oc)) == 2)
    # 早期 animateSplash 分支：start() / 关闭动画 -> GONE + splashGone
    early_true = early_false = None
    early = oc.find("if (animateSplash)")
    if early >= 0:
        early_true, eend = _block_from(oc, early)
        m_else = re.compile(r"\}\s*else\s*\{").search(oc, eend)
        if m_else:
            early_false, _ = _block_from(oc, m_else.start())
    ck["splash_start_when_enabled"] = bool(
        early_true is not None and "splashView.start();" in early_true)
    ck["splash_gone_when_disabled"] = bool(
        early_false is not None and "splashGone = true;" in early_false
        and "splashView.setVisibility(View.GONE);" in early_false
        and "loadUrl" not in early_false)
    rest = oc[priv_end + 1:] if priv_end >= 0 else ""
    ck["privacy_prompt_waits_for_intro"] = bool(
        "schedulePrivacyPrompt(animateSplash);" in rest
        and "schedulePrivacyPrompt(animateSplash);" not in (priv_block or ""))
    spp = bodies["schedulePrivacyPrompt"]
    ck["privacy_prompt_uses_whenIntroComplete"] = bool(
        re.search(r"if\s*\(\s*waitForIntro\s*&&\s*splashView\s*!=\s*null\s*\)\s*"
                  r"\{\s*splashView\.whenIntroComplete\(\s*privacyPromptRunnable"
                  r"\s*\)", spp)
        and "mainHandler.post(privacyPromptRunnable);" in spp)
    spd = bodies["showPrivacyDialog"]
    agree = spd.find("privacy_agree")
    agree_block, _ = _block_from(spd, agree) if agree >= 0 else (None, -1)
    disagree = spd.find("privacy_disagree")
    disagree_block, _ = _block_from(spd, disagree) if disagree >= 0 else (None, -1)
    ck["privacy_agree_loads_page"] = bool(
        agree_block is not None and "setPrivacyAgreed" in agree_block
        and "loadInitialPage();" in agree_block
        and len(re.findall(r"\bloadInitialPage\s*\(\s*\)", spd)) == 1
        and disagree_block is not None
        and "finishAndRemoveTask();" in disagree_block
        and "loadInitialPage" not in disagree_block)

    # --- loadInitialPage：startLoading 严格早于 loadUrl，12 s 兜底
    ck["loadInitialPage_guards_once"] = bool(
        re.search(r"if\s*\(\s*pageLoadStarted\s*\)\s*\{\s*return\s*;\s*\}", lip)
        and re.search(r"pageLoadStarted\s*=\s*true\s*;", lip))
    i_start = lip.find("splashView.startLoading();")
    i_load = lip.find("webView.loadUrl(lastUrl);")
    ck["startLoading_before_loadUrl"] = (
        i_start >= 0 and i_load >= 0 and i_start < i_load
        and re.search(r"if\s*\(\s*!splashGone\s*&&\s*splashView\s*!=\s*null\s*\)\s*"
                      r"\{\s*splashView\.startLoading\s*\(\s*\)\s*;\s*\}", lip)
        is not None)
    fb = re.search(r"mainHandler\.postDelayed\s*\(\s*new\s+Runnable\s*\(\s*\)\s*\{",
                   lip)
    fb_block, fb_end = _block_from(lip, fb.start()) if fb else (None, -1)
    ck["loadInitialPage_12s_fallback"] = bool(
        fb_block is not None and "scheduleSplashDismiss();" in fb_block
        and "12000L" in lip[fb_end:fb_end + 40])

    # --- 每条完成/错误/兜底路径仍会关闭开屏
    ssd = bodies["scheduleSplashDismiss"]
    ck["dismiss_paths"] = bool(
        "scheduleSplashDismiss();" in bodies["onPageFinished"]
        and "scheduleSplashDismiss();" in bodies["showErrorView"]
        and "showErrorView(" in bodies["onReceivedError"]
        and "showErrorView(" in bodies["onReceivedSslError"]
        and "splashView.dismiss(" in ssd
        and re.search(r"if\s*\(\s*splashGone\s*\|\|\s*splashDismissScheduled\s*\|\|\s*"
                      r"splashView\s*==\s*null\s*\)\s*\{\s*return\s*;\s*\}", ssd)
        is not None)
    def _calls(text):
        return [m.start() for m in re.finditer(r"\bloadInitialPage\s*\(\s*\)", text)
                if not re.search(r"\bvoid\s+$", text[max(0, m.start() - 8):m.start()])]

    all_calls = _calls(s)
    ck["all_loadInitialPage_calls_serial"] = (
        len(all_calls) == 3
        and len(_calls(spd)) == 1
        and len(_calls(oc)) == 2
        and len(_calls(lip)) == 0)
    dt["loadInitialPage_call_sites"] = (
        "onCreate x2 (whenIntroComplete runnable + animateSplash=false), "
        "showPrivacyDialog agree x1; total calls=%d" % len(all_calls))
    dt["onCreate_snippet"] = " ".join(oc.split())[:420]
    out["ok"] = bool(out["checks"]) and all(out["checks"].values())
    return out


def _javap_methods(text):
    """将 javap -p -c 输出拆分为 {method_name: 字节码行}。"""
    out = {}
    hdr = re.compile(
        r"^  (?:public|protected|private|static|final|synchronized|native)"
        r"[^\n]*?\b([A-Za-z_$][\w$]*)\s*\([^\n]*\);\s*\n    Code:\n", re.M)
    ms = list(hdr.finditer(text))
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        out[m.group(1)] = out.get(m.group(1), "") + text[m.end():end]
    return out


def serial_bytecode_report(ref=None):
    """对已构建 MainActivity 的字节码检查（build/classes；APK 的 dex
    与 build/dex 字节一致，classes 与当前工作区重新 javac 的结果字节一致
    -- 见 scratch/verify5/）。对于 --ref 基线，工作区构建不适用，因此该
    检查标记为不可用并判定失败（旧基线预期为 FAIL）。"""
    out = {"available": False, "ok": False, "checks": {}, "detail": {},
           "errors": []}
    if ref:
        out["errors"].append("--ref %s: bytecode check applies to the working "
                             "tree build only" % ref)
        return out
    classes = os.path.join(REPO, "build", "classes")
    top = os.path.join(classes, "cn", "net", "limitless", "MainActivity.class")
    javap = shutil.which("javap")
    if not os.path.exists(top) or not javap:
        out["errors"].append("build/classes/MainActivity.class or javap missing")
        return out
    out["available"] = True

    def dis(cls):
        return subprocess.check_output(
            [javap, "-p", "-c", "-classpath", classes,
             "cn.net.limitless." + cls]).decode("utf-8")

    try:
        main = _javap_methods(dis("MainActivity"))
        inner1 = _javap_methods(dis("MainActivity$1"))
        inner2 = _javap_methods(dis("MainActivity$2"))
        inner_dir = os.path.join(classes, "cn", "net", "limitless")
        callers = []
        for fn in sorted(os.listdir(inner_dir)):
            if fn.startswith("MainActivity$") and fn.endswith(".class"):
                txt = dis(fn[:-6])
                if "access$000" in txt:
                    callers.append(fn[:-6])
    except Exception as exc:  # pragma: no cover
        out["errors"].append("javap failed: %r" % (exc,))
        return out

    oc = main.get("onCreate", "")
    lip = main.get("loadInitialPage", "")
    ssd = main.get("scheduleSplashDismiss", "")
    ck = out["checks"]
    ck["onCreate_no_loadUrl"] = "loadUrl" not in oc
    ck["onCreate_whenIntroComplete_then_loadInitialPage"] = (
        "SplashView.whenIntroComplete" in oc
        and 'MainActivity$1."<init>"' in oc
        and oc.find('MainActivity$1."<init>"') < oc.find("SplashView.whenIntroComplete")
        and "loadInitialPage:()V" in oc
        and oc.find("SplashView.whenIntroComplete") < oc.find("loadInitialPage:()V"))
    ck["loadInitialPage_startLoading_before_loadUrl"] = (
        "SplashView.startLoading:()V" in lip
        and "ScrollAwareWebView.loadUrl" in lip
        and 0 <= lip.find("SplashView.startLoading:()V")
        < lip.find("ScrollAwareWebView.loadUrl"))
    ck["loadInitialPage_12s_fallback"] = (
        "12000l" in lip and "Handler.postDelayed" in lip
        and "splashGone" in lip and "splashView" in lip)
    # mainHandler.postDelayed 投递 MainActivity$2 -> access$600 -> dismiss
    ck["fallback_runnable_dismisses"] = (
        "access$600" in inner2.get("run", "")
        and "scheduleSplashDismiss:()V" in main.get("access$600", ""))
    ck["whenIntroComplete_runnable_loads_page"] = (
        "access$000" in inner1.get("run", "")
        and "loadInitialPage:()V" in main.get("access$000", ""))
    ck["privacy_agree_loads_page"] = (
        len(callers) == 2 and "MainActivity$1" in callers)
    ck["dismiss_uses_SplashView.dismiss"] = (
        "SplashView.dismiss" in ssd and "scheduleSplashDismiss" not in oc)
    out["detail"] = {
        "access$000_callers": callers,
        "onCreate_whenIntroComplete_offset": oc.find("SplashView.whenIntroComplete"),
        "onCreate_loadInitialPage_offset": oc.find("loadInitialPage:()V"),
        "loadInitialPage_startLoading_offset": lip.find("SplashView.startLoading:()V"),
        "loadInitialPage_loadUrl_offset": lip.find("ScrollAwareWebView.loadUrl"),
    }
    out["ok"] = bool(ck) and all(ck.values())
    return out


def parse_loading(java_text, main_text=None):
    """解析并静态验证 SplashView.java 中的加载态以及
    MainActivity.java 中的串行交接。兼容不支持加载态的旧源码：
    缺失的常量/方法只会被记录，绝不会抛出异常。"""
    out = {"present": False, "errors": [], "constants": {}, "checks": {},
           "detail": {}, "serial": parse_serial(main_text)}
    for name, exp in LOADING_CONSTANTS.items():
        m = re.search(r"\b%s\s*=\s*(%s)[fFdDlL]?\s*;" % (
            re.escape(name), FLOAT_RE), java_text)
        if not m:
            out["errors"].append("missing constant %s" % name)
            continue
        out["constants"][name] = float(m.group(1))
        if abs(float(m.group(1)) - exp) > 1e-9:
            out["errors"].append("%s=%s != %s" % (name, m.group(1), exp))
    bodies = {}
    for name in ("startLoading", "drawLoading", "computeInfinityPivot",
                 "needsClock", "smoothstep", "onDraw", "dismiss",
                 "startFadeOut", "advancePlayhead", "onHostResume",
                 "onAttachedToWindow", "onVisibilityChanged",
                 "onWindowVisibilityChanged"):
        bodies[name] = _extract_method_body(java_text, name) or ""
    out["methods_found"] = sorted(k for k, v in bodies.items() if v)
    ck = out["checks"]
    dt = out["detail"]

    # --- startLoading（开始加载） -----------------------------------------
    sl = bodies["startLoading"]
    ck["startLoading_guard"] = bool(
        re.search(r"if\s*\(\s*released\s*\|\|\s*gone\s*\|\|\s*loading\s*\|\|\s*"
                  r"!startRequested\s*\)\s*\{\s*return\s*;\s*\}", sl))
    ck["startLoading_sets_state"] = bool(
        re.search(r"\bloading\s*=\s*true\s*;", sl)
        and re.search(r"loadingStartPlayheadMs\s*=\s*Math\.max\(\s*playheadMs\s*,"
                      r"\s*INTRO_MS\s*\)", sl))
    ck["startLoading_resets_frame_clock"] = bool(
        re.search(r"lastFrameUptime\s*=\s*0L", sl)
        and re.search(r"resetFrameIntervals\s*\(\s*\)", sl)
        and re.search(r"invalidate\s*\(\s*\)", sl))

    # --- drawLoading：轻量单点阵图渲染器 --------------------------
    dl = bodies["drawLoading"]
    ck["drawLoading_t_clamped"] = bool(
        re.search(r"t\s*=\s*Math\.max\(\s*0L\s*,\s*Math\.min\(\s*LOADING_MAX_MS\s*,"
                  r"\s*t\s*\)\s*\)", dl))
    ck["drawLoading_dissolve_formula"] = bool(
        re.search(r"Math\.min\(\s*1f\s*,\s*t\s*/\s*\(float\)\s*LOADING_DISSOLVE_MS"
                  r"\s*\)", dl)
        and re.search(r"keep\s*=\s*1f\s*-\s*smoothstep\(\s*dissolve\s*\)", dl)
        and re.search(r"Math\.round\(\s*255f\s*\*\s*keep\s*\)", dl)
        and "bitmapPaint.setAlpha(alpha)" in dl
        and "bitmapPaint.setAlpha(255)" in dl)
    ck["drawLoading_single_infinity_draw"] = (
        len(re.findall(r"canvas\.drawBitmap\(\s*infinityBitmap", dl)) == 1)
    ck["drawLoading_dissolve_layers_once"] = all(
        len(re.findall(r"canvas\.drawBitmap\(\s*%sBitmap" % n, dl)) == 1
        for n in ("doodle", "word", "swash"))
    ck["drawLoading_no_heavy_ops"] = (
        not any(k in dl for k in ("saveLayer", "ColorMatrix",
                                  "infinityOrderBitmap", "drawInfinity",
                                  "drawDoodle", "drawWord", "drawSwash",
                                  "new ")))
    # 全类结构不变量（3 个 reveal saveLayer，1 个 ColorMatrix）
    ck["class_saveLayer_count_unchanged"] = (
        len(re.findall(r"canvas\.saveLayer\s*\(", java_text)) == 3
        and "canvas.saveLayer" not in dl)
    ck["class_ColorMatrix_only_in_drawInfinity"] = (
        len(re.findall(r"new ColorMatrixColorFilter", java_text)) == 2 - 1
        and "ColorMatrix" not in dl)
    ck["class_three_infinity_draws"] = (
        len(re.findall(r"canvas\.drawBitmap\(infinityBitmap", java_text)) == 3)
    # 加载渲染公式：移动 / 居中 / 缩放 / 旋转 / 变换顺序
    ck["drawLoading_move_formula"] = bool(
        re.search(r"move\s*=\s*smoothstep\(\s*Math\.min\(\s*1f\s*,\s*t\s*/\s*"
                  r"\(float\)\s*LOADING_MOVE_MS\s*\)\s*\)", dl)
        and re.search(r"fromX\s*=\s*originX\s*\+\s*infinityPivotX\s*\*\s*scale", dl)
        and re.search(r"fromY\s*=\s*originY\s*\+\s*infinityPivotY\s*\*\s*scale", dl)
        and re.search(r"cx\s*=\s*fromX\s*\+\s*\(\s*width\s*\*\s*0\.5f\s*-\s*fromX"
                      r"\s*\)\s*\*\s*move", dl)
        and re.search(r"cy\s*=\s*fromY\s*\+\s*\(\s*height\s*\*\s*0\.5f\s*-\s*fromY"
                      r"\s*\)\s*\*\s*move", dl))
    ck["drawLoading_spin_formula"] = bool(
        re.search(r"spinScale\s*=\s*scale\s*\*\s*\(\s*1f\s*\+\s*\(\s*"
                  r"LOADING_INFINITY_SCALE\s*-\s*1f\s*\)\s*\*\s*move\s*\)", dl)
        and re.search(r"angle\s*=\s*360f\s*\*\s*\(\s*\(\s*t\s*%\s*"
                      r"LOADING_SPIN_PERIOD_MS\s*\)\s*/\s*\(float\)\s*"
                      r"LOADING_SPIN_PERIOD_MS\s*\)", dl))
    order_ok = bool(
        re.search(r"canvas\.translate\(\s*cx\s*,\s*cy\s*\)\s*;\s*"
                  r"canvas\.rotate\(\s*angle\s*\)\s*;\s*"
                  r"canvas\.scale\(\s*spinScale\s*,\s*spinScale\s*\)\s*;\s*"
                  r"canvas\.translate\(\s*-infinityPivotX\s*,\s*-infinityPivotY\s*\)"
                  r"\s*;\s*canvas\.drawBitmap\(\s*infinityBitmap", dl))
    ck["drawLoading_transform_order"] = order_ok
    ck["smoothstep_helper"] = bool(
        re.search(r"t\s*=\s*Math\.max\(\s*0f\s*,\s*Math\.min\(\s*1f\s*,\s*t\s*\)"
                  r"\s*\)", bodies["smoothstep"])
        and re.search(r"t\s*\*\s*t\s*\*\s*\(\s*3f\s*-\s*2f\s*\*\s*t\s*\)",
                      bodies["smoothstep"]))
    # t=0 时：keep=1, alpha=255, move=0, angle=0, spinScale=scale, cx/cy 位于
    # logo 支点 -> 与开屏末帧完全一致（四层全部完整）
    ck["drawLoading_t0_identity"] = bool(
        ck["drawLoading_dissolve_formula"] and ck["drawLoading_move_formula"]
        and ck["drawLoading_spin_formula"] and ck["drawLoading_transform_order"]
        and re.search(r"progress\s*>=\s*1f\s*\|\|", java_text)
        and len(re.findall(r"canvas\.drawBitmap\(infinityBitmap", java_text)) == 3)

    # --- computeInfinityPivot：动态 alpha 加权质心 --------------
    cp = bodies["computeInfinityPivot"]
    ck["pivot_alpha_weighted_centroid"] = bool(
        "getPixels(" in cp
        and re.search(r"alpha\s*=\s*\(\s*pixels\[\s*row\s*\+\s*x\s*\]\s*>>>\s*24"
                      r"\s*\)\s*&\s*0xFF", cp)
        and "sum += alpha;" in cp
        and re.search(r"sx\s*\+=\s*\(double\)\s*alpha\s*\*\s*\(\s*x\s*\+\s*0\.5\s*\)",
                      cp)
        and re.search(r"sy\s*\+=\s*\(double\)\s*alpha\s*\*\s*\(\s*y\s*\+\s*0\.5\s*\)",
                      cp)
        and re.search(r"infinityPivotX\s*=\s*\(float\)\s*\(\s*sx\s*/\s*sum\s*\)", cp)
        and re.search(r"infinityPivotY\s*=\s*\(float\)\s*\(\s*sy\s*/\s*sum\s*\)", cp))
    m_ctor = re.search(r"public\s+SplashView\s*\(\s*Context\s+context\s*,"
                       r"\s*AttributeSet\s+attrs\s*,\s*int\s+defStyleAttr\s*\)\s*\{",
                       java_text)
    ctor = _block_from(java_text, m_ctor.start())[0] if m_ctor else ""
    ck["pivot_computed_from_asset_in_ctor"] = bool(
        ctor and "computeInfinityPivot();" in ctor
        and ctor.find("infinityBitmap = BitmapFactory.decodeResource") >= 0
        and ctor.find("infinityBitmap = BitmapFactory.decodeResource")
        < ctor.find("computeInfinityPivot();"))
    ck["pivot_not_hardcoded"] = not re.search(
        r"infinityPivot[XY]\s*=\s*(?:2\d\d|\d+\.\d+)[fF]?\s*;", java_text)
    # --- 生命周期：needsClock、onDraw、淡出、gone ---------------------------
    ck["needsClock"] = bool(
        re.search(r"return\s+startRequested\s*&&\s*\(\s*!introDone\s*\|\|\s*loading"
                  r"\s*\)", bodies["needsClock"]))
    ck["needsClock_used_for_resume_attach_visibility"] = all(
        "needsClock()" in bodies[n] for n in (
            "onHostResume", "onAttachedToWindow", "onVisibilityChanged",
            "onWindowVisibilityChanged"))
    od = bodies["onDraw"]
    ck["onDraw_advances_while_loading"] = bool(
        re.search(r"else\s+if\s*\(\s*!introDone\s*\|\|\s*loading\s*\)", od))
    ck["onDraw_draws_loading_with_t"] = bool(
        re.search(r"if\s*\(\s*introDone\s*&&\s*loading\s*\)\s*\{\s*drawLoading\("
                  r"\s*canvas\s*,\s*playheadMs\s*-\s*loadingStartPlayheadMs\s*\)", od))
    ck["onDraw_keeps_spinning_while_animating"] = bool(
        re.search(r"if\s*\(\s*loading\s*&&\s*introDone\s*\)\s*\{[^}]*"
                  r"if\s*\(\s*animating\s*\)\s*\{\s*postInvalidateOnAnimation"
                  r"\s*\(\s*\)", od, re.S))
    ck["fade_not_delayed_by_loading"] = bool(
        re.search(r"if\s*\(\s*!startRequested\s*\|\|\s*introDone\s*\)\s*\{\s*"
                  r"startFadeOut\s*\(\s*\)", bodies["dismiss"]))
    ck["fade_420ms"] = bool(re.search(r"FADE_MS\s*=\s*(%s)L?\s*;" % FLOAT_RE,
                                      java_text)
                            and abs(_java_number(java_text, "FADE_MS")
                                    - FADE_MS_EXPECTED) < 1e-9)
    ck["spin_continues_during_fade_stops_after_gone"] = bool(
        re.search(r"if\s*\(\s*gone\s*\|\|\s*released", od)
        and re.search(r"gone\s*=\s*true\s*;", bodies["startFadeOut"])
        and re.search(r"setVisibility\(\s*GONE\s*\)", bodies["startFadeOut"])
        and not re.search(r"\bloading\s*=\s*false\b", java_text))
    ck["pause_hides_freeze_clock"] = bool(
        "pausePlayhead" in bodies["onVisibilityChanged"]
        and "pausePlayhead" in bodies["onWindowVisibilityChanged"]
        and "pausePlayhead" in _extract_method_body(java_text, "onHostPause"))

    # --- 面向预览的预期（在 preview_check 中与预览校验）
    out["present"] = bool(
        not out["errors"] and all(k in out["constants"] for k in LOADING_CONSTANTS)
        and bodies["startLoading"] and bodies["drawLoading"]
        and bodies["computeInfinityPivot"])
    out["ok"] = bool(ck) and all(ck.values()) and out["present"]
    out["serial_ok"] = bool(out["serial"].get("ok"))
    return out


def compute_asset_pivot(layers):
    """无穷符号素材的独立 alpha 加权质心（像素中心 +0.5 约定，
    与 Java 循环的算术完全一致）。"""
    a = layers["infinity"]["rgba"][..., 3].astype(np.float64)
    xs = np.arange(ART, dtype=np.float64)[None, :] + 0.5
    ys = np.arange(ART, dtype=np.float64)[:, None] + 0.5
    total = float(a.sum())
    if total <= 0.0:
        return (ART / 2.0, ART / 2.0)
    return (float((a * xs).sum() / total), float((a * ys).sum() / total))


def smoothstep01(t):
    t = max(0.0, min(1.0, float(t)))
    return t * t * (3.0 - 2.0 * t)


def render_loading_model(model, t, pivot, art_px=512, canvas=(512, 512)):
    """按 Java 公式渲染加载态：溶解
    doodle/word/swash，将无穷符号滑向视图中心，缩小到
    LOADING_INFINITY_SCALE，绕素材支点以 360 度 / 1500 ms 顺时针旋转。
    只绘制一次无穷符号位图，不使用显现图层。"""
    w, h = canvas
    tt = max(0.0, min(LOADING_CONSTANTS["LOADING_MAX_MS"], float(t)))
    ox = (w - art_px) / 2.0
    oy = (h - art_px) / 2.0
    scale = art_px / float(ART)
    img = np.empty((h, w, 3), dtype=np.float32)
    img[:] = np.array(BG, dtype=np.float32)
    keep = 1.0 - smoothstep01(tt / LOADING_CONSTANTS["LOADING_DISSOLVE_MS"])
    if keep > 0.004:
        for key in ("doodle", "word", "swash"):
            rgba = np.dstack([
                model.layers[key]["rgb"],
                model.layers[key]["alpha"] * 255.0]).astype(np.uint8)
            tile = Image.fromarray(rgba, "RGBA").resize((art_px, art_px),
                                                        Image.LANCZOS)
            arr = np.asarray(tile, dtype=np.float32)
            a = (arr[..., 3] / 255.0) * keep
            rgb = arr[..., :3]
            x0 = int(round(ox))
            y0 = int(round(oy))
            reg = img[y0:y0 + art_px, x0:x0 + art_px]
            reg[:] = reg * (1.0 - a[..., None]) + rgb * a[..., None]
    move = smoothstep01(tt / LOADING_CONSTANTS["LOADING_MOVE_MS"])
    px, py = pivot
    from_x = ox + px * scale
    from_y = oy + py * scale
    cx = from_x + (w * 0.5 - from_x) * move
    cy = from_y + (h * 0.5 - from_y) * move
    spin_scale = scale * (1.0 + (LOADING_CONSTANTS["LOADING_INFINITY_SCALE"]
                                  - 1.0) * move)
    angle = 360.0 * ((tt % LOADING_CONSTANTS["LOADING_SPIN_PERIOD_MS"])
                     / LOADING_CONSTANTS["LOADING_SPIN_PERIOD_MS"])
    inf_px = max(1, int(round(ART * spin_scale)))
    actual_scale = inf_px / float(ART)
    inf_rgba = np.dstack([
        model.layers["infinity"]["rgb"],
        model.layers["infinity"]["alpha"] * 255.0]).astype(np.uint8)
    if move == 0.0 and angle == 0.0:
        # t = 0：恒等变换（不旋转 / 不缩放）；art_px = 512 时
        # 图层原样放置，与开屏末帧完全一致。
        inf = Image.fromarray(inf_rgba, "RGBA").resize((art_px, art_px),
                                                       Image.LANCZOS)
        arr = np.asarray(inf, dtype=np.float32)
        a = arr[..., 3:4] / 255.0
        rgb = arr[..., :3]
        left = int(round(ox))
        top = int(round(oy))
        inf_px = art_px
    else:
        inf = Image.fromarray(inf_rgba, "RGBA").resize((inf_px, inf_px),
                                                       Image.LANCZOS)
        inf_rot = inf.rotate(-angle, resample=Image.BICUBIC,
                             center=(px * actual_scale, py * actual_scale))
        arr = np.asarray(inf_rot, dtype=np.float32)
        a = arr[..., 3:4] / 255.0
        rgb = arr[..., :3]
        left = int(round(cx - px * actual_scale))
        top = int(round(cy - py * actual_scale))
    sx0, sy0 = max(0, left), max(0, top)
    sx1, sy1 = min(w, left + inf_px), min(h, top + inf_px)
    if sx1 > sx0 and sy1 > sy0:
        sub_a = a[sy0 - top:sy1 - top, sx0 - left:sx1 - left]
        sub_rgb = rgb[sy0 - top:sy1 - top, sx0 - left:sx1 - left]
        reg = img[sy0:sy1, sx0:sx1]
        reg[:] = reg * (1.0 - sub_a) + sub_rgb * sub_a
    return np.clip(np.rint(img), 0, 255).astype(np.uint8)


class LoadingClockSim:
    """SplashView 加载时钟的整数毫秒模型：同一播放头，带 1.25 倍
    步长上限，并限制到 PLAYHEAD_MAX_MS；startLoading 重置帧间隔环形缓冲，
    加载态的首次绘制只记录其时间戳。"""

    def __init__(self, intro, consts):
        self.intro = int(intro)
        self.ring_n = int(consts["FRAME_INTERVAL_RING"])
        self.warmup = int(consts["FRAME_INTERVAL_WARMUP"])
        self.fallback = int(consts["FRAME_INTERVAL_FALLBACK_MS"])
        self.ignore = int(consts["FRAME_INTERVAL_IGNORE_MS"])
        self.pct = int(consts["FRAME_STEP_CAP_PERCENT"])
        self.cap_min = int(consts["FRAME_STEP_CAP_MIN_MS"])
        self.cap_max = int(consts["FRAME_STEP_CAP_MAX_MS"])
        self.loading_max = int(LOADING_CONSTANTS["LOADING_MAX_MS"])
        self.max_ms = self.intro + self.loading_max
        self.ring = [0] * self.ring_n
        self.count = 0
        self.next = 0
        self.playhead = self.intro
        self.loading_start = self.intro
        self.last = 0
        self.intro_done = True
        self.loading = False

    def reset_ring(self):
        self.ring = [0] * self.ring_n
        self.count = 0
        self.next = 0

    def nominal(self):
        if self.count < self.warmup:
            return self.fallback
        return sorted(self.ring[:self.count])[self.count // 2]

    def start_loading(self):
        self.loading = True
        self.loading_start = max(self.playhead, self.intro)
        self.last = 0
        self.reset_ring()

    def pause(self):
        self.last = 0
        self.reset_ring()

    def advance(self, now):
        if self.last == 0:
            self.last = now
            return {"step": 0, "dt": None, "nominal": None, "cap": None}
        dt = now - self.last
        self.last = now
        if dt <= 0:
            return {"step": 0, "dt": dt, "nominal": None, "cap": None}
        nominal = self.nominal()
        cap = min(self.cap_max, max(self.cap_min, nominal * self.pct // 100))
        step = min(dt, cap)
        self.playhead = min(self.max_ms, self.playhead + step)
        if dt <= self.ignore:
            self.ring[self.next] = dt
            self.next = (self.next + 1) % self.ring_n
            if self.count < self.ring_n:
                self.count += 1
        return {"step": step, "dt": dt, "nominal": nominal, "cap": cap}

    def draw(self, now):
        info = self.advance(now)
        info["t"] = self.playhead - self.loading_start if self.loading else None
        info["playhead"] = self.playhead
        info["loading"] = self.loading
        return info


def compute_asset_pivot_from_model(model):
    """解码后无穷图层的 alpha 加权质心（alpha 为 0..1）。"""
    a = model.layers["infinity"]["alpha"].astype(np.float64)
    xs = np.arange(ART, dtype=np.float64)[None, :] + 0.5
    ys = np.arange(ART, dtype=np.float64)[:, None] + 0.5
    total = float(a.sum())
    if total <= 0.0:
        return (ART / 2.0, ART / 2.0)
    return (float((a * xs).sum() / total), float((a * ys).sum() / total))


def loading_report(model, java_text, main_text, fps_list, pivot=None):
    """加载态时钟：平滑 60/120 网格、掉帧、预热、
    暂停/恢复、淡出期间继续旋转/gone 后停止，以及串行 开屏->加载->淡出
    时间轴。独立于 SplashView 的 Java 执行（整数毫秒模型）。"""
    parsed = parse_playhead(java_text)
    loading = parse_loading(java_text, main_text)
    intro = int(model.intro_ms)
    consts = {k: int(round(v)) for k, v in PLAYHEAD_CONSTANTS.items()}
    pivot = tuple(pivot) if pivot is not None else compute_asset_pivot_from_model(model)
    out = {"supported": bool(parsed["supported"] and loading["present"]),
           "pivot": [pivot[0], pivot[1]],
           "smooth": {}, "drops": {}, "warmup": {}, "pause": {}, "fade": {},
           "timeline": {}, "rotation": {}, "t0": {}, "center": {},
           "angles": {}}
    if not out["supported"]:
        return out
    period = LOADING_CONSTANTS["LOADING_SPIN_PERIOD_MS"]
    deg_per_ms = 360.0 / period
    out["rotation"] = {
        "period_ms": period,
        "deg_per_60fps_frame": round(deg_per_ms * 1000.0 / 60.0, 3),
        "deg_per_120fps_frame": round(deg_per_ms * 1000.0 / 120.0, 3),
        "wall_deg_50ms": round(deg_per_ms * 50.0, 3),
    }
    # 分镜时刻的解析旋转角度（对 t 线性，1500 ms 一圈）
    out["angles"] = {str(t): round(360.0 * ((t % period) / period), 3)
                     for t in LOADING_TIMES}

    # (0) t = 0 连续性：加载帧必须等于开屏末帧
    t0_frame = render_loading_model(model, 0, pivot).astype(np.int16)
    intro_last = model.render(model.intro_ms).astype(np.int16)
    d0 = np.abs(t0_frame - intro_last)
    out["t0"] = {"max_abs_diff": int(d0.max()),
                 "mean_abs_diff": round(float(d0.mean()), 6),
                 "pixels_diff_gt0": int((d0 > 0).any(axis=2).sum())}

    # (0b) 滑移结束（t >= 480 ms）后，无穷符号质心位于
    # 视图中心。在渲染帧上测量（相对
    # 纸色背景的 L1 距离），512x512 视图：期望中心 (256, 256)。
    center_rows = []
    for t in (650, 900, 1300, 1700):
        fr = render_loading_model(model, t, pivot).astype(np.float64)
        wgt = np.abs(fr - np.array(BG, dtype=np.float64)).sum(axis=2)
        total = float(wgt.sum())
        if total > 0.0:
            yy, xx = np.mgrid[0:ART, 0:ART]
            cx = float((wgt * xx).sum() / total)
            cy = float((wgt * yy).sum() / total)
            center_rows.append({"t": t, "cx": round(cx, 3), "cy": round(cy, 3),
                                "dx": round(cx - ART / 2.0, 3),
                                "dy": round(cy - ART / 2.0, 3)})
    out["center"] = {"expected": [ART / 2.0, ART / 2.0], "rows": center_rows}

    # (a) 平滑网格：从首次加载绘制起，加载时钟 == 墙钟
    for fps in fps_list:
        frame = 1000.0 / fps
        phases = sorted(set(int(round(p))
                            for p in np.linspace(0.0, frame, 12, endpoint=False)))
        mismatches = []
        first_t_zero = []
        for ph in phases:
            ts = _int_grid(fps, phase_ms=ph, end_ms=1500)
            sim = LoadingClockSim(intro, consts)
            sim.start_loading()
            t0 = ts[0]
            wall = []
            for now in ts:
                info = sim.draw(now + 10000)
                wall.append(now - t0)
                if info["t"] != now - t0:
                    mismatches.append({"phase": ph, "wall": now - t0,
                                       "t": info["t"]})
            first_t_zero.append(sim.playhead - sim.loading_start)
        out["smooth"][str(fps)] = {
            "phases": phases, "mismatches": mismatches[:8],
            "mismatch_count": len(mismatches),
            "loading_equals_wall_clock": len(mismatches) == 0,
            "rotation_steps_deg": sorted(set(
                round(deg_per_ms * dt, 3) for dt in
                {int(round(k * frame)) - int(round((k - 1) * frame))
                 for k in range(1, 12)})),
        }

    # (b) 加载期间掉帧：预热后（跳过 50 ms）以及
    # 预热期间（前 5 个间隔）
    scenes = [
        ("60fps_drop_3vsync_loading", 60, 2500, 2),
        ("120fps_drop_4vsync_loading", 120, 2500, 3),
        ("120fps_drop_25ms_loading", 120, 2500, 2),
        ("60fps_drop_3vsync_warmup", 60, 50, 2),
    ]
    for name, fps, drop_at, skip in scenes:
        full = _int_grid(fps, end_ms=4000)
        sim = LoadingClockSim(intro, consts)
        sim.start_loading()
        rows = []
        skipped = 0
        for now in full:
            if skipped < skip and now >= drop_at:
                skipped += 1
                continue  # 跳过这个 vsync 帧
            info = sim.draw(now + 10000)
            rows.append({"wall": now, "t": info["t"], "step": info["step"],
                         "dt": info["dt"], "cap": info["cap"],
                         "nominal": info["nominal"]})
        # 定位延迟帧：最大的 dt
        di = max(range(len(rows)), key=lambda i: rows[i]["dt"] or 0)
        delayed = rows[di]
        normal = [r for r in rows[max(0, di - 4):di + 5]
                  if r is not delayed and r["step"] > 0]
        med_step = float(np.median([r["step"] for r in normal])) if normal else None
        del_step = delayed["step"]
        old_step = delayed["dt"]
        out["drops"][name] = {
            "fps": fps, "interval_ms": delayed["dt"],
            "step_ms": del_step, "cap_ms": delayed["cap"],
            "nominal_ms": delayed["nominal"],
            "neighbour_step_median_ms": med_step,
            "step_ratio_vs_median": (round(del_step / med_step, 4)
                                     if med_step else None),
            "rotation_deg": round(deg_per_ms * del_step, 3),
            "rotation_wall_deg": round(deg_per_ms * old_step, 3),
            "rotation_ratio_vs_median": (
                round((deg_per_ms * del_step)
                      / (deg_per_ms * med_step), 4) if med_step else None),
            "old_wall_step_ms": old_step,
            "old_wall_rotation_deg": round(deg_per_ms * old_step, 3),
            "old_wall_ratio_vs_median": (
                round(old_step / med_step, 4) if med_step else None),
            "t_at_delayed": delayed["t"], "t_before": rows[di - 1]["t"],
        }

    # (c) 预热：startLoading 后的最初几个间隔中，16 ms 回退 -> 上限 20 ms
    # （环形缓冲已重置），预热完成后中位 17 -> 上限 21
    sim = LoadingClockSim(intro, consts)
    sim.start_loading()
    ts = _int_grid(60, end_ms=2600)
    rows = []
    for now in ts:
        info = sim.draw(now + 10000)
        rows.append({"wall": now, "dt": info["dt"], "step": info["step"],
                     "cap": info["cap"], "nominal": info["nominal"]})
    caps = [(r["dt"], r["cap"], r["nominal"]) for r in rows if r["step"] > 0]
    out["warmup"] = {"first_intervals": caps[:9]}
    # 预热窗口内的早期掉帧（<5 个间隔 -> 16 ms 回退
    # => 上限 20 ms）：60fps 在 50 ms 掉帧，120fps 在 25 ms 掉帧。120fps
    # 早期情形为 20 ms = 8.33 ms 帧间隔的 2.4 倍（已记录边界：仅出现在
    # 最初 5 个间隔内，此时首批墨迹刚勉强可见）。
    for fps, drop_at, skip in ((60, 50, 2), (120, 25, 2)):
        full = _int_grid(fps, end_ms=4000)
        sim = LoadingClockSim(intro, consts)
        sim.start_loading()
        srows = []
        skipped = 0
        for now in full:
            if skipped < skip and now >= drop_at:
                skipped += 1
                continue
            info = sim.draw(now + 10000)
            srows.append({"wall": now, "t": info["t"], "step": info["step"],
                          "dt": info["dt"], "cap": info["cap"],
                          "nominal": info["nominal"]})
        di = max(range(len(srows)), key=lambda i: srows[i]["dt"] or 0)
        d = srows[di]
        neigh = [r for r in srows[max(0, di - 4):di + 5]
                 if r is not d and r["step"] > 0]
        med = float(np.median([r["step"] for r in neigh])) if neigh else None
        out["warmup"]["drop_%dfps_early" % fps] = {
            "drop_at_wall": drop_at, "interval_ms": d["dt"],
            "step_ms": d["step"], "cap_ms": d["cap"],
            "nominal_ms": d["nominal"],
            "rotation_deg": round(deg_per_ms * d["step"], 3),
            "rotation_wall_deg": round(deg_per_ms * d["dt"], 3),
            "neighbour_median_ms": med,
            "ratio_vs_median": (round(d["step"] / med, 4) if med else None),
        }

    # (d) 暂停/恢复：暂停期间旋转冻结；恢复后的第一帧
    # 只记录时间戳；之后 t 跟随 dt；t == 墙钟 + 暂停偏移
    sim = LoadingClockSim(intro, consts)
    sim.start_loading()
    log = []
    for now in _int_grid(60, end_ms=500):
        info = sim.draw(now + 10000)
        log.append({"wall": now, "t": info["t"], "step": info["step"]})
    before = log[-1]
    sim.pause()
    t_before_pause = before["t"]
    resume_wall = 1517
    first = sim.draw(resume_wall + 10000)
    after = []
    for now in _int_grid(60, phase_ms=17, end_ms=1700):
        if now > resume_wall:
            info = sim.draw(now + 10000)
            after.append({"wall": now, "t": info["t"], "step": info["step"]})
    steps_ok = all(
        after[i]["t"] - after[i - 1]["t"]
        == after[i]["wall"] - after[i - 1]["wall"]
        for i in range(1, len(after)))
    out["pause"] = {
        "t_before_pause": t_before_pause,
        "resume_wall": resume_wall,
        "first_after_resume_t": first["t"],
        "frozen_during_pause": first["t"] == t_before_pause,
        "after_resume_step_equals_dt": steps_ok,
        "pause_lag_ms": (after[0]["wall"] - before["wall"]
                         - (after[0]["t"] - t_before_pause)) if after else None,
        "rotation_frozen_deg": round(deg_per_ms * (first["t"] - t_before_pause), 6),
    }

    # (e) 淡出：加载旋转在 420 ms 淡出期间继续转动，
    # 视图 gone 后停止（gone -> onDraw 直接返回，不再出帧）
    fade_ms = FADE_MS_EXPECTED
    sim = LoadingClockSim(intro, consts)
    sim.start_loading()
    fade_start_wall = 4000
    t_fade_start = None
    last_fade_frame = None
    for now in _int_grid(60, end_ms=fade_start_wall + 1000):
        if now >= fade_start_wall + fade_ms:
            break  # 淡出结束：gone = true，onDraw 返回，不再绘制帧
        info = sim.draw(now + 10000)
        if now <= fade_start_wall:
            t_fade_start = info["t"]
            if now == fade_start_wall:
                last_fade_frame = {"wall": now, "t": info["t"]}
            continue
        last_fade_frame = {"wall": now, "t": info["t"]}
    out["fade"] = {
        "fade_ms": fade_ms,
        "t_at_fade_start": t_fade_start,
        "last_fade_frame": last_fade_frame,
        "spin_continues_ms": (last_fade_frame["t"] - t_fade_start
                              if last_fade_frame and t_fade_start is not None
                              else None),
        "spin_deg_during_fade": round(deg_per_ms * (
            last_fade_frame["t"] - t_fade_start), 2)
        if last_fade_frame and t_fade_start is not None else None,
        "frames_after_gone": 0,
    }

    # (f) 串行时间轴：开屏（不加载）-> whenIntroComplete ->
    # startLoading+loadUrl -> 页面完成 -> 淡出 420 ms -> gone。页面加载
    # 从首个达到 INTRO_MS 的开屏帧开始；加载时钟
    # 从下一个实际绘制帧开始（t=0，画面与开屏末帧
    # 相同），末尾淡出为 420 ms 墙钟时间。
    grid = _int_grid(60, end_ms=4000)
    ph = PlayheadSim(intro, consts)
    intro_rows = []
    finish_wall = None
    for now in grid:
        el, info = ph.draw(now + 10000)
        intro_rows.append({"wall": now, "elapsed": el, "step": info["step"]})
        if el >= intro:
            finish_wall = now
            break
    load_start_wall = finish_wall
    loading_grid = [t for t in _int_grid(60, end_ms=6000)
                    if t > load_start_wall]
    first_loading_draw = loading_grid[0]
    page_done_wall = load_start_wall + 1000  # 示例：页面在 1 s 后完成
    fade_done_wall = page_done_wall + fade_ms
    out["timeline"] = {
        "intro_ms": intro,
        "intro_finish_wall": finish_wall,
        "load_events_during_intro": 0,
        "load_start_wall": load_start_wall,
        "startLoading_wall": load_start_wall,
        "first_loading_draw_wall": first_loading_draw,
        "first_loading_draw_t": 0,
        "t0_gap_ms": first_loading_draw - finish_wall,
        "example_page_load_ms": 1000,
        "page_done_wall": page_done_wall,
        "fade_done_wall": fade_done_wall,
        "total_visible_wall_ms": fade_done_wall,
        "formula": "intro_finish(%d) + page_load(example 1000) + fade(420)"
                   % intro,
        "fallback_12s_before_loading_max": 12000 < LOADING_CONSTANTS["LOADING_MAX_MS"],
    }
    return out


# --------------------------------------------------------------------------
# 检查 / 判定
# --------------------------------------------------------------------------
def evaluate(meta):
    checks = []

    def add(ck, name, ok, detail):
        checks.append({"id": ck, "name": name,
                       "ok": bool(ok) if ok is not None else None,
                       "detail": detail})

    def _f(v, nd=1):
        if v is None:
            return "-"
        return ("%%.%df" % nd) % float(v) if isinstance(v, (int, float)) else str(v)

    m60 = meta["fps"]["60"]
    m120 = meta["fps"]["120"]
    oc = meta["order"]
    th = THRESHOLDS
    curves = meta["curves"]
    inf_curve = curves["infinity"]
    jc = meta["java_config"]

    # --- 顺序图契约（资源未变：同一 PNG） -----------
    oc_ok = (oc["bins"]["cv"] is not None
             and oc["bins"]["cv"] <= th["order_bin_cv"]
             and oc["bins"]["bins_below_40pct"] == 0)
    add("order_uniform", "order map: ink mass per 1% order is uniform", oc_ok,
        "bin cv=%s max/mean=%s bins<40%%=%d" % (
            oc["bins"]["cv"], oc["bins"]["max_over_mean"],
            oc["bins"]["bins_below_40pct"]))
    add("order_zero", "order map: no ink pinned at order=0",
        oc["mass_order_zero_frac"] <= th["order_zero_mass_frac"],
        "mass(order=0)=%s px (%.2f%%)" % (
            oc["mass_order_zero"], 100 * oc["mass_order_zero_frac"]))
    add("order_tail", "order map: no ink whose soft ramp is cut at progress=1",
        oc["mass_tail_clipped_frac"] <= th["order_tail_clip_mass_frac"],
        "mass(scale*order+feather>1)=%s px (%.2f%%)" % (
            oc["mass_tail_clipped"], 100 * oc["mass_tail_clipped_frac"]))
    add("tail_p1",
        "infinity mask formula at progress=1 is fully opaque (no pop when the "
        "full-bitmap branch takes over)",
        oc.get("formula_mask_full_at_p1") is True,
        "min mask at p=1 = %.6f (scale=%s, feather=%s)" % (
            oc.get("formula_mask_min_at_p1", float("nan")),
            oc.get("order_scale"), meta["java_config"]["feather"]))
    add("order_halo", "order map: no ink adjacent to an order=0 non-ink pixel",
        oc["halo_zero_ring_pixels"] == 0,
        "pixels=%d ink mass=%.1f" % (oc["halo_zero_ring_pixels"],
                                     oc["halo_zero_ring_ink_mass"]))
    add("order_contract",
        "order map contract: 512x512 opaque, B=0, 16-bit R/G",
        oc["raw"]["shape"] == [512, 512, 4] and oc["raw"]["alpha_all_255"]
        and oc["raw"]["blue_all_zero"] and oc["raw"]["high_precision_16bit"],
        "shape=%s alpha255=%s B=0=%s 16bit=%s" % (
            oc["raw"]["shape"], oc["raw"]["alpha_all_255"],
            oc["raw"]["blue_all_zero"], oc["raw"]["high_precision_16bit"]))
    cr = oc["crossing"]
    add("crossing_predraw",
        "order map: crossing disc (r<=17px) pre-drawn by the start dab is "
        "<= %.0f px (order<=%.2f)" % (th["cross_predraw_max"],
                                     CROSS_PREDRAW_ORDER),
        cr["pre_drawn_mass"] <= th["cross_predraw_max"],
        "disc ink mass=%s; pre-drawn(order<=%.2f)=%s px (%.1f%%); return pass "
        "(order>0.30)=%s px; disc order %.3f..%.3f" % (
            cr["ink_mass"], CROSS_PREDRAW_ORDER, cr["pre_drawn_mass"],
            100 * (cr["pre_drawn_frac"] or 0),
            cr["return_pass_mass_order_gt_0p30"], cr["order_min"],
            cr["order_max"]))
    ne = oc["ne_gap"]
    add("ne_gap",
        "order map: NE-arm late gap (order>%.2f in x250-290,y150-210) <= %.0f py"
        % (NE_GAP_ORDER, th["ne_gap_max"]),
        ne["late_mass"] <= th["ne_gap_max"],
        "late mass=%s px (box ink %s px)" % (ne["late_mass"], ne["ink_mass"]))
    sc = oc["start_cap"]
    add("start_ne_arm",
        "order map: start cap (order<=0.05, %s px) centroid on the NE arm "
        "(x265-295, y150-180)" % _f(sc["mass"], 0),
        sc["on_ne_arm"] is True,
        "centroid=%s (expected NE arm ~(277,168))" % (sc["centroid"],))

    # --- 逐层曲线（无穷层使用温和缓动） --------------
    em = meta["easing"]
    inf_cm = em["layers"]["infinity"]
    add("easing_infinity",
        "infinity curve is the gentle ease p=0.6t+0.4(3t^2-2t^3): "
        "endpoint slope 0.6, peak 1.2, monotone, p(0)=0, p(1)=1",
        inf_curve == "balanced"
        and abs(inf_cm["max_slope"] - 1.2) <= 0.01
        and abs(inf_cm["slope_start"] - 0.6) <= 0.01
        and abs(inf_cm["slope_end"] - 0.6) <= 0.01
        and inf_cm["monotone"]
        and abs(inf_cm.get("p0", 0.0)) <= 1e-9
        and abs(inf_cm.get("p1", 0.0) - 1.0) <= 1e-9,
        "curve=%s max_slope=%s slope_start=%s slope_end=%s monotone=%s" % (
            inf_curve, inf_cm["max_slope"], inf_cm["slope_start"],
            inf_cm["slope_end"], inf_cm["monotone"]))
    add("curve_integrals",
        "curve integral invariants: velocity integral = 1 (== p(1)-p(0)), "
        "progress mean/integral = 0.5",
        abs(inf_cm.get("integral_v", 0.0) - 1.0) <= 1e-3
        and abs(inf_cm.get("integral_p", 0.0) - 0.5) <= 1e-3
        and abs(inf_cm.get("mean_p", 0.0) - 0.5) <= 1e-3,
        "integral_v=%s, integral_p=%s, mean_p=%s (note: integral of p(t) dt "
        "is 0.5; only the velocity integral is 1)" % (
            inf_cm.get("integral_v"), inf_cm.get("integral_p"),
            inf_cm.get("mean_p")))
    others_ok = all(
        curves[k] == "linear" and abs(em["layers"][k]["max_slope"] - 1.0) <= 0.01
        and abs(em["layers"][k]["slope_start"] - 1.0) <= 0.01
        for k in ("doodle", "word", "swash"))
    add("easing_others", "doodle/word/swash progress curves are linear",
        others_ok,
        str({k: {"curve": curves[k], "max_slope": em["layers"][k]["max_slope"],
                 "slope_start": em["layers"][k]["slope_start"]}
             for k in ("doodle", "word", "swash")}))
    add("fade_at_peak",
        "soft-edge fade at the fastest point >= %.2f frames @60fps and >= "
        "%.2f @120fps (F*duration/peak_slope; target 1.5 / 3.0)" % (
            th["fade_frames_60_min"], th["fade_frames_120_min"]),
        em["fade_frames_60"] >= th["fade_frames_60_min"]
        and em["fade_frames_120"] >= th["fade_frames_120_min"]
        and abs(em["fade_ms"] - 25.0) <= 1.0,
        "fade=%.2f ms = %.2f frames @60 / %.2f frames @120 (F=%.3f, D=%.0f, "
        "peak_slope=%.2f)" % (
            em["fade_ms"], em["fade_frames_60"], em["fade_frames_120"],
            jc["feather"], jc["duration"]["infinity"],
            inf_cm["max_slope"]))

    # --- 各 fps 连续性 / 柔度 / 热点 ---------------------------
    for fps_key, m in (("60", m60), ("120", m120)):
        fps_val = int(fps_key)
        inf = m["layers"]["infinity"]
        cont = m["continuity"]
        bl = cont["blobs"]
        adv = cont["advance"]
        st = adv.get("steady", {})
        crs = adv.get("crossing", {})
        crun = cont["crossing_run"]
        main_run = crun.get("main") or {}
        ease = cont["ease"]
        inf_peak = cont["peak"]
        inf_mean = ease.get("mean") or 0.0
        roi = m.get("roi_peaks", {})

        add("multi_blob_" + fps_key,
            "infinity %s fps: every frame with new-ink mass >= %.0f px has "
            "EXACTLY ONE connected blob (dn>%.2f, component >= %.0f px)" % (
                fps_key, BLOB_FRAME_MIN_MASS, BLOB_DN_THR, BLOB_MIN_MASS),
            bl["all_single"],
            "checked=%d frames; multi-blob frames=%s; zero-component frames=%s"
            % (bl["checked_frames"],
               [(x["t"], x["mass"], x["components"],
                 [[b["mass"], b["x"], b["y"]] for b in x["blobs"]])
                for x in bl["multi_frames"]], bl["zero_component_frames"]))

        add("advance_steady_" + fps_key,
            "infinity %s fps: centroid advance is smooth (steady max/median "
            "<= %.2f, local ratio <= %.2f) and bounded (crossing window max "
            "<= %.1f px/frame)" % (
                fps_key, th["advance_max_over_median"],
                th["advance_local_max"],
                th["advance_abs_max_60"] if fps_key == "60"
                else th["advance_abs_max_120"]),
            st.get("max_local_ratio") is not None
            and st["max_local_ratio"] <= th["advance_local_max"]
            and st["max_over_median"] <= th["advance_max_over_median"]
            and crs.get("max") is not None
            and crs["max"] <= (th["advance_abs_max_60"] if fps_key == "60"
                               else th["advance_abs_max_120"])
            and crs.get("max_over_min", 99) <= th["advance_cross_max_over_min"],
            "steady n=%d min=%.2f max=%.2f median=%.2f max/median=%.2f; "
            "max local ratio=%.2f @%s ms; crossing %.0f-%.0f ms range %s px, "
            "max/min=%s" % (
                st.get("n", 0), st.get("min", 0), st.get("max", 0),
                st.get("median", 0), st.get("max_over_median", 0),
                st.get("max_local_ratio", 0), st.get("max_local_t"),
                adv["crossing_window"][0], adv["crossing_window"][1],
                adv.get("crossing_range"), crs.get("max_over_min")))

        min_frames = (th["cross_run_min_frames_60"] if fps_key == "60"
                      else th["cross_run_min_frames_120"])
        win_start = (th["cross_run_start_60"] if fps_key == "60"
                     else th["cross_run_start_120"])
        win_end = (th["cross_run_end_60"] if fps_key == "60"
                   else th["cross_run_end_120"])
        share_max = (th["cross_run_peak_share_max_60"] if fps_key == "60"
                     else th["cross_run_peak_share_max_120"])
        run_ok = bool(
            main_run
            and win_start[0] <= main_run["start_t"] <= win_start[1]
            and win_end[0] <= main_run["end_t"] <= win_end[1]
            and main_run["frames"] >= min_frames
            and main_run["peak_share"] is not None
            and main_run["peak_share"] <= share_max
            and crun["pre_window_mass"] <= th["cross_pre_window_max"])
        add("crossing_run_" + fps_key,
            "infinity %s fps: crossing disc (r<=17px) is inked on the return "
            "pass in a continuous run around 480-550 ms (>=%d frames, peak "
            "frame <=%.2f of run, pre-crossing mass <=%.0f)" % (
                fps_key, min_frames, share_max,
                th["cross_pre_window_max"]),
            run_ok,
            "main run: frames=%s %s-%s ms total=%s peak=%s share=%s "
            "per-frame=%s; pre-crossing mass=%s px; all runs=%s" % (
                main_run.get("frames"), main_run.get("start_t"),
                main_run.get("end_t"), main_run.get("total"),
                main_run.get("peak"), main_run.get("peak_share"),
                crun.get("main_per_frame", crun.get("series_780_900")),
                crun["pre_window_mass"],
                [[x["start_t"], x["end_t"], x["frames"], x["total"]]
                 for x in crun["runs"]]))

        peak_cap = (th["inf_peak_max_60"] if fps_key == "60"
                    else th["inf_peak_max_120"])
        add("inf_peak_" + fps_key,
            "infinity %s fps: per-frame peak <= %.0f px and within %.0f%% of "
            "the analytic M/(1-F) * peak_slope * frame/D" % (
                fps_key, peak_cap, 100 * th["peak_expected_tol"]),
            inf_peak is not None and inf_peak <= peak_cap
            and ease["peak_over_expected"] is not None
            and abs(ease["peak_over_expected"] - 1.0)
            <= th["peak_expected_tol"],
            "peak=%s px @%s ms; expected=%s; ratio=%s" % (
                inf_peak, cont["peak_t"], ease["expected_peak"],
                ease["peak_over_expected"]))
        add("inf_peak_over_mean_" + fps_key,
            "infinity %s fps: peak / whole-stroke mean <= %.2f (no hotspot; "
            "is a smooth single peak)" % (
                fps_key, th["inf_peak_over_mean_max"]),
            inf_mean > 0 and inf_peak / inf_mean <= th["inf_peak_over_mean_max"],
            "peak=%s mean=%s ratio=%.3f" % (
                _f(inf_peak, 1), _f(inf_mean, 1),
                inf_peak / inf_mean if inf_mean else 0))
        add("inf_unimodal_" + fps_key,
            "infinity %s fps: per-frame new ink is single-peaked (monotone up "
            "to the peak, monotone down after)" % fps_key,
            ease["unimodal_up"] and ease["unimodal_down"],
            "up=%s down=%s; first6=%s; peak=%s@%s; last6=%s" % (
                ease["unimodal_up"], ease["unimodal_down"],
                ease["first6"], inf_peak, cont["peak_t"], ease["last6"]))
        lmax = ease["local_max_ratio"]
        lmin = ease["local_min_ratio"]
        add("inf_local_smooth_" + fps_key,
            "infinity %s fps: no local bump/dip (frames >=25%% of peak; local "
            "median ratio in [%.2f, %.2f])" % (
                fps_key, th["local_outlier_lo"], th["local_outlier_hi"]),
            lmax is not None and lmin is not None
            and lmax <= th["local_outlier_hi"]
            and lmin >= th["local_outlier_lo"],
            "max ratio=%s @%s ms; min ratio=%s @%s ms; top=%s; bottom=%s"
            % (lmax, ease["local_max_t"], lmin, ease["local_min_t"],
               ease["local_top"], ease["local_bottom"]))
        fade_min = ease.get("fade_frames_min")
        add("fade_per_frame_" + fps_key,
            "infinity %s fps: every frame's local fade = F*D/v(t) is >= %.2f "
            "frames @60fps equivalent" % (fps_key,
                                          th["fade_frames_60_min"]),
            fade_min is not None
            and fade_min >= (th["fade_frames_60_min"] if fps_key == "60"
                             else th["fade_frames_120_min"]),
            "min fade=%s frames @%s ms (%.2f ms, v=%s); analytic peak=%s" % (
                fade_min, ease.get("fade_frames_min_t"),
                ease.get("fade_ms_min") or 0, ease.get("fade_v_min"),
                em["fade_frames_120"] if fps_key == "120"
                else em["fade_frames_60"]))
        add("inf_ease_in_" + fps_key,
            "infinity %s fps: ease-in starts small (first active frame <= "
            "%.0f px) and rises over the first 6 frames" % (
                fps_key, th["first_active_max_mass"]),
            ease["first_active_mass"] is not None
            and ease["first_active_mass"] <= th["first_active_max_mass"]
            and ease["first_increasing"],
            "first active t=%s ms mass=%s px; first6=%s" % (
                cont["first_active_t"], ease["first_active_mass"],
                ease["first6"]))
        add("inf_ease_out_" + fps_key,
            "infinity %s fps: ease-out fades to nearly zero (last active <= "
            "%.0f px, last 6 decreasing, last active within %.0f ms of window "
            "end) - no dead tail" % (
                fps_key, th["last_active_max_mass"], th["tail_gap_max_ms"]),
            ease["last_active_mass"] is not None
            and ease["last_active_mass"] <= th["last_active_max_mass"]
            and ease["last_decreasing"]
            and ease["trailing_ms_after_last_active"]
            <= th["tail_gap_max_ms"],
            "last active t=%s ms mass=%s px; last6=%s; trailing gap=%s ms"
            % (cont["last_active_t"], ease["last_active_mass"],
               ease["last6"], ease["trailing_ms_after_last_active"]))

        # 区域峰值：任何 ROI 都不得成为热点
        if roi:
            over_peak = max(v["peak"] / inf_peak for v in roi.values())
            over_mean = max(v["peak"] / inf_mean for v in roi.values())
            spread = max(v["peak"] for v in roi.values()) / min(
                v["peak"] for v in roi.values())
            add("region_peaks_" + fps_key,
                "infinity %s fps: every ROI peak <= %.2f x infinity peak and "
                "<= %.2f x mean, and ROIs within %.0f%% of each other (no "
                "right-bottom / SE-arm / orange-circle hotspot)" % (
                    fps_key, th["roi_over_peak_max"],
                    th["roi_over_mean_max"], 100 * (th["roi_spread_max"] - 1)),
                over_peak <= th["roi_over_peak_max"]
                and over_mean <= th["roi_over_mean_max"]
                and spread <= th["roi_spread_max"],
                "; ".join("%s %s@%s" % (k, _f(v["peak"], 1), _f(v["t"], 1))
                          for k, v in roi.items())
                + " (max/mean=%.3f, max/min=%.3f)" % (over_mean, spread))

        # 全片总峰值 / 无热点
        tot = m["total"]
        total_cap = (th["total_peak_max_60"] if fps_key == "60"
                     else th["total_peak_max_120"])
        total_ok = (tot.get("max") is not None and tot["max"] <= total_cap)
        add("total_peak_" + fps_key,
            "whole film %s fps: total per-frame new-ink peak <= %.0f px "
            "(current 60fps: 870.0@500; previous speed: 435.0@800)" % (
                fps_key, total_cap),
            total_ok,
            "total peak=%s px @%s ms; per-layer peaks: %s" % (
                _f(tot.get("max"), 1), _f(tot.get("max_t"), 1),
                "; ".join("%s %s@%s" % (
                    k, _f(m["layers"][k].get("max"), 1),
                    _f(m["layers"][k].get("max_t"), 1))
                    for k in ("infinity", "word", "swash", "doodle"))))

        # 擦除类图层峰值：60fps 全部低于无穷层；120fps 手写词完成
        # 帧是已知残余（已有记录），<= 1.30x 无穷峰值。
        parts = []
        wipe_ok = True
        for layer in ("word", "swash", "doodle"):
            mx = m["layers"][layer].get("max") or 0.0
            limit = inf_peak * (th["wipe_below_inf_peak"]
                                if (fps_key == "60" or layer != "word")
                                else 1.30)
            parts.append("%s %s@%s (%.2fx, limit %.2fx)" % (
                layer, _f(mx, 1), _f(m["layers"][layer].get("max_t"), 1),
                mx / inf_peak if inf_peak else 0,
                limit / inf_peak if inf_peak else 0))
            wipe_ok = wipe_ok and mx < limit
        add("wipe_below_inf_peak_" + fps_key,
            "word/swash/doodle per-frame peaks stay below the infinity peak "
            "at %s fps%s" % (
                fps_key,
                "" if fps_key == "60" else
                " (word completion-frame residual allowed up to 1.30x, see docs)"),
            wipe_ok, "infinity peak=%s px; %s" % (_f(inf_peak, 1), "; ".join(parts)))

        # 全片空隙 / 头部 / 尾部
        gap_max_ms = th["gap_max_frames_60"] * 1000.0 / 60.0
        add("total_gap_" + fps_key,
            "whole intro %s fps: no dead run > %.1f ms inside the ink span" % (
                fps_key, gap_max_ms),
            tot.get("longest_dead_run_ms") is not None
            and tot["longest_dead_run_ms"] <= gap_max_ms + 0.5,
            "longest dead run=%s ms; gaps=%s" % (
                tot.get("longest_dead_run_ms"), tot.get("dead_runs")))
        add("total_head_tail_" + fps_key,
            "whole intro %s fps: head dead <= %.0f ms and tail dead <= %.0f ms"
            % (fps_key, th["head_dead_ms"], th["tail_dead_ms"]),
            tot.get("head_dead_ms") is not None
            and tot["head_dead_ms"] <= th["head_dead_ms"]
            and tot["tail_dead_ms"] <= th["tail_dead_ms"],
            "head=%s ms (first ink t=%s) tail=%s ms (last ink t=%s)" % (
                tot.get("head_dead_ms"), tot.get("first_ink_t"),
                tot.get("tail_dead_ms"), tot.get("last_ink_t")))

    # --- 末端安全映射：实际值与反事实 scale=1 对比 --------------
    if abs(float(meta.get("formula", {}).get("order_scale", 1.0)) - 1.0) > 1e-6:
        parts = []
        ok = True
        for fps_key, m in (("60", m60), ("120", m120)):
            sw = m.get("infinity_phase_sweep", {})
            a = sw.get("actual", {})
            cf = sw.get("counterfactual_k1", {})
            if not a or not cf:
                ok = False
                continue
            a_max = a["completion_over_interior_mean"][1]
            cf_min = cf["completion_over_interior_mean"][0]
            cf_max = cf["completion_over_interior_mean"][1]
            ok = ok and (a_max < cf_min) and (
                a_max <= th["tail_frame_max_over_mean"])
            parts.append("%sfps actual %s..%s x mean vs unmapped %s..%s x mean"
                         % (fps_key, a["completion_over_interior_mean"][0],
                            a["completion_over_interior_mean"][1], cf_min,
                            cf_max))
        add("tail_mapping",
            "tail-safe order mapping keeps the last frame small (actual < "
            "unmapped scale=1)", ok, "; ".join(parts))
    else:
        add("tail_p1_no_order_scale",
            "orderScale=1.0: p=1 full-bitmap branch equals the formula "
            "(no un-faded tail band when the ramp is not cut)",
            oc.get("formula_mask_full_at_p1") is True,
            "min mask at p=1 = %.6f" % oc.get("formula_mask_min_at_p1",
                                              float("nan")))

    overlaps = m60["total"]["layer_overlaps"]
    lo, hi = th["layer_overlap_ms"]
    add("layer_overlap", "all layer hand-overs overlap %.0f-%.0f ms" % (lo, hi),
        all(lo <= o["overlap_ms"] <= hi for o in overlaps),
        str([(o["from"] + "->" + o["to"], o["overlap_ms"]) for o in overlaps]))
    add("intro_slack", "intro ends within one 60fps frame of the last layer",
        abs(m60["total"]["intro_slack_ms"] or 0) <= 16.7,
        "intro slack=%s ms" % m60["total"]["intro_slack_ms"])

    # --- 平滑播放头 / 步长上限 ---------------------------------------
    ph = meta.get("playhead", {})
    par = ph.get("parse", {})
    expect_consts = {k: float(v) for k, v in PLAYHEAD_CONSTANTS.items()}
    got_consts = par.get("constants") or {}
    core_consts = {k: got_consts.get(k) for k in PLAYHEAD_CONSTANTS}
    ph_max = (got_consts.get("PLAYHEAD_MAX_MS") or 0.0)
    clamp_mode = par.get("clamp_mode")
    expected_ph_max = (float(jc["intro_ms"])
                       + float(LOADING_CONSTANTS["LOADING_MAX_MS"]))
    clamp_ok = (
        (clamp_mode == "playhead_max"
         and abs(ph_max - expected_ph_max) <= 1e-9)
        or (clamp_mode == "intro"
            and abs(ph_max - float(jc["intro_ms"])) <= 1e-9))
    add("playhead_constants",
        "playhead constants match: ring=9, warmup=5, fallback=16ms, "
        "ignore=80ms, cap=125%% clamped to 8..50ms; clamp PLAYHEAD_MAX_MS="
        "INTRO_MS+LOADING_MAX_MS=%.0f (INTRO_MS %.0f)" % (
            expected_ph_max, float(jc["intro_ms"])),
        not par.get("errors") and core_consts == expect_consts
        and clamp_ok,
        "constants=%s clamp_mode=%s expected_max=%.0f errors=%s" % (
            got_consts, clamp_mode, expected_ph_max, par.get("errors")))
    add("playhead_method",
        "advancePlayhead: dt=now-lastFrameUptime; first/resume frame only "
        "records timestamp; nominal median (warmup fallback); "
        "cap=clamp(nominal*125%,8,50); step=min(dt,cap); playhead clamp = "
        "PLAYHEAD_MAX_MS (loading continues past INTRO_MS); dt>80ms not "
        "remembered",
        bool(par.get("method_ok") and par.get("nominal_ok")
             and par.get("reset_ok")),
        "signature=%s nominal_ok=%s reset_ok=%s (pausePlayhead calls=%s)" % (
            par.get("signature"), par.get("nominal_ok"), par.get("reset_ok"),
            par.get("reset_calls")))
    add("playhead_lifecycle",
        "intro lifecycle follows playheadMs: getRemainingIntroMs, "
        "finishIntro, whenIntroComplete callbacks, dismiss/pendingDismiss, "
        "pause/hide/detach reset lastFrameUptime + interval ring; loading: "
        "needsClock=startRequested&&(!introDone||loading), onDraw advances and "
        "keeps invalidating while introDone&&loading, startLoading resets the "
        "frame clock, fade starts immediately when introDone, gone stops onDraw",
        bool(par.get("follow_ok")),
        "follow=%s" % (par.get("follow"),))
    add("matrix_reuse",
        "orderMatrix float[20] reused every frame (no per-frame float[] "
        "allocation; ColorMatrixColorFilter still per frame)",
        meta.get("formula", {}).get("matrix_reuse") is True,
        "matrix_reuse=%s matrix_source=%s" % (
            meta.get("formula", {}).get("matrix_reuse"),
            meta.get("formula", {}).get("matrix", {}).get("matrix_source")))

    smooth = ph.get("smooth", {})
    smooth_ok = bool(
        smooth and all(
            smooth.get(k, {}).get("playhead_equals_wall_clock") is True
            for k in ("60", "120")))
    add("playhead_smooth_grid",
        "smooth 60/120fps grids (12 phases each, integer ms): playhead == "
        "wall clock on every frame; frame grid identical to the old model",
        smooth_ok,
        "; ".join("%s fps: phases=%s frames/phase=%s mismatches=%s" % (
            k, len(smooth.get(k, {}).get("phases", [])),
            smooth.get(k, {}).get("frames_per_phase"),
            smooth.get(k, {}).get("mismatches"))
            for k in ("60", "120")))

    drops = ph.get("drops", {})
    for name in ("60fps_drop_2vsync_433", "60fps_drop_3vsync_433",
                 "60fps_drop_2vsync_500", "60fps_drop_3vsync_500",
                 "120fps_drop_25ms_500", "120fps_drop_33ms_500"):
        d = drops.get(name, {})
        old = d.get("old") or {}
        new = d.get("new")
        fps = d.get("fps", 60)
        cap_max = 21 if fps == 60 else 10
        ok = bool(
            new
            and new["step_ms"] <= cap_max
            and new["step_ms"] < new["interval_ms"]
            and new["mass_over_neighbour_median"] is not None
            and new["mass_over_neighbour_median"] <= th["drop_mass_ratio_max"]
            and new["adv_ratio"] is not None
            and new["adv_ratio"] <= th["drop_adv_ratio_max"]
            and new["delayed_blobs"] == 1
            and new["multi_blob_frames"] == [])
        add("drop_" + name,
            "%s: capped step (<=%d ms), delayed-frame ink/advance <= ~1.3x "
            "normal, single blob; old wall clock jumps 2-4x" % (name, cap_max),
            ok,
            "interval=%s ms; old step=%s mass=%sx adv=%sx blobs=%s; new "
            "step=%s mass=%sx adv=%sx blobs=%s (neighbour mass=%s px, adv=%s "
            "px); extension=%s ms (swallowed=%s ms)" % (
                new["interval_ms"] if new else old.get("interval_ms"),
                old.get("step_ms"), old.get("mass_over_neighbour_median"),
                old.get("adv_ratio"), old.get("delayed_blobs"),
                new["step_ms"] if new else None,
                new["mass_over_neighbour_median"] if new else None,
                new["adv_ratio"] if new else None,
                new["delayed_blobs"] if new else None,
                new.get("delayed_mass") if new else None,
                new.get("neighbour_adv_median") if new else None,
                d.get("finish_extension_ms"), d.get("swallowed_ms")))

    ext_ok = True
    ext_parts = []
    for name, d in drops.items():
        new = d.get("new")
        if not new:
            ext_ok = False
            ext_parts.append("%s: no new model" % name)
            continue
        fps = d.get("fps", 60)
        frame = 1000.0 / fps
        ext = d.get("finish_extension_ms")
        sw = d.get("swallowed_ms")
        ok = (ext is not None and sw is not None and ext >= sw - 1.0
              and ext <= sw + frame + 1.0)
        ext_ok = ext_ok and ok
        ext_parts.append("%s: ext=%s swallowed=%s (frame %.1f)" % (
            name, ext, sw, frame))
    add("playhead_drop_extension",
        "dropped frames: intro wall-clock extension = swallowed ms + at most "
        "one frame alignment (playhead never catches up mid-stroke; finish "
        "sets playheadMs=INTRO_MS)",
        ext_ok, "; ".join(ext_parts))

    stall = ph.get("stall", {})
    s_old = stall.get("old") or {}
    s_new = stall.get("new") or {}
    stall_ok = bool(
        s_new and stall.get("ring_unchanged")
        and s_new["step_ms"] <= 21
        and s_new["mass_over_neighbour_median"] is not None
        and s_new["mass_over_neighbour_median"] <= th["stall_mass_ratio_max"]
        and s_new["adv_ratio"] is not None
        and s_new["adv_ratio"] <= th["stall_adv_ratio_max"]
        and s_new["delayed_blobs"] == 1)
    add("playhead_stall",
        "long stall (>80 ms while animating): step capped, dt not remembered "
        "(median ring unchanged), delayed ink/advance <= ~1.3x, single blob",
        stall_ok,
        "scene=%s; old step=%s mass=%sx adv=%sx; new step=%s mass=%sx "
        "adv=%sx; ring_unchanged=%s nominal=%s->%s" % (
            stall.get("scene"), s_old.get("step_ms"),
            s_old.get("mass_over_neighbour_median"), s_old.get("adv_ratio"),
            s_new.get("step_ms"), s_new.get("mass_over_neighbour_median"),
            s_new.get("adv_ratio"), stall.get("ring_unchanged"),
            (stall.get("ring_before") or {}).get("nominal"),
            (stall.get("ring_after") or {}).get("nominal")))

    warm = ph.get("warmup", {})
    warm_ok = bool(
        warm and warm.get("60") and warm.get("120")
        and warm["60"]["early"]["step_ms"] == 20
        and warm["60"]["late"]["step_ms"] == 21
        and warm["120"]["early"]["step_ms"] == 20
        and warm["120"]["late"]["step_ms"] == 10)
    add("playhead_warmup",
        "warm-up: <5 samples falls back to 16 ms nominal (cap 20 ms); after "
        "5 samples median gives 60fps cap 21 ms / 120fps cap 10 ms",
        warm_ok,
        "60fps early (33ms drop): step %s, late (34ms): step %s; 120fps early "
        "(25ms): step %s, late (25ms): step %s (early 120fps step=20ms is "
        "2.4x normal by the 16ms fallback design; only in the first 5 frames)" % (
            (warm.get("60", {}).get("early") or {}).get("step_ms"),
            (warm.get("60", {}).get("late") or {}).get("step_ms"),
            (warm.get("120", {}).get("early") or {}).get("step_ms"),
            (warm.get("120", {}).get("late") or {}).get("step_ms")))

    pause = ph.get("pause", {})
    rem = ph.get("remaining", {})
    pause_ok = bool(
        pause.get("paused_did_not_advance")
        and pause.get("after_resume_step_equals_dt")
        and pause.get("finish_wall") is not None
        and abs((pause.get("finish_wall") or 0)
                - (pause.get("expected_finish_wall") or 0)) <= 17.0
        and rem.get("before_start") == int(meta["java_config"]["intro_ms"])
        and rem.get("after_first_draw") == int(meta["java_config"]["intro_ms"])
        and rem.get("paused_remain") == rem.get("paused_remain_after_long_wall"))
    add("playhead_pause_resume",
        "pause/resume: paused frames do not advance the playhead; first frame "
        "after resume only records the timestamp then steps == dt; intro ends "
        "paused_ms later; getRemainingIntroMs follows playheadMs",
        pause_ok,
        "before_pause=%s first_after_resume=%s paused_interval=%s ms; "
        "finish=%s expected=%s; remaining before=%s after_first=%s "
        "after_100ms=%s paused=%s/%s" % (
            pause.get("before_pause"),
            (pause.get("first_draw_after_resume") or {}).get("elapsed"),
            pause.get("paused_interval_ms"), pause.get("finish_wall"),
            pause.get("expected_finish_wall"), rem.get("before_start"),
            rem.get("after_first_draw"), rem.get("after_100ms_wall"),
            rem.get("paused_remain"), rem.get("paused_remain_after_long_wall")))

    # --- 预览 / 末帧 / 公式 -----------------------------------------
    pv = meta.get("preview", {})
    add("preview_formula",
        "preview render matches the independent Java-formula render",
        pv.get("max_abs_diff") is not None
        and pv["max_abs_diff"] <= th["preview_max_abs_diff"]
        and pv["mean_abs_diff"] <= th["preview_mean_abs_diff"],
        "max=%s mean=%s at t=%s" % (
            pv.get("max_abs_diff"), pv.get("mean_abs_diff"),
            pv.get("max_diff_t")))
    add("preview_constants",
        "preview timeline / feather / masks / per-layer curves match "
        "SplashView java",
        pv.get("constants_match") is True and pv.get("curve_match") is True,
        "mismatches=%s curves=%s" % (
            pv.get("constant_mismatches"), pv.get("curves")))
    fin = meta.get("final", {})
    add("final_full", "all four layers are fully drawn at INTRO_MS",
        fin.get("min_mask_at_intro") == 1.0,
        "min mask=%s" % fin.get("min_mask_at_intro"))
    add("final_artwork", "final frame matches assets-src/icon-512.png",
        fin.get("icon_mean_abs_diff") is not None
        and fin["icon_mean_abs_diff"] <= th["final_mean_abs_diff"],
        "mean=%s max=%s p99=%s" % (
            fin.get("icon_mean_abs_diff"), fin.get("icon_max_abs_diff"),
            fin.get("icon_p99_abs_diff")))
    add("formula", "16-bit decode + ColorMatrix alpha row (scale %.2f) + full "
        "branch + 8-bit detection" % float(
            meta.get("formula", {}).get("order_scale") or 0.0),
        meta.get("formula", {}).get("ok") is True,
        "alpha row=%s numeric_equivalence=%s errors=%s order_scale=%s" % (
            meta.get("formula", {}).get("alpha_row"),
            meta.get("formula", {}).get("numeric_equivalence"),
            meta.get("formula", {}).get("alpha_row_errors"),
            meta.get("formula", {}).get("order_scale")))

    # ======================================================================
    # 串行页面加载 + 轻量旋转无穷符号加载态
    # ======================================================================
    lpar = meta.get("loading_parse", {})
    lck = lpar.get("checks", {})
    ldt = lpar.get("detail", {})
    lc = lpar.get("constants", {})
    lp = meta.get("loading", {})
    pv_l = (meta.get("preview") or {}).get("loading", {})
    sb = meta.get("serial_bytecode", {})
    sbck = sb.get("checks", {})
    pivot = meta.get("asset_pivot") or [None, None]
    pivot_ok = (pivot[0] is not None
                and abs(pivot[0] - EXPECTED_PIVOT[0]) <= PIVOT_TOL
                and abs(pivot[1] - EXPECTED_PIVOT[1]) <= PIVOT_TOL)

    def _all(keys, src=None):
        src = lck if src is None else src
        return bool(keys) and all(src.get(k) is True for k in keys)

    add("loading_constants",
        "loading constants match: dissolve=300 ms, move=480 ms, "
        "spin=1500 ms/turn, scale=0.92, loading max=60000 ms (smoothstep helper "
        "t*t*(3-2t), clamped)",
        not lpar.get("errors") and lc == LOADING_CONSTANTS
        and lck.get("smoothstep_helper") is True,
        "constants=%s errors=%s methods=%s" % (
            lc, lpar.get("errors"), lpar.get("methods_found")))
    add("loading_startLoading",
        "startLoading(): guard released||gone||loading||!startRequested; "
        "loading=true; loadingStartPlayheadMs=max(playheadMs, INTRO_MS); "
        "lastFrameUptime=0; resetFrameIntervals(); invalidate()",
        _all(("startLoading_guard", "startLoading_sets_state",
              "startLoading_resets_frame_clock")),
        "checks=%s" % {k: lck.get(k) for k in (
            "startLoading_guard", "startLoading_sets_state",
            "startLoading_resets_frame_clock")})
    add("loading_single_bitmap",
        "drawLoading draws the infinity bitmap EXACTLY ONCE (doodle/word/swash "
        "each once during the dissolve) and uses no saveLayer / ColorMatrix / "
        "order map / layer draws; whole class keeps 3 saveLayers and 1 "
        "ColorMatrix (all in the intro reveal) and 3 infinity draws",
        _all(("drawLoading_single_infinity_draw",
              "drawLoading_dissolve_layers_once", "drawLoading_no_heavy_ops",
              "class_saveLayer_count_unchanged",
              "class_ColorMatrix_only_in_drawInfinity",
              "class_three_infinity_draws")),
        "checks=%s" % {k: lck.get(k) for k in (
            "drawLoading_single_infinity_draw",
            "drawLoading_dissolve_layers_once", "drawLoading_no_heavy_ops",
            "class_saveLayer_count_unchanged",
            "class_ColorMatrix_only_in_drawInfinity",
            "class_three_infinity_draws")})
    add("loading_formulas",
        "loading math: t clamp [0,60000]; dissolve=min(1,t/300), "
        "keep=1-smoothstep, alpha=round(255*keep) via paint alpha; "
        "move=smoothstep(min(1,t/480)); pivot maps glow from logo position "
        "(origin+pivot*scale) to view centre (width/2,height/2); "
        "spinScale=scale*(1+(0.92-1)*move); angle=360*((t%1500)/1500); "
        "transform translate(cx,cy)->rotate(angle)->scale->translate(-pivot)",
        _all(("drawLoading_t_clamped", "drawLoading_dissolve_formula",
              "drawLoading_move_formula", "drawLoading_spin_formula",
              "drawLoading_transform_order", "smoothstep_helper")),
        "checks=%s" % {k: lck.get(k) for k in (
            "drawLoading_t_clamped", "drawLoading_dissolve_formula",
            "drawLoading_move_formula", "drawLoading_spin_formula",
            "drawLoading_transform_order", "smoothstep_helper")})
    t0 = lp.get("t0", {})
    add("loading_t0_continuity",
        "loading t=0 is pixel-identical to the intro's final frame (keep=1 at "
        "alpha 255, move=0, angle=0, spinScale=scale, infinity at logo pivot) "
        "- no visible cut at the hand-off",
        lck.get("drawLoading_t0_identity") is True
        and t0.get("max_abs_diff") == 0 and t0.get("mean_abs_diff") == 0.0,
        "independent render diff: max=%s mean=%s pixels>0=%s" % (
            t0.get("max_abs_diff"), t0.get("mean_abs_diff"),
            t0.get("pixels_diff_gt0")))
    cent = lp.get("center", {})
    cent_rows = cent.get("rows", [])
    cent_ok = bool(cent_rows) and all(
        abs(r["dx"]) <= 1.5 and abs(r["dy"]) <= 1.5 for r in cent_rows)
    add("loading_center",
        "after the 480 ms glide the spinning infinity mark is centred on the "
        "view: independent 512x512 render gives alpha-weighted centroid "
        "(256,256) within 1.5 px at t=650/900/1300/1700 ms",
        cent_ok,
        "expected=%s rows=%s" % (cent.get("expected"), cent_rows))
    add("pivot_asset",
        "computeInfinityPivot() = alpha-weighted centroid of splash_infinity.png "
        "(alpha=(pixel>>>24)&0xFF, weights (x+0.5)/(y+0.5)), computed at "
        "runtime in the constructor, not hardcoded; independent asset centroid "
        "= (%.4f, %.4f) (expected ~(265.5, 189.1))" % (
            EXPECTED_PIVOT[0], EXPECTED_PIVOT[1]),
        pivot_ok and _all(("pivot_alpha_weighted_centroid",
                           "pivot_computed_from_asset_in_ctor",
                           "pivot_not_hardcoded")),
        "asset_pivot=(%.6f, %.6f); java_checks=%s" % (
            pivot[0] if pivot[0] is not None else float("nan"),
            pivot[1] if pivot[1] is not None else float("nan"),
            {k: lck.get(k) for k in (
                "pivot_alpha_weighted_centroid",
                "pivot_computed_from_asset_in_ctor",
                "pivot_not_hardcoded")}))

    # --- 串行页面加载：静态源码 + 字节码 ------------------------
    scor = lpar.get("serial", {})
    sck = scor.get("checks", {})
    sdt = scor.get("detail", {})

    def _ser(keys):
        return bool(keys) and all(sck.get(k) is True for k in keys)

    add("serial_onCreate_no_early_load",
        "MainActivity.onCreate: with animateSplash && privacyAgreed the only "
        "load path is splashView.whenIntroComplete(new Runnable(){run(){"
        "loadInitialPage();}}); no WebView.loadUrl in onCreate; "
        "animateSplash=false still calls loadInitialPage immediately (splash "
        "GONE + splashGone=true); privacy prompt waits for whenIntroComplete "
        "and its agree button calls loadInitialPage",
        _ser(("privacy_agreed_waits_for_intro",
              "animate_splash_false_loads_immediately", "oncreate_no_loadUrl",
              "oncreate_two_loadInitialPage_calls", "splash_start_when_enabled",
              "splash_gone_when_disabled", "privacy_prompt_waits_for_intro",
              "privacy_prompt_uses_whenIntroComplete", "privacy_agree_loads_page")),
        "checks=%s call_sites=%s" % (
            {k: sck.get(k) for k in (
                "privacy_agreed_waits_for_intro",
                "animate_splash_false_loads_immediately", "oncreate_no_loadUrl",
                "oncreate_two_loadInitialPage_calls",
                "splash_start_when_enabled", "splash_gone_when_disabled",
                "privacy_prompt_waits_for_intro",
                "privacy_prompt_uses_whenIntroComplete",
                "privacy_agree_loads_page")},
            sdt.get("loadInitialPage_call_sites")))
    add("serial_startLoading_before_loadUrl",
        "loadInitialPage: pageLoadStarted once-guard; when !splashGone && "
        "splashView != null calls splashView.startLoading() BEFORE "
        "webView.loadUrl(lastUrl); posts the 12000 ms fallback that calls "
        "scheduleSplashDismiss(); loadInitialPage has only 3 call sites "
        "(onCreate callback, onCreate animateSplash=false, privacy agree)",
        _ser(("loadInitialPage_guards_once", "startLoading_before_loadUrl",
              "loadInitialPage_12s_fallback", "all_loadInitialPage_calls_serial")),
        "checks=%s call_sites=%s" % (
            {k: sck.get(k) for k in (
                "loadInitialPage_guards_once", "startLoading_before_loadUrl",
                "loadInitialPage_12s_fallback",
                "all_loadInitialPage_calls_serial")},
            sdt.get("loadInitialPage_call_sites")))
    add("serial_dismiss_paths",
        "onPageFinished -> scheduleSplashDismiss; onReceivedError / "
        "onReceivedSslError -> showErrorView -> scheduleSplashDismiss; "
        "scheduleSplashDismiss -> splashView.dismiss() (420 ms fade); "
        "splashGone/splashDismissScheduled guard preserved",
        sck.get("dismiss_paths") is True,
        "dismiss_paths=%s" % sck.get("dismiss_paths"))
    add("serial_bytecode",
        "MainActivity bytecode (build/classes, byte-identical to the APK dex): "
        "onCreate has no loadUrl, builds MainActivity$1 then calls "
        "SplashView.whenIntroComplete before the animateSplash=false "
        "loadInitialPage; loadInitialPage invokes startLoading (offset %s) "
        "before loadUrl (offset %s) and posts 12000 ms; $1.run -> access$000 -> "
        "loadInitialPage; access$000 is called from exactly 2 inner classes "
        "($1 intro callback + privacy agree listener); $2.run -> access$600 -> "
        "scheduleSplashDismiss -> SplashView.dismiss" % (
            sb.get("detail", {}).get("loadInitialPage_startLoading_offset"),
            sb.get("detail", {}).get("loadInitialPage_loadUrl_offset")),
        bool(sb.get("available") and sbck) and all(sbck.values()),
        "available=%s checks=%s detail=%s errors=%s" % (
            sb.get("available"), sbck, sb.get("detail"), sb.get("errors")))

    # --- 加载时钟：平滑网格、掉帧、暂停、淡出、生命周期 --------
    smooth_l = lp.get("smooth", {})
    smooth_l_ok = bool(smooth_l) and all(
        smooth_l.get(k, {}).get("loading_equals_wall_clock") is True
        for k in ("60", "120"))
    add("loading_clock_smooth",
        "smooth 60/120 fps loading grids (12 integer-ms phases): loading clock "
        "== wall clock on every frame (rotation 60fps 3.84-4.08 deg/frame = "
        "4.0 deg avg, 120fps 1.92-2.16 deg = 2.0 deg avg; one turn = 1500 ms)",
        smooth_l_ok,
        "; ".join("%s fps: phases=%s mismatches=%s steps_deg=%s" % (
            k, len(smooth_l.get(k, {}).get("phases", [])),
            smooth_l.get(k, {}).get("mismatch_count"),
            smooth_l.get(k, {}).get("rotation_steps_deg"))
            for k in ("60", "120")) + " rotation=%s" % lp.get("rotation"))
    drops_l = lp.get("drops", {})
    drop_l_ok = bool(drops_l)
    drop_l_parts = []
    for name, d in drops_l.items():
        ok = bool(
            d.get("step_ms") is not None and d.get("cap_ms") is not None
            and d["step_ms"] <= d["cap_ms"]
            and d.get("step_ratio_vs_median") is not None
            and d["step_ratio_vs_median"] <= 1.25 + 1e-9
            and d.get("rotation_ratio_vs_median") is not None
            and d["rotation_ratio_vs_median"] <= 1.25 + 1e-9
            and d["step_ms"] < d["old_wall_step_ms"]
            and d["old_wall_rotation_deg"] >= 2.0 * d["rotation_deg"])
        drop_l_ok = drop_l_ok and ok
        drop_l_parts.append(
            "%s: interval=%s ms -> step=%s ms (cap %s; median %s, ratio %s) "
            "rotation %.2f deg vs wall %.2f deg (ratio %.2f; old wall step %s "
            "ms, ratio %s)" % (
                name, d.get("interval_ms"), d.get("step_ms"), d.get("cap_ms"),
                d.get("neighbour_step_median_ms"), d.get("step_ratio_vs_median"),
                d.get("rotation_deg", 0), d.get("rotation_wall_deg", 0),
                d.get("rotation_ratio_vs_median", 0), d.get("old_wall_step_ms"),
                d.get("old_wall_ratio_vs_median")))
    add("loading_clock_drop",
        "dropped frames during loading: the capped playhead limits the spin "
        "step to <=1.25x the neighbour median (60fps 50 ms skip -> 21 ms = "
        "5.04 deg at 12.0 deg wall; 120fps 25 ms skip -> 10 ms = 2.4 deg at "
        "6.0 deg wall; 120fps 33 ms skip -> 10 ms; warm-up 60fps skip -> 20 ms "
        "= 4.8 deg); old wall clock spins 2.4-4.1x too far",
        drop_l_ok, "; ".join(drop_l_parts) + " warmup=%s" % (
            lp.get("warmup", {})))
    pz = lp.get("pause", {})
    add("loading_clock_pause",
        "pause/hide freezes the loading spin: pausePlayhead resets "
        "lastFrameUptime + interval ring; paused frames do not advance the "
        "playhead (rotation delta 0); first frame after resume only records "
        "the timestamp, then t tracks dt (pause lag preserved)",
        pz.get("frozen_during_pause") is True
        and pz.get("after_resume_step_equals_dt") is True
        and (pz.get("rotation_frozen_deg") or 0) == 0,
        "t_before_pause=%s first_after_resume_t=%s paused=%s ms, "
        "after_resume_step_equals_dt=%s frozen_rotation_deg=%s" % (
            pz.get("t_before_pause"), pz.get("first_after_resume_t"),
            (pz.get("resume_wall") or 0) - 500,
            pz.get("after_resume_step_equals_dt"),
            pz.get("rotation_frozen_deg")))
    fd = lp.get("fade", {})
    add("loading_clock_fade",
        "the loading spin keeps turning through the 420 ms fade (startFadeOut "
        "does not stop loading; onDraw invalidates while loading && "
        "animating) and stops when the fade ends (gone=true, setVisibility "
        "GONE -> onDraw returns; no loading=false reset)",
        _all(("needsClock", "needsClock_used_for_resume_attach_visibility",
              "onDraw_advances_while_loading", "onDraw_draws_loading_with_t",
              "onDraw_keeps_spinning_while_animating",
              "fade_not_delayed_by_loading", "fade_420ms",
              "spin_continues_during_fade_stops_after_gone",
              "pause_hides_freeze_clock"))
        and (fd.get("spin_continues_ms") or 0) > 380
        and fd.get("frames_after_gone") == 0,
        "lifecycle=%s; fade: t_start=%s, last_frame=%s, spin_continues=%s ms "
        "(%.1f deg during fade), frames_after_gone=%s" % (
            {k: lck.get(k) for k in (
                "needsClock", "needsClock_used_for_resume_attach_visibility",
                "onDraw_advances_while_loading", "onDraw_draws_loading_with_t",
                "onDraw_keeps_spinning_while_animating",
                "fade_not_delayed_by_loading", "fade_420ms",
                "spin_continues_during_fade_stops_after_gone",
                "pause_hides_freeze_clock")},
            fd.get("t_at_fade_start"), fd.get("last_fade_frame"),
            fd.get("spin_continues_ms"), fd.get("spin_deg_during_fade") or 0,
            fd.get("frames_after_gone")))
    tl = lp.get("timeline", {})
    add("serial_timeline",
        "serial timeline model: intro plays 0..%.0f ms with NO page load; at "
        "the frame reaching INTRO_MS finishIntro posts whenIntroComplete -> "
        "startLoading + loadUrl (first loading draw is t=0, same picture as "
        "the intro's last frame); page done -> 420 ms fade -> splash gone; "
        "total visible = intro + page load + fade (example %.0f+1000+420=%.0f "
        "ms); the 12 s fallback fires long before the 60 s loading clamp" % (
            float(jc["intro_ms"]),
            float(jc["intro_ms"]),
            float(jc["intro_ms"]) + 1000.0 + 420.0),
        bool(tl.get("load_events_during_intro") == 0
             and tl.get("load_start_wall") == tl.get("intro_finish_wall")
             and tl.get("first_loading_draw_t") == 0
             and 0 < (tl.get("t0_gap_ms") or 99) <= 17
             and tl.get("fade_done_wall") == (tl.get("page_done_wall") or 0) + 420
             and tl.get("total_visible_wall_ms") == tl.get("fade_done_wall")
             and tl.get("fallback_12s_before_loading_max") is True),
        "timeline=%s" % tl)

    # --- 预览：加载常量/支点 + 渲染加载帧 ---------
    add("loading_preview_constants",
        "tools/render_preview.py has the loading constants (300/480/"
        "1500/0.92), renders loading t=0 == intro final frame, and its "
        "INFINITY_PIVOT equals the asset alpha centroid",
        bool(pv_l.get("constants_mismatch") == []
             and pv_l.get("pivot_match") is True),
        "constants_mismatch=%s pivot=%s" % (
            pv_l.get("constants_mismatch"), pv_l.get("pivot")))
    add("loading_preview_render",
        "preview render_loading_frame(t) matches the independent Java-formula "
        "render at the 8 storyboard times (t=0/150/300/450/650/900/1300/1700 "
        "ms): max diff <= %.0f, mean <= %.2f" % (
            th["loading_preview_max_abs_diff"],
            th["loading_preview_mean_abs_diff"]),
        pv_l.get("max_abs_diff") is not None
        and pv_l.get("max_abs_diff", 999) <= th["loading_preview_max_abs_diff"]
        and pv_l.get("mean_abs_diff", 999) <= th["loading_preview_mean_abs_diff"],
        "max=%s mean=%s @t=%s; samples=%s" % (
            pv_l.get("max_abs_diff"), pv_l.get("mean_abs_diff"),
            pv_l.get("max_diff_t"),
            [(s["t"], s["max_abs_diff"], s["mean_abs_diff"])
             for s in pv_l.get("samples", [])]))
    return checks


    checks = []

    def add(ck, name, ok, detail):
        checks.append({"id": ck, "name": name,
                       "ok": bool(ok) if ok is not None else None,
                       "detail": detail})

    def _f(v, nd=1):
        if v is None:
            return "-"
        return ("%%.%df" % nd) % float(v) if isinstance(v, (int, float)) else str(v)

    m60 = meta["fps"]["60"]
    m120 = meta["fps"]["120"]
    oc = meta["order"]
    th = THRESHOLDS
    curves = meta["curves"]
    inf_curve = curves["infinity"]

    oc_ok = (oc["bins"]["cv"] is not None
             and oc["bins"]["cv"] <= th["order_bin_cv"]
             and oc["bins"]["bins_below_40pct"] == 0)
    add("order_uniform", "order map: ink mass per 1% order is uniform", oc_ok,
        "bin cv=%s max/mean=%s bins<40%%=%d" % (
            oc["bins"]["cv"], oc["bins"]["max_over_mean"],
            oc["bins"]["bins_below_40pct"]))
    add("order_zero", "order map: no ink pinned at order=0",
        oc["mass_order_zero_frac"] <= th["order_zero_mass_frac"],
        "mass(order=0)=%s px (%.2f%%)" % (
            oc["mass_order_zero"], 100 * oc["mass_order_zero_frac"]))
    add("order_tail", "order map: no ink whose soft ramp is cut at progress=1",
        oc["mass_tail_clipped_frac"] <= th["order_tail_clip_mass_frac"],
        "mass(scale*order+feather>1)=%s px (%.2f%%)" % (
            oc["mass_tail_clipped"], 100 * oc["mass_tail_clipped_frac"]))
    add("tail_p1",
        "infinity mask formula at progress=1 is fully opaque (no pop when the "
        "full-bitmap branch takes over)",
        oc.get("formula_mask_full_at_p1") is True,
        "min mask at p=1 = %.6f (scale=%s, feather=%s)" % (
            oc.get("formula_mask_min_at_p1", float("nan")),
            oc.get("order_scale"), meta["java_config"]["feather"]))
    add("order_halo", "order map: no ink adjacent to an order=0 non-ink pixel",
        oc["halo_zero_ring_pixels"] == 0,
        "pixels=%d ink mass=%.1f" % (oc["halo_zero_ring_pixels"],
                                     oc["halo_zero_ring_ink_mass"]))
    add("order_contract",
        "order map contract: 512x512 opaque, B=0, 16-bit R/G",
        oc["raw"]["shape"] == [512, 512, 4] and oc["raw"]["alpha_all_255"]
        and oc["raw"]["blue_all_zero"] and oc["raw"]["high_precision_16bit"],
        "shape=%s alpha255=%s B=0=%s 16bit=%s" % (
            oc["raw"]["shape"], oc["raw"]["alpha_all_255"],
            oc["raw"]["blue_all_zero"], oc["raw"]["high_precision_16bit"]))

    # --- 交叉点圆盘 / NE 臂 / 起笔位置（顺序图层面） --------------
    cr = oc["crossing"]
    add("crossing_predraw",
        "order map: crossing disc (r<=17px) pre-drawn by the start dab is "
        "<= %.0f px (order<=%.2f)" % (th["cross_predraw_max"],
                                     CROSS_PREDRAW_ORDER),
        cr["pre_drawn_mass"] <= th["cross_predraw_max"],
        "disc ink mass=%s; pre-drawn(order<=%.2f)=%s px (%.1f%%); return pass "
        "(order>0.30)=%s px; disc order %.3f..%.3f" % (
            cr["ink_mass"], CROSS_PREDRAW_ORDER, cr["pre_drawn_mass"],
            100 * (cr["pre_drawn_frac"] or 0),
            cr["return_pass_mass_order_gt_0p30"], cr["order_min"],
            cr["order_max"]))
    ne = oc["ne_gap"]
    add("ne_gap",
        "order map: NE-arm late gap (order>%.2f in x250-290,y150-210) <= %.0f py"
        % (NE_GAP_ORDER, th["ne_gap_max"]),
        ne["late_mass"] <= th["ne_gap_max"],
        "late mass=%s px (box ink %s px)" % (ne["late_mass"], ne["ink_mass"]))
    sc = oc["start_cap"]
    add("start_ne_arm",
        "order map: start cap (order<=0.05, %s px) centroid on the NE arm "
        "(x265-295, y150-180)" % _f(sc["mass"], 0),
        sc["on_ne_arm"] is True,
        "centroid=%s (expected NE arm ~(277,168); old crossing-start start was (258.6,182.2))"
        % (sc["centroid"],))

    # --- 缓动 / 峰值处淡入（静态曲线检查） ----------------------
    em = meta["easing"]
    inf_cm = em["layers"]["infinity"]
    add("easing_infinity",
        "infinity curve is smoothstep: peak slope 1.5x, zero slope at both "
        "ends, monotone (slow ends, fast middle)",
        inf_curve == "smoothstep"
        and abs(inf_cm["max_slope"] - 1.5) <= 0.01
        and abs(inf_cm["slope_start"]) <= 0.02
        and abs(inf_cm["slope_end"]) <= 0.02
        and inf_cm["monotone"],
        "curve=%s max_slope=%s slope_start=%s slope_end=%s" % (
            inf_curve, inf_cm["max_slope"], inf_cm["slope_start"],
            inf_cm["slope_end"]))
    others_ok = all(
        curves[k] == "linear" and abs(em["layers"][k]["max_slope"] - 1.0) <= 0.01
        and abs(em["layers"][k]["slope_start"] - 1.0) <= 0.01
        for k in ("doodle", "word", "swash"))
    add("easing_others", "doodle/word/swash progress curves are linear",
        others_ok,
        str({k: {"curve": curves[k], "max_slope": em["layers"][k]["max_slope"],
                 "slope_start": em["layers"][k]["slope_start"]}
             for k in ("doodle", "word", "swash")}))
    add("fade_at_peak",
        "soft-edge fade at the fastest point >= %.2f frames @60fps "
        "(F*duration/peak_slope)" % th["fade_min_frames_60"],
        em["fade_frames_60"] >= th["fade_min_frames_60"]
        and em["fade_frames_120"] >= th["fade_min_frames_120"],
        "fade=%.2f ms = %.2f frames @60 / %.2f frames @120 (F=%.3f, D=%.0f, "
        "peak_slope=%.2f)" % (
            em["fade_ms"], em["fade_frames_60"], em["fade_frames_120"],
            meta["java_config"]["feather"],
            meta["java_config"]["duration"]["infinity"],
            inf_cm["max_slope"]))

    for fps_key, m in (("60", m60), ("120", m120)):
        fps_val = int(fps_key)
        inf = m["layers"]["infinity"]
        cont = m["continuity"]
        bl = cont["blobs"]
        adv = cont["advance"]
        st = adv.get("steady", {})
        crs = adv.get("crossing", {})
        crun = cont["crossing_run"]
        main_run = crun.get("main") or {}
        ease = cont["ease"]
        steady_mass = (inf.get("interior") or {}).get("mean") or 0.0

        # (a) 新墨迹的连通域
        add("multi_blob_" + fps_key,
            "infinity %s fps: every frame with new-ink mass >= %.0f px has "
            "EXACTLY ONE connected blob (dn>%.2f, component >= %.0f px)" % (
                fps_key, BLOB_FRAME_MIN_MASS, BLOB_DN_THR, BLOB_MIN_MASS),
            bl["all_single"],
            "checked=%d frames; multi-blob frames=%s; zero-component frames=%s"
            % (bl["checked_frames"],
               [(x["t"], x["mass"], x["components"],
                 [[b["mass"], b["x"], b["y"]] for b in x["blobs"]])
                for x in bl["multi_frames"]], bl["zero_component_frames"]))

        # (b) 质心推进：无尖峰
        add("advance_steady_" + fps_key,
            "infinity %s fps: new-ink centroid advance has no spike in the "
            "steady window %.0f-%.0f ms (local ratio <= %.2f, max/median <= %.2f)"
            % (fps_key, adv["steady_window"][0], adv["steady_window"][1],
               th["advance_local_max"], th["advance_max_over_median"]),
            st.get("max_local_ratio") is not None
            and st["max_local_ratio"] <= th["advance_local_max"]
            and st["max_over_median"] <= th["advance_max_over_median"],
            "n=%d min=%.2f max=%.2f median=%.2f; max/median=%.2f; "
            "max local ratio=%.2f @%s ms (%.2f vs neighbour median %.2f); "
            "top=%s" % (
                st.get("n", 0), st.get("min", 0), st.get("max", 0),
                st.get("median", 0), st.get("max_over_median", 0),
                st.get("max_local_ratio", 0), st.get("max_local_t"),
                st.get("max_local_value", 0),
                st.get("max_local_neighbour_median", 0),
                st.get("top_local")))
        add("advance_crossing_" + fps_key,
            "infinity %s fps: crossing-neighbourhood 600-900 ms advance is "
            "smooth (max/min <= %.2f, local ratio <= %.2f)" % (
                fps_key, th["advance_cross_max_over_min"],
                th["advance_local_max"]),
            crs.get("max_over_min") is not None
            and crs["max_over_min"] <= th["advance_cross_max_over_min"]
            and crs["max_local_ratio"] <= th["advance_local_max"],
            "advance range %s px/frame (min %s max %s), max/min=%s; "
            "max local ratio=%s @%s ms; top=%s" % (
                adv.get("crossing_range"), crs.get("min"), crs.get("max"),
                crs.get("max_over_min"), crs.get("max_local_ratio"),
                crs.get("max_local_t"), crs.get("top_local")))

        # (c) 交叉点圆盘在回程中连续写出
        min_frames = (th["cross_run_min_frames_60"] if fps_key == "60"
                      else th["cross_run_min_frames_120"])
        run_ok = bool(
            main_run
            and 700.0 <= main_run["start_t"] <= 750.0
            and 783.0 <= main_run["end_t"] <= 850.0
            and main_run["frames"] >= min_frames
            and main_run["peak_share"] is not None
            and main_run["peak_share"] <= th["cross_run_peak_share_max"]
            and crun["pre700_mass"] <= th["cross_run_pre700_max"])
        add("crossing_run_" + fps_key,
            "infinity %s fps: crossing disc (r<=17px) is inked on the return "
            "pass in a continuous run ~733-800 ms (>=%d frames, peak frame "
            "<=%.2f of run, pre-700 mass <=%.0f)" % (
                fps_key, min_frames, th["cross_run_peak_share_max"],
                th["cross_run_pre700_max"]),
            run_ok,
            "main run: frames=%s %s-%s ms total=%s peak=%s share=%s "
            "per-frame=%s; pre-700=%s px; all runs=%s" % (
                main_run.get("frames"), main_run.get("start_t"),
                main_run.get("end_t"), main_run.get("total"),
                main_run.get("peak"), main_run.get("peak_share"),
                [[t, c] for t, c in crun.get("series_690_840", [])],
                crun["pre700_mass"],
                [[x["start_t"], x["end_t"], x["frames"], x["total"]]
                 for x in crun["runs"]]))

        # (d) smoothstep 与 linear 无穷层节奏检查
        if inf_curve == "smoothstep":
            add("inf_peak_" + fps_key,
                "infinity %s fps: actual peak within %.0f%% of the analytic "
                "M/k * peak_slope * frame/D" % (
                    fps_key, 100 * th["peak_expected_tol"]),
                ease["peak_over_expected"] is not None
                and abs(ease["peak_over_expected"] - 1.0)
                <= th["peak_expected_tol"],
                "peak=%s px @%s ms; expected=%s; ratio=%s" % (
                    cont["peak"], cont["peak_t"], ease["expected_peak"],
                    ease["peak_over_expected"]))
            add("inf_unimodal_" + fps_key,
                "infinity %s fps: per-frame new ink is single-peaked "
                "(monotone up to the peak, monotone down after)" % fps_key,
                ease["unimodal_up"] and ease["unimodal_down"],
                "up=%s down=%s; first6=%s; peak=%s@%s; last6=%s" % (
                    ease["unimodal_up"], ease["unimodal_down"],
                    ease["first6"], cont["peak"], cont["peak_t"],
                    ease["last6"]))
            lmax = ease["local_max_ratio"]
            lmin = ease["local_min_ratio"]
            add("inf_local_smooth_" + fps_key,
                "infinity %s fps: no local bump/dip (frames >=25%% of peak; "
                "local median ratio in [%.2f, %.2f])" % (
                    fps_key, th["local_outlier_lo"], th["local_outlier_hi"]),
                lmax is not None and lmin is not None
                and lmax <= th["local_outlier_hi"]
                and lmin >= th["local_outlier_lo"],
                "max ratio=%s @%s ms; min ratio=%s @%s ms; top=%s; bottom=%s"
                % (lmax, ease["local_max_t"], lmin, ease["local_min_t"],
                   ease["local_top"], ease["local_bottom"]))
            add("inf_ease_in_" + fps_key,
                "infinity %s fps: ease-in starts small (first active frame "
                "<= %.0f px) and rises over the first 6 frames" % (
                    fps_key, th["first_active_max_mass"]),
                ease["first_active_mass"] is not None
                and ease["first_active_mass"] <= th["first_active_max_mass"]
                and ease["first_increasing"],
                "first active t=%s ms mass=%s px; first6=%s" % (
                    cont["first_active_t"], ease["first_active_mass"],
                    ease["first6"]))
            add("inf_ease_out_" + fps_key,
                "infinity %s fps: ease-out fades to nearly zero (last active "
                "<= %.0f px, last 6 decreasing, last active within %.0f ms "
                "of window end) - no dead tail" % (
                    fps_key, th["last_active_max_mass"],
                    th["tail_gap_max_ms"]),
                ease["last_active_mass"] is not None
                and ease["last_active_mass"] <= th["last_active_max_mass"]
                and ease["last_decreasing"]
                and ease["trailing_ms_after_last_active"]
                <= th["tail_gap_max_ms"],
                "last active t=%s ms mass=%s px; last6=%s; trailing gap=%s ms"
                % (cont["last_active_t"], ease["last_active_mass"],
                   ease["last6"], ease["trailing_ms_after_last_active"]))
        else:
            interior = inf.get("interior", {})
            add("inf_max_mean_" + fps_key,
                "infinity %s fps (linear curve): interior max/mean <= %.2f" % (
                    fps_key, th["inf_max_over_mean"]),
                interior.get("max_over_mean") is not None
                and interior["max_over_mean"] <= th["inf_max_over_mean"],
                "interior max=%s mean=%s max/mean=%s" % (
                    interior.get("max"), interior.get("mean"),
                    interior.get("max_over_mean")))
            add("inf_min_mean_" + fps_key,
                "infinity %s fps (linear curve): interior min/mean >= %.2f" % (
                    fps_key, th["inf_min_over_mean"]),
                interior.get("min_over_mean") is not None
                and interior["min_over_mean"] >= th["inf_min_over_mean"],
                "interior min=%s min/mean=%s; low runs=%s" % (
                    interior.get("min"), interior.get("min_over_mean"),
                    inf.get("low_runs")))
            add("inf_no_dead_" + fps_key,
                "infinity %s fps (linear curve): no near-dead interior run" % (
                    fps_key,),
                inf.get("low_runs") == [] and (interior.get("min") or 0) > 0,
                "interior min=%s px; low runs=%s; zero frames=%s" % (
                    interior.get("min"), inf.get("low_runs"),
                    inf.get("zero_frames")))
            arc = m["regions"].get("leftarc", {})
            geo = arc.get("geometry", {})
            add("left_arc_peak_" + fps_key,
                "left-arc peak %s fps <= %.2f x infinity steady rate" % (
                    fps_key, th["left_arc_peak_over_steady"]),
                arc.get("max") is not None and steady_mass > 0
                and arc["max"] <= th["left_arc_peak_over_steady"] * steady_mass,
                "left-arc max=%s vs steady=%s; cv=%s; frames=%s" % (
                    arc.get("max"), _f(steady_mass, 1), arc.get("cv"),
                    arc.get("run_frames")))
            add("left_arc_soft_" + fps_key,
                "left-arc %s fps: soft width / advance >= %.2f" % (
                    fps_key, th["left_soft_over_advance"]),
                geo.get("soft_over_advance", {}).get("median") is not None
                and geo["soft_over_advance"]["median"]
                >= th["left_soft_over_advance"],
                "soft/advance=%s (advance %s px, soft %s px)" % (
                    geo.get("soft_over_advance", {}).get("median"),
                    geo.get("advance_px", {}).get("median"),
                    geo.get("soft_width_px", {}).get("median")))
            ramp = arc.get("soft_edge", {})
            min_fr = th["left_ramp_min_frames_60"] * 60.0 / fps_val
            add("left_arc_ramp_" + fps_key,
                "left-arc %s fps: soft ramp median >= %.2f frames" % (
                    fps_key, min_fr),
                ramp.get("ramp_frames_" + fps_key) is not None
                and ramp["ramp_frames_" + fps_key] >= min_fr,
                "ramp p50=%s ms = %s frames" % (
                    ramp.get("ramp_ms", {}).get("p50"),
                    ramp.get("ramp_frames_" + fps_key)))

        # (h) 同一 fps 下擦除类图层峰值低于无穷峰值
        inf_peak = inf.get("max") or 0.0
        parts = []
        wipe_ok = True
        for layer in ("word", "swash", "doodle"):
            mx = m["layers"][layer].get("max") or 0.0
            parts.append("%s %s px @%s ms (%.2fx)" % (
                layer, _f(mx, 1), _f(m["layers"][layer].get("max_t"), 1),
                mx / inf_peak if inf_peak else 0))
            wipe_ok = wipe_ok and mx < th["wipe_below_inf_peak"] * inf_peak
        add("wipe_below_inf_peak_" + fps_key,
            "word/swash/doodle per-frame peaks are below the infinity peak "
            "at %s fps" % fps_key,
            wipe_ok, "infinity peak=%s px; %s" % (_f(inf_peak, 1), "; ".join(parts)))

        # 全片空隙 / 头部 / 尾部
        tot = m["total"]
        gap_max_ms = th["gap_max_frames_60"] * 1000.0 / 60.0
        add("total_gap_" + fps_key,
            "whole intro %s fps: no dead run > %.1f ms inside the ink span" % (
                fps_key, gap_max_ms),
            tot.get("longest_dead_run_ms") is not None
            and tot["longest_dead_run_ms"] <= gap_max_ms + 0.5,
            "longest dead run=%s ms; gaps=%s" % (
                tot.get("longest_dead_run_ms"), tot.get("dead_runs")))
        add("total_head_tail_" + fps_key,
            "whole intro %s fps: head dead <= %.0f ms and tail dead <= %.0f ms"
            % (fps_key, th["head_dead_ms"], th["tail_dead_ms"]),
            tot.get("head_dead_ms") is not None
            and tot["head_dead_ms"] <= th["head_dead_ms"]
            and tot["tail_dead_ms"] <= th["tail_dead_ms"],
            "head=%s ms (first ink t=%s) tail=%s ms (last ink t=%s)" % (
                tot.get("head_dead_ms"), tot.get("first_ink_t"),
                tot.get("tail_dead_ms"), tot.get("last_ink_t")))

    # 末端安全映射：实际值与反事实 scale=1 对比
    if abs(float(meta.get("formula", {}).get("order_scale", 1.0)) - 1.0) > 1e-6:
        parts = []
        ok = True
        for fps_key, m in (("60", m60), ("120", m120)):
            sw = m.get("infinity_phase_sweep", {})
            a = sw.get("actual", {})
            cf = sw.get("counterfactual_k1", {})
            if not a or not cf:
                ok = False
                continue
            a_max = a["completion_over_interior_mean"][1]
            cf_min = cf["completion_over_interior_mean"][0]
            cf_max = cf["completion_over_interior_mean"][1]
            ok = ok and (a_max < cf_min) and (
                a_max <= th["inf_tail_frame_over_mean"])
            parts.append("%sfps actual %s..%s x mean vs unmapped %s..%s x mean"
                         % (fps_key, a["completion_over_interior_mean"][0],
                            a["completion_over_interior_mean"][1], cf_min,
                            cf_max))
        add("tail_mapping",
            "tail-safe order mapping keeps the last frame small (actual < "
            "unmapped scale=1)", ok, "; ".join(parts))
    else:
        add("tail_p1_no_order_scale",
            "orderScale=1.0: p=1 full-bitmap branch equals the formula "
            "(no un-faded tail band when the ramp is not cut)",
            oc.get("formula_mask_full_at_p1") is True,
            "min mask at p=1 = %.6f" % oc.get("formula_mask_min_at_p1",
                                              float("nan")))

    overlaps = m60["total"]["layer_overlaps"]
    lo, hi = th["layer_overlap_ms"]
    add("layer_overlap", "all layer hand-overs overlap %.0f-%.0f ms" % (lo, hi),
        all(lo <= o["overlap_ms"] <= hi for o in overlaps),
        str([(o["from"] + "->" + o["to"], o["overlap_ms"]) for o in overlaps]))
    add("intro_slack", "intro ends within one 60fps frame of the last layer",
        abs(m60["total"]["intro_slack_ms"] or 0) <= 16.7,
        "intro slack=%s ms" % m60["total"]["intro_slack_ms"])

    pv = meta.get("preview", {})
    add("preview_formula",
        "preview render matches the independent Java-formula render",
        pv.get("max_abs_diff") is not None
        and pv["max_abs_diff"] <= th["preview_max_abs_diff"]
        and pv["mean_abs_diff"] <= th["preview_mean_abs_diff"],
        "max=%s mean=%s at t=%s" % (
            pv.get("max_abs_diff"), pv.get("mean_abs_diff"),
            pv.get("max_diff_t")))
    add("preview_constants",
        "preview timeline / feather / masks / per-layer curves match "
        "SplashView java",
        pv.get("constants_match") is True and pv.get("curve_match") is True,
        "mismatches=%s curves=%s" % (
            pv.get("constant_mismatches"), pv.get("curves")))
    fin = meta.get("final", {})
    add("final_full", "all four layers are fully drawn at INTRO_MS",
        fin.get("min_mask_at_intro") == 1.0,
        "min mask=%s" % fin.get("min_mask_at_intro"))
    add("final_artwork", "final frame matches assets-src/icon-512.png",
        fin.get("icon_mean_abs_diff") is not None
        and fin["icon_mean_abs_diff"] <= th["final_mean_abs_diff"],
        "mean=%s max=%s p99=%s" % (
            fin.get("icon_mean_abs_diff"), fin.get("icon_max_abs_diff"),
            fin.get("icon_p99_abs_diff")))
    add("formula", "16-bit decode + ColorMatrix alpha row (scale 0.96) + full "
        "branch + 8-bit detection",
        meta.get("formula", {}).get("ok") is True,
        "alpha row=%s errors=%s order_scale=%s" % (
            meta.get("formula", {}).get("alpha_row"),
            meta.get("formula", {}).get("alpha_row_errors"),
            meta.get("formula", {}).get("order_scale")))
    return checks


# --------------------------------------------------------------------------
# 图像辅助
# --------------------------------------------------------------------------
def crop_up(img, box, scale=2):
    c = img.crop(box)
    return c.resize((c.width * scale, c.height * scale), Image.NEAREST)


def sheet(tiles, cols, labels, path, gap=6, label_h=20,
          bg=(228, 228, 228), fg=(50, 50, 50)):
    if not tiles:
        return
    w, h = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new("RGB", (cols * w + (cols - 1) * gap,
                            rows * (h + label_h) + (rows - 1) * gap), bg)
    d = ImageDraw.Draw(out)
    for i, tile in enumerate(tiles):
        x = (i % cols) * (w + gap)
        y = (i // cols) * (h + label_h + gap)
        d.text((x + 4, y + 4), labels[i], fill=fg)
        out.paste(tile, (x, y + label_h))
    out.save(path)


def _nice_step(span, target):
    raw = span / max(1, target)
    mag = 10 ** np.floor(np.log10(raw)) if raw > 0 else 1
    for mult in (1, 2, 2.5, 5, 10):
        if raw <= mult * mag:
            return mult * mag
    return 10 * mag


def draw_chart(path, series, fps, cfg, title):
    W, H = 1500, 800
    ml, mr, mt, mb = 80, 230, 60, 60
    times = series["times"]
    delta = series["delta"]
    max_t = float(times[-1])
    max_y = max(float(delta["total"].max()), 1.0) * 1.12
    img = Image.new("RGB", (W, H), (250, 250, 250))
    d = ImageDraw.Draw(img)

    def X(t):
        return ml + (t / max_t) * (W - ml - mr)

    def Y(v):
        return H - mb - (v / max_y) * (H - mt - mb)

    step_y = _nice_step(max_y, 8)
    y = 0.0
    while y <= max_y:
        py = Y(y)
        d.line([(ml, py), (W - mr, py)], fill=(225, 225, 225))
        d.text((10, py - 6), "%d" % round(y), fill=(80, 80, 80))
        y += step_y
    step_x = 250.0 if max_t > 1500 else 100.0
    x = 0.0
    while x <= max_t:
        px = X(x)
        d.line([(px, mt), (px, H - mb)], fill=(235, 235, 235))
        d.text((px - 12, H - mb + 8), "%d" % round(x), fill=(80, 80, 80))
        x += step_x
    d.rectangle([ml, mt, W - mr, H - mb], outline=(120, 120, 120))
    d.text((ml + 10, 14), title, fill=(20, 20, 20))
    d.text((W - 150, H - 30), "t (ms)", fill=(80, 80, 80))
    d.text((10, mt - 26), "px*alpha / frame", fill=(80, 80, 80))

    series_spec = [
        ("total", (0, 0, 0), 3),
        ("infinity", (0, 90, 200), 2),
        ("word", (0, 150, 60), 2),
        ("swash", (230, 120, 0), 2),
        ("doodle", (150, 150, 150), 2),
        ("lefttop", (200, 0, 160), 2),
        ("leftarc", (120, 0, 120), 2),
    ]
    for key, color, width in series_spec:
        vals = delta.get(key)
        if vals is None:
            continue
        pts = [(X(float(t)), Y(float(v))) for t, v in zip(times, vals)]
        if len(pts) > 1:
            d.line(pts, fill=color, width=width)
    for key in LAYER_KEYS:
        px = X(cfg["start"][key])
        d.line([(px, mt), (px, H - mb)], fill=(210, 210, 210))
        d.text((px + 2, mt + 2), key, fill=(150, 150, 150))
    # 图例
    ly = mt + 20
    for key, color, width in series_spec:
        d.line([(W - mr + 12, ly + 6), (W - mr + 42, ly + 6)], fill=color,
               width=width)
        d.text((W - mr + 48, ly), key, fill=(40, 40, 40))
        ly += 22
    img.save(path)


def render_storyboard(model, path, times):
    tiles = []
    labels = []
    for t in times:
        frame = Image.fromarray(model.render(t))
        tiles.append(frame.resize((256, 256), Image.LANCZOS))
        labels.append("t = %d ms" % t)
    sheet(tiles, 6, labels, path)


def render_region_strip(model, fps, path, limit=None):
    times = []
    frame = 1000.0 / fps
    n = int(np.ceil((model.cfg["start"]["infinity"]
                     + model.cfg["duration"]["infinity"]) / frame)) + 2
    grid = np.arange(n + 1) * frame
    start = model.cfg["start"]["infinity"]
    dur = model.cfg["duration"]["infinity"]
    idx = window_indices(grid, start, dur)
    if limit:
        idx = idx[:limit]
    tiles = []
    labels = []
    for k in idx:
        t = float(grid[k])
        frame_img = Image.fromarray(model.render(t))
        tiles.append(crop_up(frame_img, CROP_BOX, 2))
        labels.append("t=%.0f  f=%d" % (t, k))
    sheet(tiles, 8, labels, path)
    return len(tiles)


def render_peak_strip(model, fps, peak_time, path, offsets=(-3, -2, -1, 0, 1, 2, 3, 4)):
    frame = 1000.0 / fps
    grid = np.arange(0, int(np.ceil((model.cfg["start"]["infinity"]
                                     + model.cfg["duration"]["infinity"]) / frame)) + 3) * frame
    k0 = int(np.argmin(np.abs(grid - peak_time)))
    tiles = []
    labels = []
    for off in offsets:
        k = k0 + off
        if k < 0 or k >= len(grid):
            continue
        t = float(grid[k])
        frame_img = Image.fromarray(model.render(t))
        tiles.append(crop_up(frame_img, CROP_BOX, 2))
        labels.append("peak%+d  t=%.0f ms" % (off, t))
    sheet(tiles, 8, labels, path)


# --------------------------------------------------------------------------
# 预览一致性
# --------------------------------------------------------------------------
def export_preview_root(root, ref):
    dest = os.path.join(root, "res", "drawable-nodpi")
    os.makedirs(dest, exist_ok=True)
    if ref:
        names = subprocess.check_output(
            ["git", "-C", REPO, "ls-tree", "-r", "--name-only", ref,
             "res/drawable-nodpi"]).decode().split()
    else:
        src_dir = os.path.join(REPO, "res", "drawable-nodpi")
        names = ["res/drawable-nodpi/" + n for n in os.listdir(src_dir)]
    for rel in names:
        with open(os.path.join(root, rel), "wb") as fh:
            fh.write(read_bytes(rel, ref))


def preview_check(out_dir, ref, cfg, model, order, layers):
    result = {"ok": False, "constant_mismatches": [], "curve": None,
              "constants_match": None, "curve_match": None}
    src = read_text("tools/render_preview.py", ref)
    root = os.path.join(out_dir, "preview_root")
    export_preview_root(root, ref)
    preview_file = os.path.join(root, "tools", "render_preview.py")
    ns = {"__name__": "verify_preview", "__file__": preview_file}
    try:
        exec(compile(src, preview_file, "exec"), ns)
    except Exception as exc:  # pragma: no cover - 诊断路径
        result["error"] = "exec preview failed: %r" % (exc,)
        return result

    # --- 常量 ---------------------------------------------------------
    mapping = [
        ("INTRO_MS", cfg["INTRO_MS"], ["INTRO_MS"]),
        ("DOODLE_START", cfg["DOODLE_START"], ["DOODLE_START"]),
        ("DOODLE_DURATION", cfg["DOODLE_DURATION"],
         ["DOODLE_DUR", "DOODLE_DURATION"]),
        ("INFINITY_START", cfg["INFINITY_START"], ["INFINITY_START"]),
        ("INFINITY_DURATION", cfg["INFINITY_DURATION"],
         ["INFINITY_DUR", "INFINITY_DURATION"]),
        ("WORD_START", cfg["WORD_START"], ["WORD_START"]),
        ("WORD_DURATION", cfg["WORD_DURATION"],
         ["WORD_DUR", "WORD_DURATION"]),
        ("SWASH_START", cfg["SWASH_START"], ["SWASH_START"]),
        ("SWASH_DURATION", cfg["SWASH_DURATION"],
         ["SWASH_DUR", "SWASH_DURATION"]),
        ("INFINITY_REVEAL_FEATHER", cfg["INFINITY_REVEAL_FEATHER"],
         ["INFINITY_FEATHER", "INFINITY_REVEAL_FEATHER"]),
    ]
    for java_name, expected, names in mapping:
        found = None
        for nm in names:
            if nm in ns:
                found = ns[nm]
                break
        if found is None:
            result["constant_mismatches"].append(
                "%s: missing in preview" % java_name)
        elif abs(float(found) - float(expected)) > 1e-6:
            result["constant_mismatches"].append(
                "%s: java=%s preview=%s" % (java_name, expected, found))
    for name, key in (("DOODLE_BOX", "doodle"), ("SWASH_BOX", "swash")):
        pv = ns.get(name)
        expected = cfg[name]
        if pv is None:
            result["constant_mismatches"].append("%s: missing" % name)
        elif len(pv) != 4 or any(abs(float(a) - float(b)) > 1e-6
                                 for a, b in zip(pv, expected)):
            result["constant_mismatches"].append(
                "%s: java=%s preview=%s" % (name, expected, list(pv)))
    pv_parts = ns.get("WORD_PARTS")
    if pv_parts is None:
        result["constant_mismatches"].append("WORD_PARTS: missing")
    else:
        jp = cfg["WORD_PARTS"]
        if len(pv_parts) != len(jp) or any(
                len(a) != len(b) or any(abs(float(x) - float(y)) > 1e-6
                                        for x, y in zip(a, b))
                for a, b in zip(jp, pv_parts)):
            result["constant_mismatches"].append(
                "WORD_PARTS differ (%d vs %d)" % (len(jp), len(pv_parts)))

    # --- 逐层曲线 --------------------------------------------------
    rev = ns.get("reveal")
    pv_base = None
    if callable(rev):
        try:
            probe = float(rev(cfg["DOODLE_START"] + 0.25 * cfg["DOODLE_DURATION"],
                              cfg["DOODLE_START"], cfg["DOODLE_DURATION"]))
            pv_base = "linear" if abs(probe - 0.25) < 0.01 else (
                "smoothstep" if abs(probe - 0.15625) < 0.01
                else "other:%.4f" % probe)
        except Exception as exc:  # pragma: no cover
            pv_base = "error:%r" % (exc,)
    # 无穷层外层的缓动包裹会以如下形式出现在
    # 源码中：<ease>(reveal(elapsed, INFINITY_START, ...))；对于线性模式，
    # 该包裹就是 infinity_mask 本身（无缓动）。
    pv_inf = pv_base
    pv_ease_name = None
    m_ease = re.search(
        r"([A-Za-z_]\w*)\s*\(\s*reveal\(\s*elapsed\s*,\s*INFINITY_START", src)
    if m_ease and m_ease.group(1) != "infinity_mask":
        pv_ease_name = m_ease.group(1)
        fn = ns.get(pv_ease_name)
        if callable(fn):
            try:
                probe = float(fn(0.25))
                pv_inf = "balanced" if abs(probe - 0.2125) < 0.002 else (
                    "smoothstep" if abs(probe - 0.15625) < 0.01 else (
                        "linear" if abs(probe - 0.25) < 0.01
                        else "other:%.4f" % probe))
            except Exception as exc:  # pragma: no cover
                pv_inf = "error:%r" % (exc,)
    pv_curves = {"doodle": pv_base, "infinity": pv_inf,
                 "word": pv_base, "swash": pv_base}
    result["curves"] = {
        "java": dict(cfg["curves"]),
        "preview": pv_curves,
        "preview_base_reveal": pv_base,
        "preview_infinity_ease": pv_ease_name,
    }
    result["curve"] = {"java": cfg["curve"], "preview": pv_inf}
    result["curve_match"] = all(
        pv_curves[k] == cfg["curves"][k] for k in LAYER_KEYS)
    result["constants_match"] = (len(result["constant_mismatches"]) == 0)

    # --- 解码检查 ------------------------------------------------------
    pv_order = ns.get("ORDER")
    if pv_order is not None:
        diff = np.abs(np.asarray(pv_order, dtype=np.float64)
                      - np.asarray(order, dtype=np.float64))
        result["order_decode_max_abs_diff"] = _round(float(diff.max()), 6)

    # --- 渲染检查 ------------------------------------------------------
    fn = ns.get("render_frame")
    if not callable(fn):
        result["error"] = "render_frame missing"
        return result
    params = inspect.signature(fn).parameters
    if "art_px" not in params or "canvas" not in params:
        result["error"] = "render_frame signature changed: %s" % (
            list(params),)
        return result
    worst = {"max_abs_diff": 0.0, "mean_abs_diff": 0.0, "max_diff_t": None}
    diffs = []
    for t in PREVIEW_SAMPLE_TIMES:
        try:
            pv_img = fn(t, art_px=512, canvas=(512, 512))
            pv_arr = np.array(pv_img.convert("RGB")).astype(np.int16)
        except Exception as exc:  # pragma: no cover
            result["error"] = "render_frame(%s) failed: %r" % (t, exc)
            return result
        mine = model.render(t).astype(np.int16)
        d = np.abs(pv_arr - mine)
        mean = float(d.mean())
        mx = int(d.max())
        diffs.append({"t": t, "mean_abs_diff": _round(mean, 4),
                      "max_abs_diff": mx,
                      "pixels_diff_gt2": _round(float((d > 2).mean()), 5)})
        if mx > worst["max_abs_diff"] or (
                mx == worst["max_abs_diff"] and mean > worst["mean_abs_diff"]):
            worst = {"max_abs_diff": mx, "mean_abs_diff": _round(mean, 4),
                     "max_diff_t": t}
    result["max_abs_diff"] = worst["max_abs_diff"]
    result["mean_abs_diff"] = worst["mean_abs_diff"]
    result["max_diff_t"] = worst["max_diff_t"]
    result["samples"] = diffs

    # --- 加载态：常量、支点、渲染公式 -----------
    lcfg = cfg.get("loading") or {}
    lp = {"ok": False, "constants_mismatch": [], "pivot": {},
          "pivot_match": None, "samples": []}
    fn_load = ns.get("render_loading_frame")
    if any(v is None for v in lcfg.values()) or not callable(fn_load):
        lp["error"] = "preview has no loading state (render_loading_frame / LOADING_*)"
        result["loading"] = lp
        return result
    for java_name, expected, names in (
            ("LOADING_DISSOLVE_MS", lcfg["LOADING_DISSOLVE_MS"],
             ["LOADING_DISSOLVE_MS"]),
            ("LOADING_MOVE_MS", lcfg["LOADING_MOVE_MS"], ["LOADING_MOVE_MS"]),
            ("LOADING_SPIN_PERIOD_MS", lcfg["LOADING_SPIN_PERIOD_MS"],
             ["LOADING_SPIN_PERIOD_MS"]),
            ("LOADING_INFINITY_SCALE", lcfg["LOADING_INFINITY_SCALE"],
             ["LOADING_INFINITY_SCALE"])):
        found = next((ns[nm] for nm in names if nm in ns), None)
        if found is None:
            lp["constants_mismatch"].append("%s missing in preview" % java_name)
        elif abs(float(found) - float(expected)) > 1e-6:
            lp["constants_mismatch"].append(
                "%s: java=%s preview=%s" % (java_name, expected, found))
    pv_pivot = ns.get("INFINITY_PIVOT")
    expected_pivot = cfg.get("asset_pivot")
    lp["pivot"] = {
        "preview": list(pv_pivot) if pv_pivot is not None else None,
        "asset": expected_pivot,
    }
    lp["pivot_match"] = bool(
        pv_pivot is not None and expected_pivot is not None
        and abs(float(pv_pivot[0]) - expected_pivot[0]) <= THRESHOLDS["loading_pivot_tol"]
        and abs(float(pv_pivot[1]) - expected_pivot[1]) <= THRESHOLDS["loading_pivot_tol"])
    worst_l = {"max_abs_diff": 0.0, "mean_abs_diff": 0.0, "max_diff_t": None}
    for t in LOADING_TIMES:
        try:
            pv_img = fn_load(t, art_px=512, canvas=(512, 512))
            pv_arr = np.array(pv_img.convert("RGB")).astype(np.int16)
        except Exception as exc:  # pragma: no cover
            lp["error"] = "render_loading_frame(%s) failed: %r" % (t, exc)
            result["loading"] = lp
            return result
        mine = render_loading_model(model, t, expected_pivot, art_px=512,
                                    canvas=(512, 512)).astype(np.int16)
        d = np.abs(pv_arr - mine)
        mean = float(d.mean())
        mx = int(d.max())
        lp["samples"].append({
            "t": t, "mean_abs_diff": _round(mean, 4), "max_abs_diff": mx,
            "pixels_diff_gt2": _round(float((d > 2).mean()), 5)})
        if mx > worst_l["max_abs_diff"] or (
                mx == worst_l["max_abs_diff"] and mean > worst_l["mean_abs_diff"]):
            worst_l = {"max_abs_diff": mx, "mean_abs_diff": _round(mean, 4),
                       "max_diff_t": t}
    lp["max_abs_diff"] = worst_l["max_abs_diff"]
    lp["mean_abs_diff"] = worst_l["mean_abs_diff"]
    lp["max_diff_t"] = worst_l["max_diff_t"]
    lp["ok"] = bool(
        not lp["constants_mismatch"] and lp["pivot_match"]
        and lp["max_abs_diff"] <= THRESHOLDS["loading_preview_max_abs_diff"]
        and lp["mean_abs_diff"] <= THRESHOLDS["loading_preview_mean_abs_diff"])
    result["loading"] = lp
    return result


# --------------------------------------------------------------------------
# 运行模式
# --------------------------------------------------------------------------
def run(args):
    out_dir = args.out_dir
    if not os.path.isabs(out_dir):
        out_dir = os.path.join(REPO, out_dir)
    os.makedirs(out_dir, exist_ok=True)
    ref = args.ref
    specs = {"ref": ref,
             "java": "src/cn/net/limitless/SplashView.java",
             "order": "res/drawable-nodpi/splash_infinity_order.png",
             "layers_dir": "res/drawable-nodpi",
             "preview": "tools/render_preview.py",
             "icon": "assets-src/icon-512.png"}

    java_text = read_text(specs["java"], ref)
    java_cfg = parse_java(java_text)
    if args.curve:
        java_cfg["curves"] = {k: args.curve for k in LAYER_KEYS}
        java_cfg["curve"] = args.curve
    if any(c not in ("linear", "smoothstep", "balanced")
           for c in java_cfg.get("curves", {}).values()) or not java_cfg.get("curves"):
        raise SystemExit("cannot detect per-layer curves in SplashView.java: "
                         "%r; pass --curve linear|smoothstep|balanced" % (
                             java_cfg.get("curve_detection"),))
    cfg = config_from_cfg(java_cfg)
    inf_cm = curve_metrics(cfg["curves"]["infinity"])
    fade_ms = cfg["feather"] * cfg["duration"]["infinity"] / inf_cm["max_slope"]
    easing = {
        "layers": {k: curve_metrics(cfg["curves"][k]) for k in LAYER_KEYS},
        "fade_ms": _round(fade_ms, 2),
        "fade_frames_60": _round(fade_ms * 0.06, 2),
        "fade_frames_120": _round(fade_ms * 0.12, 2),
    }

    order = load_order(ref)
    layers = load_layers(ref)
    model = Model(cfg, order["order"], layers)
    main_text = ""
    try:
        main_text = read_text("src/cn/net/limitless/MainActivity.java", ref)
    except Exception:
        pass
    load_consts = {}
    for name in LOADING_CONSTANTS:
        m = re.search(r"\b%s\s*=\s*(%s)[fFdDlL]?\s*;" % (
            re.escape(name), FLOAT_RE), java_text)
        load_consts[name] = float(m.group(1)) if m else None
    asset_pivot = compute_asset_pivot(layers)
    cfg["loading"] = load_consts
    cfg["asset_pivot"] = [asset_pivot[0], asset_pivot[1]]
    java_cfg["loading"] = load_consts
    java_cfg["asset_pivot"] = [asset_pivot[0], asset_pivot[1]]

    # ---- 公式 / 顺序图的一致性 ------------------------------
    # 图层墨迹互不相交（使逐帧总量可相加）
    ink = {key: layers[key]["rgba"][..., 3] > 0 for key in LAYER_KEYS}
    overlap = {}
    keys = list(LAYER_KEYS)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            overlap[keys[i] + "+" + keys[j]] = int(
                (ink[keys[i]] & ink[keys[j]]).sum())

    meta = {
        "label": args.label,
        "specs": specs,
        "java_config": cfg,
        "asset_pivot": [asset_pivot[0], asset_pivot[1]],
        "java_curve": java_cfg["curve"],
        "curves": dict(cfg["curves"]),
        "curve_detection": java_cfg.get("curve_detection"),
        "easing": easing,
        "layer_hashes": {k: layers[k]["sha256"] for k in LAYER_KEYS},
        "layer_ink_overlap_pixels": overlap,
        "order_meta": {
            "sha256": order["sha256"], "mode": order["mode"],
            "size": list(order["size"]),
            "high_precision": order["high_precision"],
        },
        "formula": {
            "matrix": java_cfg.get("matrix_check", {}),
            "has_full_branch": java_cfg.get("has_full_branch"),
            "has_16bit_decode": java_cfg.get("has_16bit_decode"),
            "has_high_precision_detect": java_cfg.get("has_high_precision_detect"),
            "matrix_reuse": java_cfg.get("matrix_reuse"),
        },
        "ease_coefficients": java_cfg.get("ease_coefficients"),
        "fps": {},
    }
    matrix = java_cfg.get("matrix_check", {})
    formula_ok = bool(
        matrix.get("ok")
        and java_cfg.get("has_full_branch")
        and java_cfg.get("has_16bit_decode")
        and java_cfg.get("has_high_precision_detect"))
    # 数值等价性：由 Java 源码求值得到的 ColorMatrix alpha 行
    # 必须在采样像素上与推导出的遮罩公式一致。
    rr = np.array([0.0, 1.0, 17.0, 123.0, 255.0])
    gg = np.array([0.0, 2.0, 99.0, 200.0, 255.0])
    numeric_ok = False
    if all(k in matrix for k in ("c_r", "c_g", "bias_p0", "bias_p1")):
        f = float(cfg["feather"])
        k_scale = float(matrix["order_scale"])
        ok_all = True
        for p in (0.0, 0.013, 0.5, 0.977, 1.0):
            a_java = np.clip(
                (matrix["c_r"] * rr + matrix["c_g"] * gg
                 + matrix["bias_p0"] + (matrix["bias_p1"] - matrix["bias_p0"]) * p)
                / 255.0, 0.0, 1.0)
            a_model = np.clip(
                (p - k_scale * (rr + gg / 256.0) / 255.0) / f, 0.0, 1.0)
            ok_all = ok_all and bool(np.abs(a_java - a_model).max() < 1e-9)
        numeric_ok = ok_all
    meta["formula"]["ok"] = formula_ok and numeric_ok
    meta["formula"]["numeric_equivalence"] = numeric_ok
    meta["formula"]["order_scale"] = java_cfg.get("order_scale")
    if matrix.get("alpha_row"):
        meta["formula"]["alpha_row"] = matrix["alpha_row"]
        meta["formula"]["alpha_row_errors"] = matrix.get("errors")
    meta["java_config"]["order_scale"] = java_cfg.get("order_scale", 1.0)

    # ---- 平滑播放头 / 步长上限 ------------------------------
    meta["playhead"] = playhead_report(model, java_text, args.fps)

    # ---- 串行页面加载 + 加载态 -------------------------
    meta["loading_parse"] = parse_loading(java_text, main_text)
    meta["serial_bytecode"] = serial_bytecode_report(ref)
    meta["loading"] = loading_report(model, java_text, main_text, args.fps,
                                     asset_pivot)

    # ---- 顺序图检查（与 fps 无关） -------------------------------
    meta["order"] = order_checks(order["order"],
                                 model.layers["infinity"]["alpha"],
                                 order, cfg["feather"],
                                 model.order_scale)

    # ---- 末帧 / 美术素材 -------------------------------------------
    final = model.render(cfg["intro_ms"])
    Image.fromarray(final).save(os.path.join(out_dir, "final_%s.png" % args.label))
    icon_rel = specs["icon"]
    try:
        icon = np.array(Image.open(io.BytesIO(read_bytes(icon_rel, ref))).convert("RGB"))
        if icon.shape[:2] == (ART, ART):
            diff = np.abs(final.astype(np.int16) - icon.astype(np.int16))
            meta["final"] = {
                "min_mask_at_intro": float(min(
                    float(model.mask(key, cfg["intro_ms"]).min())
                    for key in LAYER_KEYS)),
                "icon_mean_abs_diff": _round(float(diff.mean()), 3),
                "icon_max_abs_diff": int(diff.max()),
                "icon_p99_abs_diff": _round(float(np.percentile(diff, 99)), 2),
                "icon_pixels_diff_gt8_frac": _round(
                    float((diff > 8).any(axis=2).mean()), 5),
            }
        else:
            meta["final"] = {"min_mask_at_intro": float(min(
                float(model.mask(key, cfg["intro_ms"]).min())
                for key in LAYER_KEYS)),
                "icon_error": "icon shape %s" % (icon.shape,)}
    except Exception as exc:  # pragma: no cover
        meta["final"] = {"min_mask_at_intro": float(min(
            float(model.mask(key, cfg["intro_ms"]).min())
            for key in LAYER_KEYS)),
            "icon_error": repr(exc)}
    # 完整图层合成对比 icon，以区分动画与美术素材
    full = model.composite_full_layers()
    Image.fromarray(full).save(os.path.join(out_dir, "final_layers_%s.png" % args.label))
    try:
        icon = np.array(Image.open(io.BytesIO(read_bytes(icon_rel, ref))).convert("RGB"))
        diff = np.abs(full.astype(np.int16) - icon.astype(np.int16))
        meta["final"]["layers_vs_icon_mean_abs_diff"] = _round(
            float(diff.mean()), 3)
    except Exception:
        pass

    # ---- 预览一致性 ---------------------------------------------
    if not args.no_preview:
        meta["preview"] = preview_check(out_dir, ref, java_cfg, model,
                                        order["order"], layers)

    # ---- 各 fps 序列 + 分析 ---------------------------------------
    for fps in args.fps:
        series = compute_series(model, fps)
        fps_key = str(fps)
        res = analyze(model, series, fps, order)
        res["order"] = meta["order"]
        meta["fps"][fps_key] = res
        np.savez(
            os.path.join(out_dir, "frames_%s.npz" % fps_key),
            times=series["times"],
            delta_total=series["delta"]["total"],
            delta_doodle=series["delta"]["doodle"],
            delta_infinity=series["delta"]["infinity"],
            delta_word=series["delta"]["word"],
            delta_swash=series["delta"]["swash"],
            delta_lefttop=series["delta"]["lefttop"],
            delta_leftarc=series["delta"]["leftarc"],
            progress_doodle=series["progress"]["doodle"],
            progress_infinity=series["progress"]["infinity"],
            progress_word=series["progress"]["word"],
            progress_swash=series["progress"]["swash"],
        )
        with open(os.path.join(out_dir, "frames_%s.csv" % fps_key), "w",
                  newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["t_ms", "progress_infinity", "delta_total",
                        "delta_doodle", "delta_infinity", "delta_word",
                        "delta_swash", "delta_lefttop", "delta_leftarc"])
            for i, t in enumerate(series["times"]):
                w.writerow(["%.3f" % t,
                            "%.5f" % series["progress"]["infinity"][i],
                            "%.2f" % series["delta"]["total"][i],
                            "%.2f" % series["delta"]["doodle"][i],
                            "%.2f" % series["delta"]["infinity"][i],
                            "%.2f" % series["delta"]["word"][i],
                            "%.2f" % series["delta"]["swash"][i],
                            "%.2f" % series["delta"]["lefttop"][i],
                            "%.2f" % series["delta"]["leftarc"][i]])
        if not args.no_images:
            draw_chart(os.path.join(out_dir, "curves_%s_%s.png" % (args.label, fps_key)),
                       series, fps, cfg,
                       "%s  %s fps  new ink mass per frame" % (args.label, fps_key))

    # ---- 图像 -----------------------------------------------------------
    if not args.no_images:
        render_storyboard(model, os.path.join(
            out_dir, "storyboard_%s.png" % args.label), STORY_TIMES)
        render_region_strip(model, 60,
                            os.path.join(out_dir,
                                         "lefttop_60fps_%s.png" % args.label),
                            limit=None)
        cross_times = [700.0, 733.33, 750.0, 766.67, 783.33, 800.0, 816.67, 833.33]
        ctiles, clabels = [], []
        for ct in cross_times:
            ctiles.append(crop_up(Image.fromarray(model.render(ct)), CROSS_BOX, 2))
            clabels.append("%s t=%.1f ms" % (args.label, ct))
        sheet(ctiles, 8, clabels, os.path.join(
            out_dir, "crossing_60fps_%s.png" % args.label))
        # 峰值条带需要 60 fps 下的区域经过段峰值
        arc = meta["fps"].get("60", {}).get("regions", {}).get("leftarc", {})
        if arc:
            render_peak_strip(model, 60, arc["max_t"],
                              os.path.join(out_dir,
                                           "leftarc_peak_%s.png" % args.label))
        # 最终差异图（放大）留档
        try:
            icon = np.array(Image.open(io.BytesIO(read_bytes(icon_rel, ref))).convert("RGB"))
            diff = np.abs(final.astype(np.int16) - icon.astype(np.int16))
            amp = np.clip(diff * 8, 0, 255).astype(np.uint8)
            Image.fromarray(amp).save(os.path.join(
                out_dir, "final_diff_%s.png" % args.label))
        except Exception:
            pass

    # ---- 判定 + 报告 ------------------------------------------------
    meta["checks"] = evaluate(meta)
    with open(os.path.join(out_dir, "meta.json"), "w") as fh:
        json.dump(meta, fh, indent=1, default=_json_default)
    write_report(out_dir, meta)
    print_summary(meta, out_dir)
    return meta


def _json_default(obj):
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    return str(obj)


# --------------------------------------------------------------------------
# 报告
# --------------------------------------------------------------------------
def _f(v, nd=0):
    if v is None:
        return "-"
    if isinstance(v, float):
        return ("%%.%df" % nd) % v
    return str(v)


def residual_note(meta):
    """当前：120 fps 手写词完成帧峰值（已知残余，<=1.30x 无穷峰值）
    是唯一被接受的残余。"""
    notes = []
    m120 = meta["fps"].get("120", {})
    word = m120.get("layers", {}).get("word", {})
    inf = m120.get("layers", {}).get("infinity", {})
    if word.get("max") and inf.get("max") and word["max"] > inf["max"]:
        notes.append("120fps word completion-frame peak %.1f@%.1f ms = %.2fx "
                     "infinity peak %.1f (known residual, see README/AGENTS)" % (
                         word["max"], word.get("max_t", 0),
                         word["max"] / inf["max"], inf["max"]))
    return notes


def write_report(out_dir, meta):
    m60 = meta["fps"]["60"]
    m120 = meta["fps"]["120"]
    em = meta["easing"]
    oc = meta["order"]
    L = []
    L.append("# Splash pacing verification — %s" % meta["label"])
    L.append("")
    L.append("- per-layer curves: `%s` (detected from SplashView.java: %s)" % (
        meta["curves"], meta.get("curve_detection")))
    L.append("- order map sha256 `%s` (16-bit: %s); orderScale `%s`; "
             "feather `%s`." % (
                 meta["order_meta"]["sha256"],
                 meta["order_meta"]["high_precision"],
                 meta.get("formula", {}).get("order_scale"),
                 meta["java_config"]["feather"]))
    L.append("- layer hashes: `%s`." % ", ".join(
        "%s:%s" % (k, v[:10]) for k, v in meta["layer_hashes"].items()))
    L.append("- easing at peak: fade = %.2f ms = %.2f frames @60 / %.2f @" 
             "120 (F*duration/peak_slope)." % (
                 em["fade_ms"], em["fade_frames_60"], em["fade_frames_120"]))
    L.append("")
    L.append("## Checks")
    L.append("")
    L.append("| # | check | result | detail |")
    L.append("|---|-------|--------|--------|")
    for i, c in enumerate(meta["checks"], 1):
        L.append("| %d | %s | **%s** | %s |" % (
            i, c["name"], "PASS" if c["ok"] else "FAIL", c["detail"]))
    L.append("")
    for fps_key, m in (("60", m60), ("120", m120)):
        cont = m["continuity"]
        bl = cont["blobs"]
        adv = cont["advance"]
        cr = cont["crossing_run"]
        ease = cont["ease"]
        L.append("## %s fps" % fps_key)
        L.append("")
        L.append("- new-ink blobs (per frame, dn>%.2f, comp>=%.0f px): checked %d "
                 "frames; multi-blob: %s; zero-component: %s." % (
                     BLOB_DN_THR, BLOB_MIN_MASS, bl["checked_frames"],
                     [(x["t"], x["mass"], x["components"],
                       [[b["mass"], b["x"], b["y"]] for b in x["blobs"]])
                      for x in bl["multi_frames"]],
                     bl["zero_component_frames"]))
        st = adv.get("steady", {})
        cw = adv.get("crossing", {})
        L.append("- centroid advance: steady %.0f-%.0f ms n=%s, min %s max %s "
                 "median %s, max/median %s, max local ratio %s @%s ms (%.2f vs "
                 "neighbour median %.2f); crossing 600-900 ms range %s px, "
                 "max/min %s, local ratio %s @%s ms." % (
                     adv["steady_window"][0], adv["steady_window"][1],
                     st.get("n"), st.get("min"), st.get("max"),
                     st.get("median"), st.get("max_over_median"),
                     st.get("max_local_ratio"), st.get("max_local_t"),
                     st.get("max_local_value", 0),
                     st.get("max_local_neighbour_median", 0),
                     adv.get("crossing_range"), cw.get("max_over_min"),
                     cw.get("max_local_ratio"), cw.get("max_local_t")))
        L.append("- centroid advance series (t ms, px): %s" % (
            [[x[0], x[1]] for x in adv.get("series", [])]))
        main = cr.get("main") or {}
        L.append("- crossing disc per frame: main run %s frames %s-%s ms, "
                 "total %s, peak %s (share %s); series 690-840 ms: %s; pre-700 "
                 "%s px; all runs: %s." % (
                     main.get("frames"), main.get("start_t"),
                     main.get("end_t"), main.get("total"), main.get("peak"),
                     main.get("peak_share"), cr.get("series_690_840"),
                     cr["pre700_mass"],
                     [[x["start_t"], x["end_t"], x["frames"], x["total"]]
                      for x in cr["runs"]]))
        L.append("- infinity mass: first6 %s; peak %s @%s ms (analytic %s, "
                 "ratio %s); last6 %s; unimodal up=%s down=%s; local ratio "
                 "max %s @%s / min %s @%s (frames >=25%% peak)." % (
                     ease["first6"], cont["peak"], cont["peak_t"],
                     ease["expected_peak"], ease["peak_over_expected"],
                     ease["last6"], ease["unimodal_up"], ease["unimodal_down"],
                     ease["local_max_ratio"], ease["local_max_t"],
                     ease["local_min_ratio"], ease["local_min_t"]))
        L.append("- infinity fade: first active t=%s ms mass=%s; last active "
                 "t=%s ms mass=%s; trailing gap %s ms; fade at peak %.2f ms = "
                 "%.2f frames." % (
                     cont["first_active_t"], ease["first_active_mass"],
                     cont["last_active_t"], ease["last_active_mass"],
                     ease["trailing_ms_after_last_active"], ease["fade_ms"],
                     ease["fade_frames"]))
        tot = m["total"]
        L.append("- whole film: first ink %s ms, last ink %s ms, head dead %s, "
                 "tail dead %s, longest dead run %s ms; total peak %s px @%s ms; "
                 "layer overlaps %s; intro slack %s ms." % (
                     tot.get("first_ink_t"), tot.get("last_ink_t"),
                     tot.get("head_dead_ms"), tot.get("tail_dead_ms"),
                     tot.get("longest_dead_run_ms"), tot.get("max"),
                     tot.get("max_t"),
                     [(o["from"] + "->" + o["to"], o["overlap_ms"])
                      for o in tot["layer_overlaps"]],
                     tot.get("intro_slack_ms")))
        L.append("")
        L.append("| layer | frames | mean | max (t ms) | first | last |")
        L.append("|---|---|---|---|---|---|")
        for key in ("doodle", "infinity", "word", "swash"):
            st2 = m["layers"][key]
            L.append("| %s | %s | %s | %s (%s) | %s | %s |" % (
                key, st2.get("frames"), _f(st2.get("mean"), 1),
                _f(st2.get("max"), 1), _f(st2.get("max_t"), 1),
                st2.get("first3", [])[:1], st2.get("last3", [])[-1:]))
        L.append("")
    L.append("## Order map / crossing geometry")
    L.append("")
    L.append("- ink mass %s px; 1%% order bins: cv %s, max/mean %s, min/max %s; "
             "mass(order=0) %s px; mass(scale*order+feather>1) %s px." % (
                 _f(oc["ink_mass_px"], 1), oc["bins"]["cv"],
                 oc["bins"]["max_over_mean"], oc["bins"]["max_mean"] if False else
                 ("%s..%s" % (oc["bins"]["min_mass"], oc["bins"]["max_mass"])),
                 _f(oc["mass_order_zero"], 1), _f(oc["mass_tail_clipped"], 1)))
    c = oc["crossing"]
    L.append("- crossing disc r<=17: ink %s px; order %.3f..%.3f; pre-drawn "
             "(order<=%.2f) %s px (%.1f%%); return pass (order>0.30) %s px; "
             "p=1 formula min mask %.6f." % (
                 c["ink_mass"], c["order_min"], c["order_max"],
                 c["pre_drawn_order_le"], c["pre_drawn_mass"],
                 100 * (c["pre_drawn_frac"] or 0),
                 c["return_pass_mass_order_gt_0p30"],
                 oc.get("formula_mask_min_at_p1", float("nan"))))
    L.append("- NE arm late gap: %s px (box %s, order>%.2f); start cap "
             "(order<=0.05) mass %s px centroid %s on NE arm: %s." % (
                 oc["ne_gap"]["late_mass"], oc["ne_gap"]["box"],
                 oc["ne_gap"]["order_gt"], oc["start_cap"]["mass"],
                 oc["start_cap"]["centroid"], oc["start_cap"]["on_ne_arm"]))
    L.append("- halo zero-ring pixels %s; raw mode %s; alpha all 255 %s; B all "
             "zero %s; R==G %s." % (
                 oc["halo_zero_ring_pixels"], oc["raw"]["mode"],
                 oc["raw"]["alpha_all_255"], oc["raw"]["blue_all_zero"],
                 oc["raw"]["green_equals_red"]))
    L.append("")
    pv = meta.get("preview", {})
    L.append("## Preview consistency & final frame")
    L.append("")
    L.append("- preview vs independent render: max abs diff %s, mean %s at "
             "t=%s ms; constants match %s (%s); curves match %s %s; order "
             "decode max diff %s." % (
                 pv.get("max_abs_diff"), pv.get("mean_abs_diff"),
                 pv.get("max_diff_t"), pv.get("constants_match"),
                 pv.get("constant_mismatches"), pv.get("curve_match"),
                 pv.get("curves"), pv.get("order_decode_max_abs_diff")))
    fin = meta.get("final", {})
    L.append("- min layer mask at INTRO_MS %s; final vs icon-512 mean %s, max "
             "%s, p99 %s; four full layers vs icon mean %s." % (
                 fin.get("min_mask_at_intro"), fin.get("icon_mean_abs_diff"),
                 fin.get("icon_max_abs_diff"), fin.get("icon_p99_abs_diff"),
                 fin.get("layers_vs_icon_mean_abs_diff")))
    L.append("")
    ph = meta.get("playhead", {})
    par = ph.get("parse", {})
    L.append("## Smooth playhead / step cap")
    L.append("")
    L.append("- parsed constants: %s; errors: %s; signature: %s." % (
        par.get("constants"), par.get("errors"), par.get("signature")))
    L.append("- lifecycle follows playheadMs: %s." % (par.get("follow"),))
    for fps_key in ("60", "120"):
        sm = ph.get("smooth", {}).get(fps_key, {})
        L.append("- smooth %s fps: playhead==wall clock=%s; phases=%s; "
                 "frames/phase=%s; mismatches=%s." % (
                     fps_key, sm.get("playhead_equals_wall_clock"),
                     len(sm.get("phases", [])), sm.get("frames_per_phase"),
                     sm.get("mismatches")))
    for name, d in ph.get("drops", {}).items():
        old = d.get("old") or {}
        new = d.get("new") or {}
        L.append("- drop %s: interval %s ms; old step %s, mass %sx, adv %sx, "
                 "blobs %s; new step %s, mass %sx, adv %sx, blobs %s; "
                 "extension %s ms (swallowed %s ms)." % (
                     name, new.get("interval_ms", old.get("interval_ms")),
                     old.get("step_ms"), old.get("mass_over_neighbour_median"),
                     old.get("adv_ratio"), old.get("delayed_blobs"),
                     new.get("step_ms"), new.get("mass_over_neighbour_median"),
                     new.get("adv_ratio"), new.get("delayed_blobs"),
                     d.get("finish_extension_ms"), d.get("swallowed_ms")))
    st = ph.get("stall", {})
    if st:
        L.append("- long stall: %s; old step %s mass %sx adv %sx; new step %s "
                 "mass %sx adv %sx; ring unchanged=%s (nominal %s->%s)." % (
                     st.get("scene"), (st.get("old") or {}).get("step_ms"),
                     (st.get("old") or {}).get("mass_over_neighbour_median"),
                     (st.get("old") or {}).get("adv_ratio"),
                     (st.get("new") or {}).get("step_ms"),
                     (st.get("new") or {}).get("mass_over_neighbour_median"),
                     (st.get("new") or {}).get("adv_ratio"),
                     st.get("ring_unchanged"),
                     (st.get("ring_before") or {}).get("nominal"),
                     (st.get("ring_after") or {}).get("nominal")))
    for fps_key, w in ph.get("warmup", {}).items():
        L.append("- warm-up %s fps: early drop step %s ms, late drop step %s ms." % (
            fps_key, (w.get("early") or {}).get("step_ms"),
            (w.get("late") or {}).get("step_ms")))
    pz = ph.get("pause", {})
    if pz:
        L.append("- pause/resume: before pause %s ms; first draw after resume "
                 "elapsed %s ms; paused did not advance=%s; after-resume "
                 "step==dt=%s; finish=%s (expected %s)." % (
                     pz.get("before_pause"),
                     (pz.get("first_draw_after_resume") or {}).get("elapsed"),
                     pz.get("paused_did_not_advance"),
                     pz.get("after_resume_step_equals_dt"),
                     pz.get("finish_wall"), pz.get("expected_finish_wall")))
    L.append("- remaining: %s." % (ph.get("remaining"),))
    L.append("")
    L.append("## Files")
    L.append("")
    L.append("`meta.json`, `frames_60.csv`, `frames_120.csv`, `curves_*`, "
             "`lefttop_60fps_*.png`, `crossing_60fps_*.png`, "
             "`storyboard_*.png`, `final_*.png`.")
    with open(os.path.join(out_dir, "report_%s.md" % meta["label"]), "w") as fh:
        fh.write("\n".join(L) + "\n")


def print_summary(meta, out_dir):
    print("== %s ==" % meta["label"])
    for c in meta["checks"]:
        print("  [%s] %s — %s" % ("PASS" if c["ok"] else "FAIL",
                                  c["name"], c["detail"]))
    print("  wrote", out_dir)


# --------------------------------------------------------------------------
# 对比模式
# --------------------------------------------------------------------------
def _load_meta(out_dir):
    with open(os.path.join(out_dir, "meta.json")) as fh:
        return json.load(fh)


def _assets_for(meta):
    specs = meta["specs"]
    ref = specs["ref"]
    order = load_order(ref)
    layers = load_layers(ref)
    model = Model(meta["java_config"], order["order"], layers)
    return order, layers, model


def _peak_info(meta, fps=60):
    m = meta["fps"][str(fps)]
    arc = m["regions"]["leftarc"]
    return arc["max_t"], arc


def compare(old_dir, new_dir, args):
    old_meta = _load_meta(old_dir)
    new_meta = _load_meta(new_dir)
    out_dir = args.out_dir
    if not os.path.isabs(out_dir):
        out_dir = os.path.join(REPO, out_dir)
    os.makedirs(out_dir, exist_ok=True)
    old_order, old_layers, old_model = _assets_for(old_meta)
    new_order, new_layers, new_model = _assets_for(new_meta)

    # --- 60 fps 下的交叉点 / 右环下部条带 ----------------------
    cross_times = [700.0, 733.33, 750.0, 766.67, 783.33, 800.0, 816.67, 833.33]
    tiles, labels = [], []
    for tag, model in (("old", old_model), ("new", new_model)):
        for ct in cross_times:
            tiles.append(crop_up(Image.fromarray(model.render(ct)), CROSS_BOX, 2))
            labels.append("%s t=%.1f" % (tag, ct))
    sheet(tiles, len(cross_times), labels,
          os.path.join(out_dir, "crossing_60fps_old_vs_new.png"))

    # 完整左顶条带留档（旧 vs 新风格）
    def strip_tiles(model):
        frame = 1000.0 / 60.0
        grid = np.arange(0, int(np.ceil((model.cfg["start"]["infinity"]
                                         + model.cfg["duration"]["infinity"]) / frame)) + 3) * frame
        idx = window_indices(grid, model.cfg["start"]["infinity"],
                             model.cfg["duration"]["infinity"])
        tt, ll = [], []
        for k in idx:
            t = float(grid[k])
            tt.append(crop_up(Image.fromarray(model.render(t)), CROP_BOX, 2))
            ll.append("t=%.0f" % t)
        return tt, ll
    ot, ol = strip_tiles(old_model)
    nt, nl = strip_tiles(new_model)
    sheet(ot, 8, ol, os.path.join(out_dir, "lefttop_60fps_old.png"))
    sheet(nt, 8, nl, os.path.join(out_dir, "lefttop_60fps_new.png"))

    # --- 对比报告 ------------------------------------------------
    L = []
    L.append("# old baseline vs new infinity continuity — independent verifier")
    L.append("")
    L.append("- old: %s curves `%s`, order `%s`, feather %s." % (
        old_meta["label"], old_meta["curves"],
        old_meta["order_meta"]["sha256"][:16],
        old_meta["java_config"]["feather"]))
    L.append("- new: %s curves `%s`, order `%s`, feather %s." % (
        new_meta["label"], new_meta["curves"],
        new_meta["order_meta"]["sha256"][:16],
        new_meta["java_config"]["feather"]))
    L.append("")

    def cell(meta, fps, path):
        cur = meta["fps"][fps]
        for part in path.split("."):
            if cur is None:
                return None
            cur = cur.get(part) if isinstance(cur, dict) else None
        return cur

    rows = [
        ("new-ink blobs: multi-blob frames (mass>=25)", "continuity.blobs.multi_frames",
         lambda v: "%d (%s)" % (len(v), [(x["t"], x["mass"], x["components"])
                                         for x in v])),
        ("centroid advance steady: min..max px/frame", "continuity.advance.steady",
         lambda v: "%s..%s (max/median %s)" % (v.get("min"), v.get("max"),
                                               v.get("max_over_median"))),
        ("centroid advance steady: max local ratio", "continuity.advance.steady",
         lambda v: "%s @%s ms" % (v.get("max_local_ratio"), v.get("max_local_t"))),
        ("crossing 600-900 ms advance range", "continuity.advance.crossing_range",
         lambda v: str(v)),
        ("crossing 600-900 ms advance max/min", "continuity.advance.crossing",
         lambda v: "%s; local ratio %s" % (v.get("max_over_min"),
                                           v.get("max_local_ratio"))),
        ("crossing disc main run", "continuity.crossing_run.main",
         lambda v: "%s frames %s-%s ms, total %s, peak %s (share %s)" % (
             v.get("frames"), v.get("start_t"), v.get("end_t"), v.get("total"),
             v.get("peak"), v.get("peak_share")) if v else None),
        ("crossing per-frame 690-840 ms", "continuity.crossing_run.series_690_840",
         lambda v: str(v)),
        ("crossing pre-700 ms mass", "continuity.crossing_run.pre700_mass",
         lambda v: str(v)),
        ("infinity peak (analytic / ratio)", "continuity.ease",
         lambda v: "expected %s, ratio %s" % (
             v.get("expected_peak"), v.get("peak_over_expected"))),
        ("unimodal up/down", "continuity.ease",
         lambda v: "%s / %s" % (v.get("unimodal_up"), v.get("unimodal_down"))),
        ("local ratio max / min (>=25% peak)", "continuity.ease",
         lambda v: "%s @%s / %s @%s" % (
             v.get("local_max_ratio"), v.get("local_max_t"),
             v.get("local_min_ratio"), v.get("local_min_t"))),
        ("first6 masses", "continuity.ease",
         lambda v: str(v.get("first6"))),
        ("last6 masses", "continuity.ease",
         lambda v: str(v.get("last6"))),
        ("fade at peak frames @60/120", "continuity.ease",
         lambda v: "%.2f / %.2f" % (v.get("fade_frames"),
                                    v.get("fade_frames") * 2)),
        ("word/swash/doodle peaks < infinity peak", "layers",
         lambda v: "inf=%s word=%s swash=%s doodle=%s" % (
             v.get("infinity", {}).get("max"), v.get("word", {}).get("max"),
             v.get("swash", {}).get("max"), v.get("doodle", {}).get("max"))),
    ]
    for title, path, fmt in rows:
        L.append("### %s" % title)
        L.append("")
        L.append("| fps | old | new |")
        L.append("|---|---|---|")
        for fps in ("60", "120"):
            ov = cell(old_meta, fps, path)
            nv = cell(new_meta, fps, path)
            try:
                o_txt = fmt(ov) if ov is not None else "-"
            except Exception:
                o_txt = str(ov)
            try:
                n_txt = fmt(nv) if nv is not None else "-"
            except Exception:
                n_txt = str(nv)
            L.append("| %s | %s | %s |" % (fps, o_txt, n_txt))
        L.append("")

    # 静态顺序图层面比较
    L.append("### order-map crossing / NE / start (static)")
    L.append("")
    L.append("| metric | old | new |")
    L.append("|---|---|---|")
    oo = old_meta["order"]
    nn = new_meta["order"]
    pairs = [
        ("crossing disc ink mass", lambda o: o["crossing"]["ink_mass"]),
        ("crossing disc order range", lambda o: "%.3f..%.3f" % (
            o["crossing"]["order_min"], o["crossing"]["order_max"])),
        ("crossing pre-drawn (order<=0.10)", lambda o: o["crossing"]["pre_drawn_mass"]),
        ("crossing return pass (order>0.30)", lambda o: o["crossing"]["return_pass_mass_order_gt_0p30"]),
        ("NE late gap mass", lambda o: o["ne_gap"]["late_mass"]),
        ("start cap centroid", lambda o: str(o["start_cap"]["centroid"])),
        ("start on NE arm", lambda o: str(o["start_cap"]["on_ne_arm"])),
        ("1% bin cv", lambda o: o["bins"]["cv"]),
        ("p=1 formula min mask", lambda o: "%.6f" % o["formula_mask_min_at_p1"]),
    ]
    for name, fn in pairs:
        L.append("| %s | %s | %s |" % (name, fn(oo), fn(nn)))
    L.append("")
    L.append("## New-version verdict")
    L.append("")
    L.append("| check | result | detail |")
    L.append("|---|---|---|")
    fails = 0
    for c in new_meta["checks"]:
        if not c["ok"]:
            fails += 1
        L.append("| %s | **%s** | %s |" % (
            c["name"], "PASS" if c["ok"] else "FAIL", c["detail"]))
    L.append("")
    L.append("New version: **%s** (%d failed checks)." % (
        "PASS" if fails == 0 else "NOT PASSED", fails))
    L.append("")
    L.append("Old-version checks (baseline, expected to fail the new continuity "
             "checks): %d/%d failed." % (
                 sum(1 for c in old_meta["checks"] if not c["ok"]),
                 len(old_meta["checks"])))
    for c in old_meta["checks"]:
        if not c["ok"]:
            L.append("- FAIL [%s] %s — %s" % (c["id"], c["name"], c["detail"]))
    L.append("")
    L.append("## Images")
    L.append("")
    L.append("- `crossing_60fps_old_vs_new.png`: crop x250-490,y150-330 at "
             "700/733/750/767/783/800/817/833 ms; old on top row, new below.")
    L.append("- `lefttop_60fps_old.png`, `lefttop_60fps_new.png`.")
    L.append("")
    with open(os.path.join(out_dir, "compare_report.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    with open(os.path.join(out_dir, "compare_checks.json"), "w") as fh:
        json.dump({"old": old_meta["checks"], "new": new_meta["checks"]},
                  fh, indent=1, default=_json_default)
    print("new verdict:", "PASS" if fails == 0 else "NOT PASSED",
          "(%d failed)" % fails)
    print("wrote comparison to", out_dir)
    return fails


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ref", default=None,
                    help="git ref to read SplashView, order map, layers and "
                         "preview from (e.g. HEAD); default: working tree")
    ap.add_argument("--label", default=None, help="label for files/reports")
    ap.add_argument("--out-dir", default="scratch/verify")
    ap.add_argument("--fps", default="60,120",
                    help="comma separated frame rates (default 60,120)")
    ap.add_argument("--curve", choices=("linear", "smoothstep", "balanced"),
                    default=None,
                    help="override auto-detected reveal curve")
    ap.add_argument("--no-preview", action="store_true")
    ap.add_argument("--no-images", action="store_true")
    ap.add_argument("--compare", nargs=2, metavar=("OLD_DIR", "NEW_DIR"),
                    help="compare two already-verified out dirs")
    ap.add_argument("--compare-out", default=None,
                    help="output dir for --compare (default: --out-dir)")
    args = ap.parse_args()

    if args.compare:
        old_dir, new_dir = args.compare
        if not os.path.isabs(old_dir):
            old_dir = os.path.join(REPO, old_dir)
        if not os.path.isabs(new_dir):
            new_dir = os.path.join(REPO, new_dir)
        args.out_dir = args.compare_out or args.out_dir
        sys.exit(1 if compare(old_dir, new_dir, args) else 0)

    if not args.label:
        ap.error("--label is required unless --compare is used")
    args.fps = [int(x) for x in args.fps.split(",") if x.strip()]
    run(args)


if __name__ == "__main__":
    main()
