#!/usr/bin/env python3
"""校验线性马达触感系统的回归检查。

端到端检查：

  * 统一的 Haptics 引擎：优先使用平台原生的 View.performHapticFeedback 与 HapticFeedbackConstants（VIRTUAL_KEY、KEYBOARD_TAP、CLOCK_TICK、TOGGLE_ON/OFF、DRAG_START、GESTURE_THRESHOLD_ACTIVATE、SEGMENT_TICK/FREQUENT_TICK、CONFIRM/REJECT、GESTURE_START/END、CONTEXT_CLICK），并带 API 级别守门；其次在 API 30+ 使用 VibrationEffect.Composition 原语，逐个原语查询支持情况，采用逐步回退链并按效果记录拒绝（不存在全局全有或全无开关）；然后才尝试原生手势回退、预定义 EFFECT_* 效果，最后是支持振幅控制的波形；API 专用类型只存在于受 SDK 检查保护的嵌套类中；
  * VIBRATE 普通权限与持久化的“触感反馈”设置（默认开启，强度为轻柔/标准/强劲）及其设置界面；
  * 触感调用接入所有交互：横滑后退/前进/到位状态、抽屉开合与各行、悬浮按钮拖动/吸附、设置控件与滑块、隐私对话框/链接、关于对话框链接、错误/重试与退出确认；
  * 通过 WebHaptics JS 桥接实现页内链接/按钮点击（脚本在 Node 中针对模拟 document 测试），并在每个加载完成的文档中注入；
  * SplashView 击拍表与开屏播放头绑定（手记起笔、无穷符号起笔、交叉点、每个手写字母、划线），外加加载旋转开始与半圈刻度；startLoading 时重置，并随动画一起暂停。

构建完成后在项目根目录运行：
    python3 tools/verify_haptics.py
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from verify_common import read_version

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "cn" / "net" / "limitless"
HAPTICS = SRC / "Haptics.java"
WEB_HAPTICS = SRC / "WebHaptics.java"
MAIN = SRC / "MainActivity.java"
SETTINGS = SRC / "SettingsActivity.java"
APP_SETTINGS = SRC / "AppSettings.java"
SPLASH = SRC / "SplashView.java"
PRIVACY = SRC / "PrivacyActivity.java"
BALL = SRC / "FloatingBallView.java"
ABOUT = SRC / "AboutDialog.java"
MANIFEST = ROOT / "AndroidManifest.xml"
STRINGS = ROOT / "res" / "values" / "strings.xml"
SETTINGS_LAYOUT = ROOT / "res" / "layout" / "activity_settings.xml"
ANDROID_JAR = ROOT / "sdk" / "android-35" / "android.jar"
CLASSES = ROOT / "build" / "classes"

EFFECTS = (
    "TAP", "LINK", "TOGGLE_ON", "TOGGLE_OFF", "SELECT", "SLIDER_TICK",
    "NAV_BACK", "NAV_FORWARD", "DRAWER_OPEN", "DRAWER_CLOSE", "DRAG_START",
    "SNAP", "SUCCESS", "ERROR", "REFRESH", "EXIT", "SPIN", "SWIPE_ARM",
    "SWIPE_TICK", "FAVORITE_ADD", "FAVORITE_REMOVE", "REORDER_TICK",
    "LOGO_TAP", "LOGO_SPIN", "DRAWER_TAP",
    "SPLASH_DOODLE", "SPLASH_INFINITY_START", "SPLASH_INFINITY_CROSS",
    "SPLASH_WORD", "SPLASH_SWASH", "SPLASH_LOADING_TICK", "SPLASH_DOT",
)

CHECKS = []


def check(name, condition, detail=""):
    CHECKS.append((name, bool(condition), detail))


def read(path):
    return path.read_text(encoding="utf-8")


def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def method_body(text, name, signature_contains=None):
    """返回第一个匹配方法的括号配对方法体；找不到时返回空字符串。"""
    pattern = r"\b%s\s*\([^)]*\)\s*(?:throws[^{]+)?\{" % re.escape(name)
    for match in re.finditer(pattern, text):
        if signature_contains is not None and signature_contains not in match.group(0):
            continue
        start = text.find("{", match.start())
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    return text[start + 1:i]
    return ""


def string_value(name):
    text = read(STRINGS)
    match = re.search(r'<string name="%s">(.*?)</string>' % re.escape(name),
                      text, re.S)
    return match.group(1) if match else None


def javap(args):
    return subprocess.check_output(
        ["javap"] + args, cwd=str(ROOT), stderr=subprocess.STDOUT
    ).decode("utf-8", "replace")


def java_float(text, name):
    match = re.search(r"\b%s\s*=\s*([0-9.]+)[fFdD]?\s*;" % re.escape(name),
                      text)
    return float(match.group(1)) if match else None


def java_long(text, name):
    match = re.search(r"\b%s\s*=\s*([0-9]+)L?\s*;" % re.escape(name), text)
    return int(match.group(1)) if match else None


def main():
    haptics = read(HAPTICS)
    web = read(WEB_HAPTICS)
    main_java = read(MAIN)
    settings_java = read(SETTINGS)
    app_settings = read(APP_SETTINGS)
    splash = read(SPLASH)
    privacy = read(PRIVACY)
    ball = read(BALL)
    about = read(ABOUT)
    manifest = read(MANIFEST)
    layout = read(SETTINGS_LAYOUT)
    version_code, version_name = read_version(ROOT)

    # --- 版本 / 权限 -------------------------------------------------------
    check("version.properties defines numeric VERSION_CODE and VERSION_NAME",
          version_code is not None and version_name is not None,
          "code=%r name=%r" % (version_code, version_name))
    check("manifest keeps INTERNET, VIBRATE and REQUEST_INSTALL_PACKAGES only",
          'android:name="android.permission.INTERNET"' in manifest
          and 'android:name="android.permission.VIBRATE"' in manifest
          and 'android:name="android.permission.REQUEST_INSTALL_PACKAGES"'
          in manifest
          and len(re.findall(r"<uses-permission\b", manifest)) == 3)

    # --- 应用设置（AppSettings） -------------------------------------------
    check("AppSettings persists haptics enabled + strength with on/normal defaults",
          'KEY_HAPTICS_ENABLED = "haptics_enabled"' in app_settings
          and 'KEY_HAPTICS_STRENGTH = "haptics_strength"' in app_settings
          and "DEFAULT_HAPTICS_ENABLED = true" in app_settings
          and "HAPTICS_SOFT = 0" in app_settings
          and "HAPTICS_NORMAL = 1" in app_settings
          and "HAPTICS_STRONG = 2" in app_settings
          and "DEFAULT_HAPTICS_STRENGTH = HAPTICS_NORMAL" in app_settings
          and "isHapticsEnabled(Context context)" in app_settings
          and "setHapticsEnabled(Context context, boolean enabled)" in app_settings
          and "getHapticsStrength(Context context)" in app_settings
          and "setHapticsStrength(Context context, int strength)" in app_settings)
    strength_body = method_body(strip_comments(app_settings), "setHapticsStrength")
    get_strength_body = method_body(strip_comments(app_settings),
                                    "getHapticsStrength")
    check("strength getter/setter reject unknown values and fall back to normal",
          "HAPTICS_SOFT" in get_strength_body and "HAPTICS_STRONG" in get_strength_body
          and "DEFAULT_HAPTICS_STRENGTH" in get_strength_body
          and "HAPTICS_STRONG" in strength_body
          and "DEFAULT_HAPTICS_STRENGTH" in strength_body)

    # --- Haptics 触感引擎 -------------------------------------------------
    check("Haptics defines every semantic effect constant",
          all(re.search(r"\b%s\s*=\s*\d+\s*;" % re.escape(name), haptics)
              for name in EFFECTS))
    spec_body = method_body(strip_comments(haptics), "spec")
    check("spec() maps every effect to an effect table",
          all(("case %s: return E_%s;" % (name, name)) in spec_body
              for name in EFFECTS))
    check("every effect table has at least one primitive step",
          all(re.search(r"E_%s\s*=\s*\{[^}]*step\(P_" % re.escape(name),
                        haptics, re.S) is not None for name in EFFECTS))
    arrays_text = "\n".join(
        re.findall(r"E_[A-Z_]+\s*=\s*\{.*?\};", haptics, re.S))
    primitives_used = ("P_CLICK", "P_THUD", "P_SPIN", "P_QUICK_RISE",
                       "P_QUICK_FALL", "P_TICK", "P_LOW_TICK")
    check("effect tables use all seven linear-motor primitives",
          all(re.search(r"\b%s\b" % name, arrays_text)
              for name in primitives_used))
    check("strength scales are soft 0.60 / normal 0.85 / strong 1.00",
          java_float(haptics, "SOFT_STRENGTH_SCALE") == 0.60
          and java_float(haptics, "DEFAULT_STRENGTH_SCALE") == 0.85
          and java_float(haptics, "STRONG_STRENGTH_SCALE") == 1.00)
    play_dispatch = method_body(strip_comments(haptics), "play", "float intensity")
    play_body = method_body(strip_comments(haptics), "playOnMain")
    check("play dispatches background callers to the main thread and gates on setting/device",
          "Looper.myLooper() != Looper.getMainLooper()" in play_dispatch
          and "mainHandler.post(new Runnable()" in play_dispatch
          and "play(appContext, effect, intensity);" in play_dispatch
          and "AppSettings.isHapticsEnabled(context)" in play_body
          and "if (!AppSettings.isHapticsEnabled(context))" in play_body
          and "device.vibrator == null || !device.hasVibrator" in play_body)
    order_tokens = [
        "preferredNativeFeedback(effect)",
        "tryComposition(device, effect, level)",
        "fallbackNativeFeedback(effect)",
        "tryPredefined(device, effect)",
        "playWaveform(device, effect, level)",
    ]
    positions = [play_body.find(t) for t in order_tokens]
    check("fallback order is native -> composition -> native fallback -> predefined -> waveform",
          all(p >= 0 for p in positions) and positions == sorted(positions),
          "positions=%s" % positions)
    perform_native = method_body(strip_comments(haptics), "performNative")
    attached_anchor = method_body(strip_comments(haptics), "attachedAnchor")
    check("native touch uses View.performHapticFeedback on a WeakReference anchor view",
          "anchor.performHapticFeedback(constant," in perform_native
          and "HapticFeedbackConstants.FLAG_IGNORE_VIEW_SETTING" in perform_native
          and "View anchor = attachedAnchor();" in perform_native
          and "static void setAnchor(View view)" in haptics
          and "new WeakReference<>(view)" in haptics
          and "isAttachedToWindow()" in attached_anchor)
    preferred = method_body(strip_comments(haptics), "preferredNativeFeedback")
    preferred_cases = (
        "TAP", "LINK", "SELECT", "SLIDER_TICK", "SWIPE_TICK", "SWIPE_ARM",
        "TOGGLE_ON", "TOGGLE_OFF", "DRAG_START", "SUCCESS", "ERROR",
        "FAVORITE_ADD", "FAVORITE_REMOVE", "REORDER_TICK",
        "SPLASH_DOODLE", "SPLASH_INFINITY_START", "SPLASH_INFINITY_CROSS",
        "SPLASH_WORD", "SPLASH_DOT", "SPLASH_SWASH",
        "SPLASH_LOADING_TICK",
    )
    native_constants = (
        "VIRTUAL_KEY", "KEYBOARD_TAP", "CLOCK_TICK", "SEGMENT_TICK",
        "SEGMENT_FREQUENT_TICK", "GESTURE_THRESHOLD_ACTIVATE", "TOGGLE_ON",
        "TOGGLE_OFF", "DRAG_START", "GESTURE_START", "CONTEXT_CLICK",
        "GESTURE_END", "CONFIRM", "REJECT",
    )
    check("preferred native map covers native-appropriate effects and API guards",
          all(("case %s:" % name) in preferred for name in preferred_cases)
          and all(("HapticFeedbackConstants.%s" % name) in preferred
                  for name in native_constants)
          and "NATIVE_EXTRA_API = 35" in haptics
          and "NATIVE_CONFIRM_API = 30" in haptics
          and preferred.count("sdk >= NATIVE_EXTRA_API") >= 8
          and preferred.count("sdk >= NATIVE_CONFIRM_API") >= 2)
    fallback_native = method_body(strip_comments(haptics), "fallbackNativeFeedback")
    fallback_cases = (
        "NAV_BACK", "NAV_FORWARD", "DRAWER_OPEN", "DRAWER_CLOSE", "SNAP",
        "REFRESH", "EXIT", "SPIN", "TOGGLE_ON", "TOGGLE_OFF", "DRAG_START",
        "SUCCESS", "ERROR", "FAVORITE_ADD", "FAVORITE_REMOVE", "REORDER_TICK",
        "DRAWER_TAP", "LOGO_TAP", "LOGO_SPIN",
    )
    check("custom effects have native gesture/click fallbacks (no raw waveform first)",
          all(("case %s:" % name) in fallback_native for name in fallback_cases)
          and "HapticFeedbackConstants.GESTURE_END" in fallback_native
          and "HapticFeedbackConstants.GESTURE_START" in fallback_native
          and "HapticFeedbackConstants.CONTEXT_CLICK" in fallback_native
          and "HapticFeedbackConstants.CLOCK_TICK" in fallback_native
          and "HapticFeedbackConstants.VIRTUAL_KEY" in fallback_native)
    if ANDROID_JAR.exists() and shutil.which("javap"):
        hfc = javap(["-constants", "-classpath", str(ANDROID_JAR),
                     "android.view.HapticFeedbackConstants"])
        sdk_constants = dict(
            (m.group(1), int(m.group(2)))
            for m in re.finditer(r"public static final int ([A-Z_]+) = (-?\d+);", hfc))
        wanted_native = {
            "VIRTUAL_KEY": 1, "KEYBOARD_TAP": 3, "CLOCK_TICK": 4,
            "CONTEXT_CLICK": 6, "GESTURE_START": 12, "GESTURE_END": 13,
            "CONFIRM": 16, "REJECT": 17, "TOGGLE_ON": 21, "TOGGLE_OFF": 22,
            "GESTURE_THRESHOLD_ACTIVATE": 23,
            "GESTURE_THRESHOLD_DEACTIVATE": 24, "DRAG_START": 25,
            "SEGMENT_TICK": 26, "SEGMENT_FREQUENT_TICK": 27,
        }
        check("native HapticFeedbackConstants ids match the compile SDK",
              all(sdk_constants.get(k) == v for k, v in wanted_native.items()),
              "sdk=%s" % {k: sdk_constants.get(k) for k in wanted_native})
    else:
        check("native HapticFeedbackConstants ids match the compile SDK", False,
              "android.jar or javap missing")
    device_body = method_body(strip_comments(haptics), "device")
    api26_body = method_body(strip_comments(haptics), "hasAmplitudeControl")
    check("device capabilities are probed once and cached (thread-safe)",
          "volatile Device cachedDevice" in haptics
          and "synchronized (Haptics.class)" in device_body
          and "vibrator.hasVibrator()" in device_body
          and "Api26Vibration.hasAmplitudeControl(vibrator)" in device_body
          and "Build.VERSION.SDK_INT >= 26" in device_body
          and "vibrator.hasAmplitudeControl()" in api26_body
          and "Api31.primitivesSupported(vibrator)" in device_body
          and "Api31.effectsSupported(vibrator, PREDEFINED_IDS)" in device_body
          and "Build.VERSION.SDK_INT >= 31" in device_body
          and "cachedDevice = current;" in device_body)
    resolve_body = method_body(strip_comments(haptics), "resolvePrimitive")
    api31_prim = method_body(strip_comments(haptics), "primitivesSupported")
    api31_eff = method_body(strip_comments(haptics), "effectsSupported")
    try_compose = method_body(strip_comments(haptics), "tryComposition")
    check("primitive support is per-primitive with fallback chains and per-effect rejection",
          "PRIMITIVE_FALLBACKS" in haptics
          and "for (int candidate : chain)" in resolve_body
          and "device.primitiveSupportKnown" in resolve_body
          and "vibrator.arePrimitivesSupported(PRIMITIVE_ORDER)" in api31_prim
          and "compositionRejected[effect]" in try_compose
          and "compositionRejected[effect] = true;" in try_compose
          and "areAllPrimitivesSupported" not in haptics
          and "primitiveFailure" not in haptics)
    compose_body = method_body(strip_comments(haptics), "build")
    check("API 30 composition substitutes supported primitives and clamps scale",
          "resolvePrimitive(device, step.primitive)" in compose_body
          and "composition.addPrimitive(primitive," in compose_body
          and "0.02f, 1f" in compose_body
          and "composition.compose()" in compose_body
          and "Build.VERSION.SDK_INT < 30" in try_compose
          and "PrimitivesApi30.play(device, effect, level)" in try_compose)
    predefined_try = method_body(strip_comments(haptics), "tryPredefined")
    predefined_map = method_body(strip_comments(haptics), "predefinedForEffect")
    predefined_create = method_body(strip_comments(haptics), "create")
    check("predefined EFFECT_CLICK/TICK/HEAVY_CLICK/DOUBLE_CLICK is the next fallback",
          "VibrationEffect.createPredefined(id)" in predefined_create
          and "vibrator.areEffectsSupported(ids)" in api31_eff
          and "PredefinedApi29.play(device.vibrator, id)" in predefined_try
          and "predefinedRejected[id]" in predefined_try
          and "predefinedForEffect(effect)" in predefined_try
          and all(("return PREDEFINED_%s;" % name) in predefined_map
                  for name in ("CLICK", "DOUBLE_CLICK", "TICK", "HEAVY_CLICK"))
          and "PREDEFINED_CLICK = 0;" in haptics
          and "PREDEFINED_DOUBLE_CLICK = 1;" in haptics
          and "PREDEFINED_TICK = 2;" in haptics
          and "PREDEFINED_HEAVY_CLICK = 5;" in haptics)
    fire_body = method_body(strip_comments(haptics), "fire")
    check("direct vibrator use on API 30+ is marked USAGE_TOUCH",
          "Build.VERSION.SDK_INT >= 30" in fire_body
          and "Api30Vibration.fire(vibrator, effect)" in fire_body
          and "vibrator.vibrate(effect);" in fire_body
          and "VibrationAttributes.createForUsage(" in haptics
          and "VibrationAttributes.USAGE_TOUCH" in haptics
          and "private static final class Api30Vibration" in haptics)
    waveform_body = method_body(strip_comments(haptics), "playWaveform")
    api26_waveform = method_body(strip_comments(haptics), "play",
                                 "long[] timings")
    check("waveform fallback has amplitude control path and timings-only path",
          "device.amplitudeControl" in waveform_body
          and "amplitudes[i * 2 + 1] = (int) clamp(" in waveform_body
          and "1f, 255f" in waveform_body
          and "Api26Vibration.play(device.vibrator, timings, amplitudes)" in waveform_body
          and "device.vibrator.vibrate(timings, -1);" in waveform_body
          and "Build.VERSION.SDK_INT >= 26" in waveform_body
          and "createWaveform(timings, amplitudes, -1)" in api26_waveform
          and "createWaveform(timings, -1)" in api26_waveform)
    default_vib_body = method_body(strip_comments(haptics), "defaultVibrator")
    check("API 31 helper uses VibratorManager default vibrator",
          "Context.VIBRATOR_MANAGER_SERVICE" in default_vib_body
          and "getDefaultVibrator()" in default_vib_body)
    check("all framework vibration calls live in Haptics only",
          all(".vibrate(" not in read(path)
              for path in SRC.glob("*.java") if path.name != "Haptics.java"))

    # 原语 ID 必须与编译 SDK 的常量一致（Haptics 用纯 int 保存它们，
    # 这样在 API 26-29 上加载类时永远不会引用 API 30 的嵌套类）。
    if ANDROID_JAR.exists() and shutil.which("javap"):
        comp = javap(["-constants", "-classpath", str(ANDROID_JAR),
                      "android.os.VibrationEffect$Composition"])
        pairs = re.findall(r"PRIMITIVE_([A-Z_]+) = (\d+);", comp)
        sdk_map = {"P_" + name: int(value) for name, value in pairs}
        source_map = dict(
            (m.group(1), int(m.group(2)))
            for m in re.finditer(r"private static final int (P_[A-Z_]+) = (\d+);",
                                 haptics))
        want = {
            "P_CLICK": sdk_map.get("P_CLICK"),
            "P_THUD": sdk_map.get("P_THUD"),
            "P_SPIN": sdk_map.get("P_SPIN"),
            "P_QUICK_RISE": sdk_map.get("P_QUICK_RISE"),
            "P_QUICK_FALL": sdk_map.get("P_QUICK_FALL"),
            "P_TICK": sdk_map.get("P_TICK"),
            "P_LOW_TICK": sdk_map.get("P_LOW_TICK"),
        }
        check("primitive ids match VibrationEffect.Composition constants",
              all(want[k] is not None and source_map.get(k) == want[k]
                  for k in want), "source=%s sdk=%s" % (source_map, want))
    else:
        check("primitive ids match VibrationEffect.Composition constants",
              False, "android.jar or javap missing")

    if (CLASSES / "cn" / "net" / "limitless" / "Haptics.class").exists():
        outer = javap(["-p", "-v", "-classpath", str(CLASSES),
                       "cn.net.limitless.Haptics"])
        check("outer Haptics class has no API 26/30/31 type references",
              "VibrationEffect" not in outer
              and "VibratorManager" not in outer
              and "VibrationAttributes" not in outer)
        check("API-specific nested classes are compiled separately",
              (CLASSES / "cn" / "net" / "limitless" / "Haptics$Api26Vibration.class").exists()
              and (CLASSES / "cn" / "net" / "limitless" / "Haptics$PrimitivesApi30.class").exists()
              and (CLASSES / "cn" / "net" / "limitless" / "Haptics$PredefinedApi29.class").exists()
              and (CLASSES / "cn" / "net" / "limitless" / "Haptics$Api30Vibration.class").exists()
              and (CLASSES / "cn" / "net" / "limitless" / "Haptics$Api31.class").exists())
        hap_bytecode = javap(["-p", "-c", "-classpath", str(CLASSES),
                              "cn.net.limitless.Haptics"])
        play_start = hap_bytecode.find(
            "private static void playOnMain(android.content.Context, int, float)")
        perf_start = hap_bytecode.find(
            "private static boolean performNative(int)")
        play_code = (hap_bytecode[play_start:perf_start]
                     if 0 <= play_start < perf_start else "")
        order_markers = (
            "preferredNativeFeedback",
            "tryComposition",
            "fallbackNativeFeedback",
            "tryPredefined",
            "playWaveform",
        )
        order_pos = [play_code.find(m) for m in order_markers]
        perf_code = (hap_bytecode[perf_start:
                                  hap_bytecode.find("private static boolean tryComposition")]
                     if perf_start >= 0 else "")
        check("playOnMain bytecode keeps native-first fallback order",
              all(p >= 0 for p in order_pos) and order_pos == sorted(order_pos))
        check("performNative bytecode calls View.performHapticFeedback",
              "android/view/View.performHapticFeedback:(II)Z" in perf_code)
        comp_bytecode = javap(["-p", "-c", "-classpath", str(CLASSES),
                               "cn.net.limitless.Haptics$PrimitivesApi30"])
        pre_bytecode = javap(["-p", "-c", "-classpath", str(CLASSES),
                              "cn.net.limitless.Haptics$PredefinedApi29"])
        attrs_bytecode = javap(["-p", "-c", "-classpath", str(CLASSES),
                                "cn.net.limitless.Haptics$Api30Vibration"])
        api31_bytecode = javap(["-p", "-c", "-classpath", str(CLASSES),
                                "cn.net.limitless.Haptics$Api31"])
        api26_bytecode = javap(["-p", "-c", "-classpath", str(CLASSES),
                                "cn.net.limitless.Haptics$Api26Vibration"])
        check("nested API classes own composition/predefined/attributes/query bytecode",
              "VibrationEffect.startComposition" in comp_bytecode
              and "VibrationEffect$Composition.addPrimitive" in comp_bytecode
              and "VibrationEffect$Composition.compose" in comp_bytecode
              and "VibrationEffect.createPredefined" in pre_bytecode
              and "VibrationAttributes.createForUsage" in attrs_bytecode
              and "Vibrator.vibrate:(Landroid/os/VibrationEffect;Landroid/os/VibrationAttributes;)V"
              in attrs_bytecode
              and "Vibrator.arePrimitivesSupported" in api31_bytecode
              and "Vibrator.areEffectsSupported" in api31_bytecode
              and "VibratorManager.getDefaultVibrator" in api31_bytecode
              and "VibrationEffect.createWaveform" in api26_bytecode
              and "Vibrator.hasAmplitudeControl" in api26_bytecode
              and "Vibrator.vibrate:(Landroid/os/VibrationEffect;)V" in api26_bytecode)
    else:
        check("outer Haptics class has no API 30/31 type references", False,
              "build/classes missing; run ./build.sh first")
        check("API-specific nested classes are compiled separately", False)
        check("playOnMain bytecode keeps native-first fallback order", False)
        check("performNative bytecode calls View.performHapticFeedback", False)
        check("nested API classes own composition/predefined/attributes/query bytecode",
              False)

    # --- 设置界面 ----------------------------------------------------------
    check("settings strings describe the feedback switch and three strengths",
          string_value("settings_section_haptics") == "触感反馈"
          and string_value("settings_haptics") == "线性马达触感"
          and "线性马达" in (string_value("settings_haptics_desc") or "")
          and "按钮" in (string_value("settings_haptics_desc") or "")
          and "开屏动画" in (string_value("settings_haptics_desc") or "")
          and string_value("settings_haptics_strength") == "震动强度"
          and (string_value("settings_haptics_strength_soft") or "").startswith(
              "<b>轻柔</b>：")
          and (string_value("settings_haptics_strength_normal") or "").startswith(
              "<b>标准</b>：")
          and (string_value("settings_haptics_strength_strong") or "").startswith(
              "<b>强劲</b>：")
          and "系统统一调校" in (string_value("settings_haptics_strength_note") or "")
          and "自定义触感" in (string_value("settings_haptics_strength_note") or ""))
    check("settings page has the haptics card with switch + strength radios",
          'android:id="@+id/haptics_switch"' in layout
          and 'android:text="@string/settings_haptics"' in layout
          and 'android:text="@string/settings_haptics_desc"' in layout
          and 'android:id="@+id/haptics_strength_group"' in layout
          and 'android:id="@+id/haptics_strength_soft"' in layout
          and 'android:id="@+id/haptics_strength_normal"' in layout
          and 'android:id="@+id/haptics_strength_strong"' in layout
          and 'android:text="@string/settings_haptics_strength_note"' in layout
          and layout.find("splash_animation_switch")
          < layout.find("haptics_switch") < layout.find("settings_section_other"))
    bind_body = method_body(strip_comments(settings_java), "bindViews")
    load_body = method_body(strip_comments(settings_java), "loadValues")
    bind_listeners = method_body(strip_comments(settings_java),
                                 "bindValueListeners")
    check("settings binds and loads haptics switch + strength",
          "hapticsSwitch = findViewById(R.id.haptics_switch);" in bind_body
          and "hapticsStrengthGroup = findViewById(R.id.haptics_strength_group);" in bind_body
          and "hapticsSwitch.setChecked(AppSettings.isHapticsEnabled(this));" in load_body
          and "AppSettings.getHapticsStrength(this)" in load_body
          and "R.id.haptics_strength_soft" in load_body
          and "R.id.haptics_strength_strong" in load_body
          and "R.id.haptics_strength_normal" in load_body)
    toggle_on = bind_listeners.find(
        "AppSettings.setHapticsEnabled(SettingsActivity.this, true);")
    toggle_on_play = bind_listeners.find(
        "Haptics.play(SettingsActivity.this, Haptics.TOGGLE_ON);")
    toggle_off_play = bind_listeners.find(
        "Haptics.play(SettingsActivity.this, Haptics.TOGGLE_OFF);")
    toggle_off = bind_listeners.find(
        "AppSettings.setHapticsEnabled(SettingsActivity.this, false);")
    check("haptics switch plays ON after enabling and OFF before disabling",
          0 <= toggle_on < toggle_on_play
          and 0 <= toggle_off_play < toggle_off)
    check("strength radio saves the chosen strength then plays a preview tap",
          "AppSettings.setHapticsStrength(SettingsActivity.this, strength);" in bind_listeners
          and "Haptics.play(SettingsActivity.this, Haptics.TAP);" in bind_listeners
          and "AppSettings.HAPTICS_SOFT" in bind_listeners
          and "AppSettings.HAPTICS_STRONG" in bind_listeners
          and "AppSettings.HAPTICS_NORMAL" in bind_listeners)
    from_user_ticks = len(re.findall(
        r"if\s*\(\s*fromUser\s*\)\s*\{\s*playSliderTick\(\);\s*\}",
        settings_java))
    slider_helper = method_body(strip_comments(settings_java), "playSliderTick")
    check("seekbars play rate-limited detent ticks while the user drags",
          from_user_ticks == 4
          and "now - lastSliderHapticAt < 55L" in slider_helper
          and "Haptics.play(this, Haptics.SLIDER_TICK);" in slider_helper
          and "SystemClock.uptimeMillis()" in slider_helper)
    check("settings buttons, back, swatches and reset dialog have haptics",
          "Haptics.play(SettingsActivity.this, Haptics.NAV_BACK);" in settings_java
          and "public void onBackPressed()" in settings_java
          and settings_java.count("Haptics.play(SettingsActivity.this, Haptics.TAP);")
          >= 4
          and "Haptics.play(SettingsActivity.this, Haptics.SELECT);" in settings_java
          and "Haptics.play(this, Haptics.ERROR);" in settings_java
          and "Haptics.play(this, Haptics.SUCCESS);" in settings_java
          and "Haptics.play(SettingsActivity.this, Haptics.SUCCESS);" in settings_java
          and "Haptics.play(SettingsActivity.this, Haptics.TOGGLE_ON)" in settings_java
          and "Haptics.play(SettingsActivity.this, Haptics.TOGGLE_OFF)" in settings_java)
    settings_resume = method_body(strip_comments(settings_java), "onResume")
    seek_start = method_body(strip_comments(settings_java), "onStartTrackingTouch")
    check("settings anchors native haptics on resume and ticks seekbar drag start",
          "Haptics.setAnchor(getWindow().getDecorView());" in settings_resume
          and "private abstract class SimpleSeekListener" in settings_java
          and "Haptics.play(SettingsActivity.this, Haptics.DRAG_START);" in seek_start)

    # --- MainActivity 中的交互 --------------------------------------------
    swipe_body = method_body(strip_comments(main_java), "onHorizontalSwipe")
    check("committed swipe plays direction-specific haptics before acting",
          swipe_body.find("Haptics.play(this, Haptics.NAV_BACK);")
          < swipe_body.find("webView.goBack();")
          and swipe_body.find("Haptics.play(this, Haptics.NAV_FORWARD);")
          < swipe_body.find("webView.goForward();")
          and swipe_body.find("Haptics.play(this, Haptics.DRAWER_OPEN);")
          < swipe_body.find("openDrawer();")
          and all(token in swipe_body for token in (
              "Haptics.NAV_BACK", "Haptics.NAV_FORWARD", "Haptics.DRAWER_OPEN")))
    show_hint = method_body(strip_comments(main_java), "showSwipeHint")
    hold_hint = method_body(strip_comments(main_java), "holdSwipeHintAfterRelease")
    hide_hint = method_body(strip_comments(main_java), "hideSwipeHint")
    check("swipe preview ticks once when the 56 dp threshold arms and resets",
          "boolean armed = p >= 1f;" in show_hint
          and "if (armed && !swipeHintArmed)" in show_hint
          and "Haptics.play(this, Haptics.SWIPE_ARM);" in show_hint
          and "swipeHintArmed = armed;" in show_hint
          and "swipeHintArmed = false;" in hold_hint
          and "swipeHintArmed = false;" in hide_hint
          and "private boolean swipeHintArmed;" in main_java
          and "swipeHintTickBucket = 0;" in hold_hint
          and "swipeHintTickBucket = 0;" in hide_hint)
    check("swipe drag adds progressive native ticks at 25/50/75% + arm at threshold",
          "private int swipeHintTickBucket;" in main_java
          and "int bucket = Math.min(3, (int) Math.floor(p * 4f));" in show_hint
          and "if (bucket > swipeHintTickBucket)" in show_hint
          and "Haptics.play(this, Haptics.SWIPE_TICK);" in show_hint
          and "swipeHintTickBucket = bucket;" in show_hint)
    main_resume = method_body(strip_comments(main_java), "onResume")
    check("main activity anchors native haptics on its decor view in onResume",
          "Haptics.setAnchor(getWindow().getDecorView());" in main_resume)
    floating_body = method_body(strip_comments(main_java), "setupFloatingBall")
    retry_setup = method_body(strip_comments(main_java), "setupErrorRetry")
    scrim_at = main_java.find("drawerScrim.setOnClickListener")
    scrim_close_at = main_java.find("closeDrawer(null);", scrim_at)
    scrim_cue_at = main_java.find(
        "Haptics.play(MainActivity.this, Haptics.DRAWER_CLOSE);", scrim_at)
    check("floating button opens the drawer with a rise cue; scrim close falls",
          "Haptics.play(MainActivity.this, Haptics.DRAWER_OPEN);" in floating_body
          and floating_body.find("Haptics.DRAWER_OPEN") < floating_body.find("openDrawer();")
          and 0 <= scrim_at < scrim_cue_at < scrim_close_at)
    check("error retry button is wired and taps with haptics",
          "setupErrorRetry();" in method_body(strip_comments(main_java), "onCreate")
          and "Haptics.play(MainActivity.this, Haptics.TAP);" in retry_setup
          and "retryLoad();" in retry_setup
          and "R.id.error_retry" in retry_setup)
    check("every drawer row shares the fixed DRAWER_TAP cue with no per-row effect",
          "private void addDrawerItem(int iconRes, int titleRes," in main_java
          and "private DrawerRow createDrawerRow(final int iconRes, int titleRes,"
          in main_java
          and all(("R.drawable.%s, R.string.%s" % (icon, title)) in main_java
                  for icon, title in (
                      ("ic_menu_home", "menu_home"),
                      ("ic_menu_refresh", "menu_refresh"),
                      ("ic_menu_share", "menu_share"),
                      ("ic_menu_copy", "menu_copy_link"),
                      ("ic_menu_browser", "menu_browser"),
                      ("ic_settings", "settings_title"),
                      ("ic_menu_exit", "menu_exit"),
                  ))
          and "Haptics.play(MainActivity.this, Haptics.DRAWER_TAP);" in main_java
          and "hapticEffect" not in main_java)
    logo_click = method_body(strip_comments(main_java), "registerDrawerLogoClick")
    spin = method_body(strip_comments(main_java), "startDrawerLogoSpin")
    check("logo taps use LOGO_TAP and the 5-tap spin starts with LOGO_SPIN",
          "Haptics.play(this, Haptics.LOGO_TAP);" in logo_click
          and "startDrawerLogoSpin();" in logo_click
          and "Haptics.play(this, Haptics.LOGO_SPIN);" in spin
          and spin.find("animator.start();") < spin.find("Haptics.LOGO_SPIN"))
    back_body = method_body(strip_comments(main_java), "onBackPressed")
    check("back button/gesture has drawer-close, page-back, exit and first-press cues",
          back_body.find("Haptics.DRAWER_CLOSE") < back_body.find("closeDrawer(null);")
          and back_body.find("Haptics.NAV_BACK") < back_body.find("webView.goBack();")
          and back_body.find("Haptics.EXIT") < back_body.find("finish();")
          and "Haptics.play(this, Haptics.TAP);" in back_body)
    error_body = method_body(strip_comments(main_java), "showErrorView")
    check("load errors and renderer crashes play the error thud",
          "Haptics.play(this, Haptics.ERROR);" in error_body
          and "Haptics.play(MainActivity.this, Haptics.ERROR);" in main_java
          and "onRenderProcessGone" in main_java)
    dialog_body = method_body(strip_comments(main_java), "showPrivacyDialog")
    check("privacy dialog link/tap/success haptics",
          "Haptics.play(MainActivity.this, Haptics.LINK);" in dialog_body
          and "Haptics.play(MainActivity.this, Haptics.TAP);" in dialog_body
          and "Haptics.play(MainActivity.this, Haptics.SUCCESS);" in dialog_body
          and dialog_body.find("Haptics.SUCCESS") < dialog_body.find("setPrivacyAgreed"))
    configure_body = method_body(strip_comments(main_java), "configureWebView")
    page_finished = method_body(strip_comments(main_java), "onPageFinished")
    commit_visible = method_body(strip_comments(main_java), "onPageCommitVisible")
    check("main WebView attaches the haptics bridge and installs its click script",
          "WebHaptics.attach(webView, this);" in configure_body
          and "WebHaptics.install(view);" in page_finished
          and "WebHaptics.install(view);" in commit_visible)

    # --- 其他页面 / 控件 --------------------------------------------------
    privacy_go_back = method_body(strip_comments(privacy), "goBack")
    privacy_resume = method_body(strip_comments(privacy), "onResume")
    check("privacy reader wires back and link haptics with anchor",
          "Haptics.play(this, Haptics.NAV_BACK);" in privacy_go_back
          and privacy_go_back.find("Haptics.NAV_BACK")
          < privacy_go_back.find("finish();")
          and "Haptics.play(PrivacyActivity.this, Haptics.LINK);" in privacy
          and "Haptics.setAnchor(getWindow().getDecorView());" in privacy_resume)
    drag_body = method_body(strip_comments(ball), "onTouchEvent")
    snap_body = method_body(strip_comments(ball), "snapToNearestEdge")
    check("floating button drag/snap has pickup and snap cues",
          "Haptics.play(getContext(), Haptics.DRAG_START);" in drag_body
          and "Haptics.play(context, Haptics.SNAP);" in snap_body
          and snap_body.find("AppSettings.setBallYFraction") < snap_body.find("Haptics.SNAP"))
    check("About dialog links play LINK, URL copy plays SUCCESS, close buttons TAP",
          about.count("Haptics.play(activity, Haptics.LINK);") == 2
          and about.count("Haptics.play(activity, Haptics.TAP)") == 3
          and "Haptics.play(activity, Haptics.SUCCESS);" in about)

    # --- SplashView 触感 --------------------------------------------------
    cross_offset = java_long(splash, "INFINITY_CROSS_HAPTIC_OFFSET_MS")
    load_interval = java_long(splash, "LOADING_HAPTIC_INTERVAL_MS")
    load_max = java_long(splash, "LOADING_HAPTIC_MAX_TICKS")
    check("splash haptic constants define crossing offset and capped load ticks",
          cross_offset is not None and 0 < cross_offset < 600
          and load_interval == 750
          and load_max == 8)
    intro_start = java_long(splash, "DOODLE_START")
    inf_start = java_long(splash, "INFINITY_START")
    word_start = java_long(splash, "WORD_START")
    word_dur = java_long(splash, "WORD_DURATION")
    swash_start = java_long(splash, "SWASH_START")
    intro_ms = java_long(splash, "INTRO_MS")
    parts_match = re.search(r"WORD_PARTS\s*=\s*\{(.*?)\};", splash, re.S)
    parts = []
    if parts_match:
        for row in re.findall(r"\{([^{}]+)\}", parts_match.group(1)):
            vals = [float(x.rstrip("fF")) for x in
                    re.findall(r"-?[0-9]+(?:\.[0-9]+)?[fF]?", row)]
            if len(vals) == 6:
                parts.append(vals)
    weight_sum = sum(p[5] for p in parts)
    beats = []
    if None not in (intro_start, inf_start, word_start, word_dur, swash_start,
                    intro_ms, cross_offset) and parts:
        beats = [
            (intro_start, "SPLASH_DOODLE"),
            (inf_start, "SPLASH_INFINITY_START"),
            (inf_start + cross_offset, "SPLASH_INFINITY_CROSS"),
        ]
        consumed = 0.0
        for p in parts:
            at = word_start + round(word_dur * (consumed / weight_sum))
            beats.append((at, "SPLASH_DOT" if p[5] < 0.4 else "SPLASH_WORD"))
            consumed += p[5]
        beats.append((swash_start, "SPLASH_SWASH"))
        beats.sort(key=lambda pair: pair[0])
    check("intro beats cover doodle, infinity start + crossing, 11 letters, swash",
          len(beats) == 15
          and beats[0] == (30, "SPLASH_DOODLE")
          and (inf_start, "SPLASH_INFINITY_START") in beats
          and (inf_start + cross_offset, "SPLASH_INFINITY_CROSS") in beats
          and sum(1 for _, fx in beats if fx == "SPLASH_WORD") == 9
          and sum(1 for _, fx in beats if fx == "SPLASH_DOT") == 2
          and (swash_start, "SPLASH_SWASH") in beats
          and (700, "SPLASH_WORD") in beats
          and all(0 <= at < intro_ms for at, _ in beats)
          and [at for at, _ in beats] == sorted(at for at, _ in beats),
          "beats=%s" % beats)
    # 交叉点击拍在 510 ms，落在 60 fps 的 500-533 ms 交叉窗口内。
    check("infinity crossing beat is inside the 500-533 ms crossing window",
          None not in (inf_start, cross_offset)
          and 500 <= inf_start + cross_offset <= 533,
          "cross=%s" % (None if inf_start is None else inf_start + cross_offset))
    build_beats = method_body(strip_comments(splash), "buildIntroHapticBeats")
    check("buildIntroHapticBeats ties each beat to Haptics cues and sorts by playhead",
          all(token in build_beats for token in (
              "new HapticBeat(DOODLE_START, Haptics.SPLASH_DOODLE, 1f)",
              "new HapticBeat(INFINITY_START, Haptics.SPLASH_INFINITY_START, 1f)",
              "INFINITY_START + INFINITY_CROSS_HAPTIC_OFFSET_MS",
              "Haptics.SPLASH_INFINITY_CROSS",
              "WORD_START",
              "WORD_DURATION * (consumed / TOTAL_WORD_WEIGHT)",
              "int effect = weight < 0.4f ? Haptics.SPLASH_DOT : Haptics.SPLASH_WORD;",
              "beats.add(new HapticBeat(at, effect, intensity));",
              "new HapticBeat(SWASH_START, Haptics.SPLASH_SWASH, 1f)",
              "beats.get(j).atMs > value.atMs",
              "toArray(new HapticBeat[0])")))
    check("word beat intensity distinguishes dots from full letters",
          "float intensity = 0.55f + 0.45f * Math.min(1f, weight / 1.4f);"
          in build_beats
          and "Haptics.SPLASH_DOT" in build_beats)
    dispatch_intro = method_body(strip_comments(splash), "dispatchIntroHaptics")
    dispatch_loading = method_body(strip_comments(splash), "dispatchLoadingHaptics")
    on_draw = method_body(strip_comments(splash), "onDraw")
    check("onDraw dispatches intro beats only while the splash is actually animating",
          "if (!introDone && clockStarted && animating) {" in on_draw
          and "dispatchIntroHaptics(elapsed);" in on_draw
          and "elapsed >= INTRO_HAPTIC_BEATS[nextIntroHaptic].atMs" in dispatch_intro
          and "Haptics.play(getContext(), beat.effect, beat.scale);" in dispatch_intro
          and "nextIntroHaptic" in dispatch_intro)
    check("loading ticks fire one spin cue + one tick per 750 ms half-turn, max 8",
          "if (!loadingHapticStarted)" in dispatch_loading
          and "Haptics.play(getContext(), Haptics.SPIN);" in dispatch_loading
          and "Math.min(LOADING_HAPTIC_MAX_TICKS," in dispatch_loading
          and "t / LOADING_HAPTIC_INTERVAL_MS" in dispatch_loading
          and "if (target > loadingHapticTicks)" in dispatch_loading
          and "Haptics.play(getContext(), Haptics.SPLASH_LOADING_TICK);"
          in dispatch_loading
          and on_draw.find("drawLoading(canvas, playheadMs - loadingStartPlayheadMs);")
          < on_draw.find("dispatchLoadingHaptics(playheadMs - loadingStartPlayheadMs);")
          and "if (animating && !dismissing)" in on_draw)
    start_loading = method_body(strip_comments(splash), "startLoading")
    check("startLoading resets the loading haptic state before invalidating",
          "loadingHapticStarted = false;" in start_loading
          and "loadingHapticTicks = 0;" in start_loading
          and start_loading.find("loadingHapticStarted = false;")
          < start_loading.find("invalidate();"))
    # 使用源码中的常量模拟两个派发状态机。
    if load_interval and load_max:
        spin_calls = 0
        tick_calls = 0
        ticks = 0
        started = False
        # 50 ms 的帧一直采样到 90 s，覆盖每个 750 ms 边界，并远超
        # 8 次 tick 的上限（6000 ms）。
        samples = list(range(0, 90001, 50))
        for t in samples:
            if not started:
                started = True
                spin_calls += 1
            target = min(load_max, t // load_interval)
            if target > ticks:
                ticks = target
                tick_calls += 1
        # 单次大幅跳跃（0 -> 5000）也只能播放一次 tick。
        jump_ticks = 1 if min(load_max, 5000 // load_interval) > 0 else 0
        check("loading haptic model: one start cue, single tick per frame, stops at 8",
              spin_calls == 1 and tick_calls == 8 and ticks == 8
              and jump_ticks == 1)
    # 60 fps 下的开屏击拍投递模型：每个击拍恰好触发一次，
    # 按计划顺序，绝不在其播放头时刻之前，且全部在 INTRO_MS 之前完成。
    if beats:
        fired = []
        next_i = 0
        # 与动画相同的播放头步长控制：步长上限，首帧为 0
        playhead = 0
        last = 0
        times = [0]
        for frame in range(1, 200):
            wall = frame * 17
            dt = wall - last
            last = wall
            step = min(dt, 21)
            playhead = min(intro_ms, playhead + step)
            times.append(playhead)
            if playhead >= intro_ms:
                break
        for t in times:
            while next_i < len(beats) and t >= beats[next_i][0]:
                fired.append(beats[next_i])
                next_i += 1
        check("60 fps playhead delivers all 15 intro beats once, in order",
              fired == beats and len(fired) == 15)
    else:
        check("60 fps playhead delivers all 15 intro beats once, in order",
              False)

    # --- WebHaptics JS 桥接 -----------------------------------------------
    check("WebHaptics uses an app-prefixed bridge and click-bound flag",
          'private static final String BRIDGE_NAME = "__limitlessHapticsBridge";' in web
          and "__limitlessHapticsClickBound" in web)
    check("WebHaptics bridge exposes only two no-arg @JavascriptInterface taps",
          web.count("@JavascriptInterface") == 2
          and "@JavascriptInterface\n        public void linkTap()" in web
          and "@JavascriptInterface\n        public void buttonTap()" in web
          and "Haptics.play(context, effect);" in web
          and "play(Haptics.LINK);" in web
          and "play(Haptics.TAP);" in web
          and "now - lastPlayedAt < THROTTLE_MS" in web
          and "THROTTLE_MS = 45L" in web)
    check("bridge attaches with @JavascriptInterface and script installs via evaluateJavascript",
          "addJavascriptInterface(" in web
          and "new Bridge(context.getApplicationContext()), BRIDGE_NAME" in web
          and "webView.evaluateJavascript(SCRIPT, null);" in web
          and "e.isTrusted===false" in web
          and "addEventListener('click'" in web
          and ",true);" in web)
    if (CLASSES / "cn" / "net" / "limitless" / "WebHaptics.class").exists() and shutil.which("node"):
        consts = javap(["-p", "-constants", "-classpath", str(CLASSES),
                        "cn.net.limitless.WebHaptics"])
        m = re.search(r"static final java\.lang\.String SCRIPT = (\".*\");",
                      consts)
        script = json.loads(m.group(1)) if m else ""
        node_js = r"""
