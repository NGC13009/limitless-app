#!/usr/bin/env python3
"""校验全面屏窗口与页面 inset 内边距。

主界面现在绘制在透明的状态栏和导航栏之后，使页面背景铺满整个屏幕；网页
还会获得额外的顶部和底部内边距，让首尾内容避开难以点击的状态栏 / 手势 /
导航区域：

  1. MainActivity 启用全面屏（API 30 使用 setDecorFitsSystemWindows(false)；
     旧版使用 SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | LAYOUT_HIDE_NAVIGATION），
     将两条系统栏设为透明（包括关闭对比度强制），延伸进显示挖孔区域，监听
     systemBars + displayCutout 四边 insets，让进度条保持在状态栏下方，
     为错误页、抽屉内容和悬浮按钮加上避开所有安全边缘的内边距，把页面 insets
     传入 WebView（页面提交、页面完成、insets 变化、配置/宽度变化时）。传给
     子视图的 insets 清零系统栏和挖孔（Insets.NONE，不消费），并把 IME insets
     原样留给 WebView 自己调整可视视口；不能在键盘弹出时缩小 WebView，否则
     Chromium 会收起键盘。
  2. FloatingBallView 把静止与拖动位置都夹在四个安全 inset 之间。
  3. PageInsetScript（用 javac 从实际源码编译）生成脚本，其执行结果在 Node
     中针对一个小型 DOM 模拟环境验证。顶部/底部安全带是 body 上随文档流动的
     白色 CSS 边框（因此会随页面滚走，不存在固定的原生覆盖层），左右系统
     inset 仍作为 body 内边距。文档顶部另有一个绝对定位的白色遮罩层
     （z-index 为 2147483647），盖住任何向上溢出到白带内的页面内容（例如
     过大的页头 logo），并随文档一起滚动。场景包括：响应式视口（k=1）、
     宽回退视口（360 dp 窗口上的 980 CSS px）、横屏/侧边导航/挖孔时的侧边
     insets、重复更新保留原始 body 内边距、body 被替换（先移除旧的注入
     <style> 再采样其自身内边距）、缺少 body 与窗口宽度为零时的回退。脚本
     同时写 style 元素与内联 !important 的边框/内边距，并设置 scroll-padding
     让锚点避开系统栏。

在项目根目录运行：
    python3 tools/verify_edge_to_edge.py
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "cn" / "net" / "limitless"
MAIN = SRC / "MainActivity.java"
BALL = SRC / "FloatingBallView.java"
LAYOUT = ROOT / "res" / "layout" / "activity_main.xml"
SCRIPT_SOURCE = SRC / "PageInsetScript.java"
HARNESS = ROOT / "tools" / "edge_inset_harness.js"

CHECKS = []


def check(name, condition, detail=""):
    CHECKS.append((name, bool(condition), detail))


def read_text(path):
    return path.read_text(encoding="utf-8")


def compile_page_inset_script(workdir, left_dp, top_dp, right_dp, bottom_dp, window_dp):
    """编译 PageInsetScript 和一个很小的打印器（来自真实源码），
    返回某一组数值生成的 JavaScript。"""
    pkg_dir = workdir / "cn" / "net" / "limitless"
    classes = workdir / "classes"
    if not classes.exists():
        pkg_dir.mkdir(parents=True, exist_ok=True)
        printer = pkg_dir / "PrintScripts.java"
        printer.write_text(
            "package cn.net.limitless;\n"
            "public class PrintScripts {\n"
            "    public static void main(String[] args) {\n"
            "        float left = Float.parseFloat(args[0]);\n"
            "        float top = Float.parseFloat(args[1]);\n"
            "        float right = Float.parseFloat(args[2]);\n"
            "        float bottom = Float.parseFloat(args[3]);\n"
            "        float window = Float.parseFloat(args[4]);\n"
            "        System.out.print(PageInsetScript.build(left, top, right, bottom, window));\n"
            "    }\n"
            "}\n",
            encoding="utf-8",
        )
        classes.mkdir()
        subprocess.run(
            [
                "javac",
                "--release",
                "8",
                "-encoding",
                "UTF-8",
                "-d",
                str(classes),
                str(SCRIPT_SOURCE),
                str(printer),
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    result = subprocess.run(
        [
            "java",
            "-cp",
            str(classes),
            "cn.net.limitless.PrintScripts",
            "%.2f" % left_dp,
            "%.2f" % top_dp,
            "%.2f" % right_dp,
            "%.2f" % bottom_dp,
            "%.2f" % window_dp,
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return result.stdout.decode("utf-8")


def run_harness(scenario):
    result = subprocess.run(
        ["node", str(HARNESS)],
        input=json.dumps(scenario).encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    return json.loads(result.stdout.decode("utf-8"))


def css_number(value):
    match = re.match(r"^(-?[0-9.]+)px$", value or "")
    return float(match.group(1)) if match else None


def style_number(text, prop):
    match = re.search(r"(?:^|[;{])%s:\s*(-?[0-9.]+)px" % re.escape(prop), text or "")
    return float(match.group(1)) if match else None


def close(a, b, tol=1e-3):
    return a is not None and b is not None and abs(a - b) <= tol


def css_border_width(value):
    match = re.match(r"^([0-9.]+)px\s+solid\s+#ffffff$", value or "")
    return float(match.group(1)) if match else None


def px_value(value):
    match = re.match(r"^(-?[0-9.]+)px$", value or "")
    return float(match.group(1)) if match else None


def shield_checks(r, index, expected_height, label):
    shield = r[index]["shield"]
    check(label + ": top shield covers the band at max z-index above the page",
          shield is not None
          and r[index]["shieldId"] == "__limitless_app_top_edge"
          and r[index]["shieldHidden"] == "true"
          and shield.get("position") == "absolute"
          and shield.get("top") == "0"
          and shield.get("left") == "0"
          and shield.get("right") == "0"
          and shield.get("background") == "#ffffff"
          and shield.get("z-index") == "2147483647"
          and shield.get("display") == "block"
          and close(px_value(shield.get("height")), expected_height),
          "shield=%s" % (shield,))


def dynamic_checks(workdir):
    def script(left, top, right, bottom, window):
        return compile_page_inset_script(workdir, left, top, right, bottom, window)

    # 1) 响应式视口：k = 1。顶部/底部边距变成白色边框，
    #    原始 body 内边距保持不变，左右 insets 只加到 padding 上。
    s1 = script(0, 56, 0, 36, 360)
    s2 = script(0, 40, 0, 24, 360)
    result = run_harness({
        "innerWidth": 360,
        "initialLeft": 0,
        "initialTop": 10,
        "initialRight": 0,
        "initialBottom": 20,
        "steps": [
            {"script": s1},
            {"script": s2},
        ],
    })
    r = result["results"]
    check("responsive: no JS errors", result["lastError"] is None and all(x["error"] is None for x in r))
    check("responsive: top/bottom become white borders 56/36; padding stays original 10/20",
          css_border_width(r[0]["inline"]["border-top"]) == 56.0
          and css_border_width(r[0]["inline"]["border-bottom"]) == 36.0
          and close(css_number(r[0]["inline"]["padding-top"]), 10.0)
          and close(css_number(r[0]["inline"]["padding-bottom"]), 20.0),
          "inline=%s" % (r[0]["inline"],))
    check("responsive: second call sets borders 40/24 and original padding again (not accumulated)",
          css_border_width(r[1]["inline"]["border-top"]) == 40.0
          and css_border_width(r[1]["inline"]["border-bottom"]) == 24.0
          and close(css_number(r[1]["inline"]["padding-top"]), 10.0)
          and close(css_number(r[1]["inline"]["padding-bottom"]), 20.0),
          "inline=%s" % (r[1]["inline"],))
    check("responsive: all six inline properties carry important priority",
          all(r[1]["priority"].get(prop) == "important" for prop in (
              "padding-left", "padding-top", "padding-right", "padding-bottom",
              "border-top", "border-bottom")))
    check("responsive: style text carries padding 10/20, white borders 56/36 and scroll padding",
          close(style_number(r[0]["styleText"], "padding-top"), 10.0)
          and close(style_number(r[0]["styleText"], "padding-bottom"), 20.0)
          and close(style_number(r[0]["styleText"], "border-top"), 56.0)
          and close(style_number(r[0]["styleText"], "border-bottom"), 36.0)
          and "solid #ffffff" in r[0]["styleText"]
          and close(style_number(r[0]["styleText"], "scroll-padding-top"), 56.0)
          and close(style_number(r[0]["styleText"], "scroll-padding-bottom"), 36.0),
          r[0]["styleText"])
    check("responsive: style element is created once and reused",
          all(x["styleId"] == "__limitless_app_edge_insets" for x in r)
          and r[-1]["styleCount"] == 1,
          "styleCount=%s" % r[-1]["styleCount"])
    shield_checks(r, 0, 56.0, "responsive first call")
    shield_checks(r, 1, 40.0, "responsive second call")
    check("responsive: top shield element is created once and reused, updated in height",
          r[0]["shieldCount"] == 1 and r[1]["shieldCount"] == 1)
    check("responsive: state remembers original body padding 0/10/0/20",
          r[-1]["state"] is not None
          and close(r[-1]["state"]["left"], 0.0) and close(r[-1]["state"]["top"], 10.0)
          and close(r[-1]["state"]["right"], 0.0) and close(r[-1]["state"]["bottom"], 20.0))

    # 2) 宽回退视口：360 dp 窗口上按 980 CSS px 布局 -> k=980/360。
    wide = script(10, 40, 20, 30, 360)
    result = run_harness({
        "innerWidth": 980,
        "initialLeft": 0,
        "initialTop": 0,
        "initialRight": 0,
        "initialBottom": 0,
        "steps": [{"script": wide}],
    })
    r = result["results"]
    k = 980.0 / 360.0
    check("wide viewport: no JS errors", result["lastError"] is None and r[0]["error"] is None)
    check("wide viewport: side padding and white borders are scaled to CSS px",
          close(css_number(r[0]["inline"]["padding-left"]), 10.0 * k)
          and close(css_number(r[0]["inline"]["padding-right"]), 20.0 * k)
          and close(css_number(r[0]["inline"]["padding-top"]), 0.0)
          and close(css_number(r[0]["inline"]["padding-bottom"]), 0.0)
          and close(css_border_width(r[0]["inline"]["border-top"]), 40.0 * k)
          and close(css_border_width(r[0]["inline"]["border-bottom"]), 30.0 * k),
          "inline=%s" % (r[0]["inline"],))
    check("wide viewport: scroll padding is scaled the same way",
          close(style_number(r[0]["styleText"], "scroll-padding-left"), 10.0 * k)
          and close(style_number(r[0]["styleText"], "scroll-padding-top"), 40.0 * k)
          and close(style_number(r[0]["styleText"], "scroll-padding-right"), 20.0 * k)
          and close(style_number(r[0]["styleText"], "scroll-padding-bottom"), 30.0 * k),
          r[0]["styleText"])
    shield_checks(r, 0, 40.0 * k, "wide viewport")

    # 3) 侧边 insets（横屏挖孔 / 侧边导航 / 侧放的三键导航）。
    side = script(10, 48, 30, 24, 800)
    result = run_harness({
        "innerWidth": 800,
        "initialLeft": 4,
        "initialTop": 5,
        "initialRight": 6,
        "initialBottom": 7,
        "steps": [{"script": side}],
    })
    r = result["results"]
    check("side insets: left/right padding adds 10/30 to original 4/6 (14/36); top/bottom padding stays 5/7",
          close(css_number(r[0]["inline"]["padding-left"]), 14.0)
          and close(css_number(r[0]["inline"]["padding-top"]), 5.0)
          and close(css_number(r[0]["inline"]["padding-right"]), 36.0)
          and close(css_number(r[0]["inline"]["padding-bottom"]), 7.0),
          "inline=%s" % (r[0]["inline"],))
    check("side insets: top/bottom white borders are 48/24",
          css_border_width(r[0]["inline"]["border-top"]) == 48.0
          and css_border_width(r[0]["inline"]["border-bottom"]) == 24.0,
          "inline=%s" % (r[0]["inline"],))
    check("side insets: style text carries horizontal padding and scroll padding",
          close(style_number(r[0]["styleText"], "padding-left"), 14.0)
          and close(style_number(r[0]["styleText"], "padding-right"), 36.0)
          and close(style_number(r[0]["styleText"], "border-top"), 48.0)
          and close(style_number(r[0]["styleText"], "border-bottom"), 24.0)
          and close(style_number(r[0]["styleText"], "scroll-padding-left"), 10.0)
          and close(style_number(r[0]["styleText"], "scroll-padding-right"), 30.0),
          r[0]["styleText"])
    shield_checks(r, 0, 48.0, "side insets")

    # 4) body 被替换：必须先移除旧 style 再采样新 body，
    #    否则会把上次注入的内边距当成新的原始值。
    body_a = script(0, 10, 0, 10, 360)
    body_b = script(20, 20, 20, 20, 360)
    result = run_harness({
        "innerWidth": 360,
        "initialLeft": 2,
        "initialTop": 1,
        "initialRight": 3,
        "initialBottom": 2,
        "steps": [
            {"script": body_a},
            {"script": body_b, "replaceBody": True,
             "newLeft": 4, "newTop": 5, "newRight": 6, "newBottom": 7},
        ],
    })
    r = result["results"]
    check("body replacement: first body keeps original padding 2/1/3/2 and gets borders 10/10",
          close(css_number(r[0]["inline"]["padding-left"]), 2.0)
          and close(css_number(r[0]["inline"]["padding-top"]), 1.0)
          and close(css_number(r[0]["inline"]["padding-right"]), 3.0)
          and close(css_number(r[0]["inline"]["padding-bottom"]), 2.0)
          and css_border_width(r[0]["inline"]["border-top"]) == 10.0
          and css_border_width(r[0]["inline"]["border-bottom"]) == 10.0,
          "inline=%s" % (r[0]["inline"],))
    check("body replacement: new body recaptures 4/5/6/7 and gets side padding 24/26, borders 20/20",
          close(css_number(r[1]["inline"]["padding-left"]), 24.0)
          and close(css_number(r[1]["inline"]["padding-top"]), 5.0)
          and close(css_number(r[1]["inline"]["padding-right"]), 26.0)
          and close(css_number(r[1]["inline"]["padding-bottom"]), 7.0)
          and css_border_width(r[1]["inline"]["border-top"]) == 20.0
          and css_border_width(r[1]["inline"]["border-bottom"]) == 20.0,
          "inline=%s" % (r[1]["inline"],))
    check("body replacement: state now holds the new original 4/5/6/7",
          r[1]["state"] is not None
          and close(r[1]["state"]["left"], 4.0) and close(r[1]["state"]["top"], 5.0)
          and close(r[1]["state"]["right"], 6.0) and close(r[1]["state"]["bottom"], 7.0))
    check("body replacement: the style element is still reused",
          r[1]["styleCount"] == 1 and r[1]["styleId"] == "__limitless_app_edge_insets")
    shield_checks(r, 0, 10.0, "body replacement first body")
    shield_checks(r, 1, 20.0, "body replacement second body")
    check("body replacement: the top shield survives and stays a single element",
          r[0]["shieldCount"] == 1 and r[1]["shieldCount"] == 1)

    # 5) 缺少 body：不抛异常，不写入任何内容。
    result = run_harness({
        "innerWidth": 360,
        "initialLeft": 0, "initialTop": 0, "initialRight": 0, "initialBottom": 0,
        "noBody": True,
        "steps": [{"script": script(0, 40, 0, 30, 360)}],
    })
    r = result["results"]
    check("missing body: no exception and no style injected",
          result["lastError"] is None and r[0]["error"] is None
          and r[0]["styleText"] is None and r[0]["styleCount"] == 0
          and r[0]["state"] is None)
    check("missing body: no shield is created either",
          r[0]["shield"] is None and r[0]["shieldCount"] == 0)

    # 6) 窗口宽度为零：k 回退到 1。
    result = run_harness({
        "innerWidth": 360,
        "initialLeft": 0, "initialTop": 0, "initialRight": 0, "initialBottom": 0,
        "steps": [{"script": script(0, 40, 0, 30, 0)}],
    })
    r = result["results"]
    check("zero window width: k falls back to 1 (borders 40/30, padding 0)",
          result["lastError"] is None
          and css_border_width(r[0]["inline"]["border-top"]) == 40.0
          and css_border_width(r[0]["inline"]["border-bottom"]) == 30.0
          and close(css_number(r[0]["inline"]["padding-top"]), 0.0)
          and close(css_number(r[0]["inline"]["padding-bottom"]), 0.0),
          "inline=%s" % (r[0]["inline"],))
    shield_checks(r, 0, 40.0, "zero window width")


def static_checks():
    main = read_text(MAIN)
    ball = read_text(BALL)
    layout = read_text(LAYOUT)
    script = read_text(SCRIPT_SOURCE)

    # --- MainActivity 窗口设置 ------------------------------------------
    setup = re.search(r"private void setupEdgeToEdge\(\)\s*\{", main)
    check("MainActivity has setupEdgeToEdge", setup is not None)
    setup_start = setup.start() if setup else 0
    setup_end = main.find("private final class EdgeInsetsListener", setup_start)
    setup_body = main[setup_start:setup_end] if setup and setup_end > setup_start else ""
    check("onCreate calls setupEdgeToEdge before page setup",
          "setupEdgeToEdge();" in main and "configureWebView();" in main
          and main.find("setupEdgeToEdge();") < main.find("configureWebView();"))
    check("API 30+ uses setDecorFitsSystemWindows(false)",
          "window.setDecorFitsSystemWindows(false);" in setup_body)
    check("legacy path uses LAYOUT_FULLSCREEN + LAYOUT_HIDE_NAVIGATION + LAYOUT_STABLE",
          "SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN" in setup_body
          and "SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION" in setup_body
          and "SYSTEM_UI_FLAG_LAYOUT_STABLE" in setup_body)
    check("status and navigation bars are transparent",
          "setStatusBarColor(Color.TRANSPARENT)" in setup_body
          and "setNavigationBarColor(Color.TRANSPARENT)" in setup_body)
    check("status/navigation contrast enforcement is disabled",
          "setStatusBarContrastEnforced(false)" in setup_body
          and "setNavigationBarContrastEnforced(false)" in setup_body)
    check("display cutout is extended into (short edges)",
          "LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES" in setup_body)
    check("insets listener is attached and requested",
          "setOnApplyWindowInsetsListener(new EdgeInsetsListener())" in setup_body
          and "requestApplyInsets();" in setup_body)
    check("layout changes re-apply the page insets when the width changes",
          "addOnLayoutChangeListener(new EdgeLayoutListener())" in setup_body
          and "width != lastLayoutWidthPx" in main
          and "applyPageInsets();" in main[main.find("class EdgeLayoutListener"):
                                           main.find("private void updateEdgeInsets")])

    listener_start = main.find("private final class EdgeInsetsListener")
    listener_end = main.find("private void updateEdgeInsets", listener_start)
    listener = main[listener_start:listener_end] if listener_start >= 0 and listener_end > listener_start else ""
    check("API 30+ reads systemBars + displayCutout insets",
          "WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout()" in listener)
    check("legacy path reads stable insets + display cutout safe insets on all four sides",
          all(token in listener for token in (
              "getStableInsetLeft()", "getStableInsetTop()",
              "getStableInsetRight()", "getStableInsetBottom()",
              "getDisplayCutout()", "getSafeInsetLeft()", "getSafeInsetTop()",
              "getSafeInsetRight()", "getSafeInsetBottom()")))
    check("insets listener forwards the four bar insets to the layout and zeroes them for children",
          "updateEdgeInsets(left, top, right, bottom);" in listener
          and "return withoutSystemBarInsets(insets);" in listener)
    check("IME insets are left for WebView instead of resizing the WebView",
          "WindowInsets.Type.ime()" not in main
          and "imeBottom" not in main
          and "pageLayer.setPadding(" not in main
          and "insetImeBottomPx" not in main)
    zero_start = main.find("private static WindowInsets withoutSystemBarInsets")
    zero_end = main.find("private final class EdgeLayoutListener", zero_start)
    zero_body = main[zero_start:zero_end] if zero_start >= 0 and zero_end > zero_start else ""
    check("children get systemBars/displayCutout zeroed via Insets.NONE, not consumed",
          "WindowInsets.Type.systemBars()" in zero_body
          and "WindowInsets.Type.displayCutout(), Insets.NONE" in zero_body
          and "new WindowInsets.Builder(insets)" in zero_body
          and "WindowInsets.CONSUMED" not in zero_body
          and "CONSUMED" not in zero_body)
    check("legacy children insets are zeroed too",
          "setSystemWindowInsets(Insets.NONE)" in zero_body
          and "setStableInsets(Insets.NONE)" in zero_body
          and "replaceSystemWindowInsets(new Rect(0, 0, 0, 0))" in zero_body)
    webview_tag = layout[layout.find('android:id="@+id/webview"'):layout.find('android:id="@+id/progress"')]
    check("WebView stays focusable in touch mode so taps can raise the IME",
          'android:focusable="true"' in webview_tag
          and 'android:focusableInTouchMode="true"' in webview_tag)

    update_start = main.find("private void updateEdgeInsets")
    update_end = main.find("private void applyPageInsets", update_start)
    update_body = main[update_start:update_end] if update_start >= 0 and update_end > update_start else ""
    check("progress bar is offset below the status bar and inside side insets",
          "progressBar.getLayoutParams()" in update_body
          and "params.leftMargin = left;" in update_body
          and "params.topMargin = top;" in update_body
          and "params.rightMargin = right;" in update_body)
    check("no fixed native white edge covers; webview sits directly under progress/error",
          "edge_top_cover" not in layout and "edge_bottom_cover" not in layout
          and "updateCoverHeight" not in main
          and 0 <= layout.find('android:id="@+id/webview"')
          < layout.find('android:id="@+id/progress"')
          < layout.find('android:id="@+id/error"'))
    check("error page and drawer content are padded by the four bar insets",
          "errorView.setPadding(base + left, base + top, base + right, base + bottom);" in update_body
          and "drawerContent.setPadding(left, top, right, bottom);" in update_body)
    check("floating button receives all four safe insets",
          "menuButton.setSafeInsets(left, top, right, bottom);" in update_body)
    check("page padding is recalculated when bar insets change",
          update_body.find("applyPageInsets();") >= 0
          and update_body.find("applyPageInsets();") > update_body.find("drawerContent.setPadding"))

    apply_start = main.find("private void applyPageInsets")
    apply_end = main.find("// 悬浮按钮与滚动行为", apply_start)
    apply_body = main[apply_start:apply_end] if apply_start >= 0 and apply_end > apply_start else ""
    check("page insets skip about:blank / unloaded pages",
          'url.startsWith("about:")' in apply_body)
    check("page insets use the real viewport width, a config fallback and dp conversion",
          "int widthPx = root.getWidth();" in apply_body
          and "windowDp = widthPx > 0 ? widthPx / density : 0f;" in apply_body
          and "getResources().getConfiguration().screenWidthDp" in apply_body
          and "insetLeftPx / density" in apply_body
          and "insetTopPx / density + PAGE_EDGE_EXTRA_TOP_DP" in apply_body
          and "insetRightPx / density" in apply_body
          and "insetBottomPx / density + PAGE_EDGE_EXTRA_BOTTOM_DP" in apply_body)
    check("page insets call PageInsetScript.build and evaluate it",
          "PageInsetScript.build(leftDp, topDp, rightDp, bottomDp, windowDp)" in apply_body
          and "webView.evaluateJavascript(js, null);" in apply_body)
    check("extra page margins are 12dp top and bottom (none added left/right)",
          "PAGE_EDGE_EXTRA_TOP_DP = 12f;" in main
          and "PAGE_EDGE_EXTRA_BOTTOM_DP = 12f;" in main)

    finished = re.search(r"public void onPageFinished\(WebView view, String url\)\s*\{", main)
    check("onPageFinished injects the page insets", finished is not None)
    if finished:
        block_end = main.find("private void onReceivedError", finished.start())
        block = main[finished.start():block_end]
        check("onPageFinished applies insets before dismissing the splash",
              "applyPageInsets();" in block
              and block.find("applyPageInsets();") < block.find("scheduleSplashDismiss();"))
    check("onPageCommitVisible injects the padding before the page finishes",
          re.search(r"public void onPageCommitVisible\(WebView view, String url\)\s*\{.*?"
                    r"applyPageInsets\(\);\s*\}", main, re.S) is not None)
    config = re.search(r"public void onConfigurationChanged\(Configuration newConfig\)\s*\{", main)
    check("onConfigurationChanged re-applies the page insets",
          config is not None
          and "applyPageInsets();" in main[config.start():main.find("onBackPressed", config.start())])
    check("onResume reasserts the transparent bars",
          re.search(r"protected void onResume\(\)\s*\{.*?applyBarTint\(\);\s*super\.onResume\(\)",
                    main, re.S) is not None)
    check("bar tint keeps bars transparent on light backgrounds",
          "setStatusBarColor(barColor)" in main
          and "setNavigationBarColor(barColor)" in main
          and "Color.TRANSPARENT" in main)
    check("dark drawer switches icons light and adds a translucent bar scrim",
          "DRAWER_BAR_SCRIM" in main and "isDarkColor(AppSettings.getMenuColor(this))" in main)

    # --- FloatingBallView（悬浮按钮视图） ---------------------------------
    check("FloatingBallView has four-side setSafeInsets",
          "public void setSafeInsets(int left, int top, int right, int bottom)" in ball)
    check("floating button resting bounds include all four safe insets",
          "return edgeMargin + safeInsetLeft;" in ball
          and "- edgeMargin - safeInsetRight" in ball
          and "return edgeMargin + safeInsetTop;" in ball
          and "- edgeMargin - safeInsetBottom" in ball)
    check("floating button snap gaps account for side insets",
          "float leftGap = getX() - safeInsetLeft;" in ball
          and "float rightGap = parentWidth() - safeInsetRight - getX() - getWidth();" in ball)
    check("floating button dragging is clamped to the safe range",
          "float nx = clamp(startX + dx, minX(), maxX());" in ball
          and "float ny = clamp(startY + dy, minY(), maxY());" in ball)

    # --- PageInsetScript（页面 inset 脚本） -------------------------------
    check("PageInsetScript formats with Locale.US",
          "String.format(Locale.US," in script)
    check("script captures original body padding once on all four sides",
          "window.__limitlessAppEdgeInsets" in script
          and "state.body!==body" in script
          and "parseFloat(cs.paddingLeft)||0" in script
          and "parseFloat(cs.paddingTop)||0" in script
          and "parseFloat(cs.paddingRight)||0" in script
          and "parseFloat(cs.paddingBottom)||0" in script)
    check("script removes its own style before recapturing a replaced body",
          "style.parentNode.removeChild(style);" in script
          and script.find("style.parentNode.removeChild(style);")
          < script.find("var cs=getComputedStyle(body);"))
    check("script reuses one style element",
          "__limitless_app_edge_insets" in script
          and "document.createElement('style')" in script)
    check("script leaves top/bottom padding at the original values and adds white borders",
          all(token in script for token in (
              "body{padding-top:'+state.top+'px !important;",
              "padding-right:'+right+'px !important;",
              "padding-bottom:'+state.bottom+'px !important;",
              "padding-left:'+left+'px !important;",
              "border-top:'+top+'px solid #ffffff !important;",
              "border-bottom:'+bottom+'px solid #ffffff !important;}")))
    check("script sets html scroll-padding on all sides",
          all(token in script for token in (
              "scroll-padding-top:", "scroll-padding-right:",
              "scroll-padding-bottom:", "scroll-padding-left:")))
    check("script also sets inline !important padding on all sides and border on top/bottom",
          all(token in script for token in (
              "body.style.setProperty('padding-top',state.top+'px','important')",
              "body.style.setProperty('padding-right',right+'px','important')",
              "body.style.setProperty('padding-bottom',state.bottom+'px','important')",
              "body.style.setProperty('padding-left',left+'px','important')",
              "body.style.setProperty('border-top',top+'px solid #ffffff','important')",
              "body.style.setProperty('border-bottom',bottom+'px solid #ffffff','important')")))
    check("white bands are in-flow body borders, not fixed/absolute padding overlays",
          "position:fixed" not in script
          and "position:absolute" not in script.split("__limitless_app_top_edge")[0]
          and "edge_top_cover" not in script)
    check("top band shield is an absolute, scrolling element with max z-index",
          "document.getElementById('__limitless_app_top_edge')" in script
          and "shield.setAttribute('aria-hidden','true');" in script
          and "de.appendChild(shield);" in script
          and "shield.style.setProperty('position','absolute','important')" in script
          and "shield.style.setProperty('top','0','important')" in script
          and "shield.style.setProperty('height',top+'px','important')" in script
          and "shield.style.setProperty('background','#ffffff','important')" in script
          and "shield.style.setProperty('z-index','2147483647','important')" in script
          and "pointer-events" not in script)
    check("script scales CSS px using window.innerWidth / windowDp",
          "(windowDp>0&&vw>0)?vw/windowDp:1" in script)
    check("script is guarded against errors and missing body",
          "if(!body)return;" in script and "}catch(e){}" in script)


def main():
    static_checks()
    if not (shutil.which("javac") and shutil.which("java") and shutil.which("node")):
        check("javac/java/node available for the dynamic page-inset checks", False,
              "missing javac, java or node")
    else:
        with tempfile.TemporaryDirectory(prefix="limitless-edge-") as temp:
            dynamic_checks(Path(temp))

    passed = sum(1 for _, ok, _ in CHECKS if ok)
    failed = len(CHECKS) - passed
    for name, ok, detail in CHECKS:
        line = "%s  %s" % ("PASS" if ok else "FAIL", name)
        if not ok and detail:
            line += "  [%s]" % detail
        print(line)
    print("\n%d/%d PASS, %d FAIL" % (passed, len(CHECKS), failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