const vm = require('vm');
const script = %s;
const calls = {link: 0, button: 0, listeners: 0, capture: 0};
const listeners = [];
const document = {
  addEventListener(type, fn, capture) {
    calls.listeners++;
    if (type === 'click') calls.capture += capture === true ? 1 : 0;
    listeners.push(fn);
  }
};
const window = { __limitlessHapticsBridge: {
  linkTap() { calls.link++; },
  buttonTap() { calls.button++; }
}};
const context = vm.createContext({window, document});
vm.runInContext(script, context);
vm.runInContext(script, context);
function target(linkMatch, buttonMatch) {
  return { closest(sel) {
    if (sel.indexOf('a[href]') >= 0) return linkMatch ? {} : null;
    return buttonMatch ? {} : null;
  }};
}
for (const fn of listeners) {
  fn({isTrusted: true, target: target(true, false)});
  fn({isTrusted: true, target: target(false, true)});
  fn({isTrusted: true, target: target(false, false)});
  fn({isTrusted: false, target: target(true, true)});
}
if (listeners.length !== 1) throw new Error('listener duplicated: ' + listeners.length);
if (calls.link !== 1) throw new Error('link calls: ' + calls.link);
if (calls.button !== 1) throw new Error('button calls: ' + calls.button);
if (calls.capture !== 1) throw new Error('capture flag missing');
process.stdout.write(JSON.stringify({ok: true, scriptLen: script.length, calls}));
""" % json.dumps(script)
        node = subprocess.run(["node"], input=node_js.encode("utf-8"),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=30)
        node_ok = node.returncode == 0
        node_out = node.stdout.decode("utf-8", "replace").strip()
        node_err = node.stderr.decode("utf-8", "replace").strip()
        check("Node mock: script installs one capture listener and maps link/button/synthetic clicks",
              node_ok and '"ok":true' in node_out.replace(" ", "")
              and '"link":1' in node_out.replace(" ", "")
              and '"button":1' in node_out.replace(" ", ""),
              "out=%r err=%r" % (node_out, node_err))
    else:
        check("Node mock: script installs one capture listener and maps link/button/synthetic clicks",
              False, "build/classes or node missing")
    if (CLASSES / "cn" / "net" / "limitless" / "WebHaptics$Bridge.class").exists():
        bridge = javap(["-p", "-v", "-classpath", str(CLASSES),
                        "cn.net.limitless.WebHaptics$Bridge"])
        check("compiled bridge methods carry @JavascriptInterface",
              bridge.count("android.webkit.JavascriptInterface") >= 2
              and "public void linkTap();" in bridge
              and "public void buttonTap();" in bridge)
    else:
        check("compiled bridge methods carry @JavascriptInterface", False)

    failed = 0
    for name, ok, detail in CHECKS:
        print(("PASS  " if ok else "FAIL  ") + name
              + ((" — " + detail) if (detail and not ok) else ""))
        if not ok:
            failed += 1
    print()
    print("%d/%d PASS" % (len(CHECKS) - failed, len(CHECKS)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
