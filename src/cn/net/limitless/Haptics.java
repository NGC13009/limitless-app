package cn.net.limitless;

import android.content.Context;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.VibrationAttributes;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.os.VibratorManager;
import android.view.HapticFeedbackConstants;
import android.view.View;

import java.lang.ref.WeakReference;

/**
 * 集中式线性马达触感。每个交互都在这里命名一个语义效果，
 * 而不是直接调用 Vibrator。
 *
 * 首选路径是平台自身的触感反馈：
 * View.performHapticFeedback() 配合 HapticFeedbackConstants 将
 * 语义触摸效果经由 WindowManagerService / VibratorService 路由，
 * OEM 在此将其映射为调校过的马达波形或 LRA 原语。这与设备上
 * 系统按钮、开关、键盘和时钟刻度所用的是同一条路径，
 * 因此轻点、链接、开关、确认/拒绝、拖动开始、
 * 手势阈值和分段刻度感觉像手机的原生触摸，
 * 而不是自定义的嗡嗡震动。仅在较新平台存在的
 * HapticFeedbackConstants 通过 Build.VERSION.SDK_INT 门控（见
 * preferredNativeFeedback()）。
 *
 * 没有精确原生常量的效果（方向前进/后退、抽屉
 * 打开/关闭、吸附/碰撞、刷新、退出、旋转以及开屏笔画）
 * 在设备支持时使用 VibrationEffect.Composition 原语，
 * 否则才回退到原生手势/上下文常量、预定义
 * 效果（EFFECT_CLICK / TICK / HEAVY_CLICK / DOUBLE_CLICK），最后是
 * 波形。支持情况逐原语查询，每个组合也
 * 逐项记录失败，因此一个不受支持的原语或一个
 * 被拒绝的效果绝不会把整个应用推到波形路径
 * （所有原语全有或全无的门控是错误做法：在不支持每种原语的
 * 设备上，整个应用都会退回到普通的
 * 时长/振幅脉冲）。
 *
 * 侧栏 logo 彩蛋（LOGO_TAP / LOGO_SPIN）和每个侧栏行
 * （DRAWER_TAP）只跳过首选原生常量，因为该路径
 * 保留系统自身的强度，而不是用户的强度档位。它们的
 * 步长为满量程（1.0 / 振幅 255），调用方使用默认
 * intensity，因此组合或波形播放会落在当前配置档位
 * （0.60 / 0.85 / 1.00）能产生的最强反馈上。组合
 * 原语仍是主要路径，原生手势/点击加预定义回退
 * 仍在波形之前，因此没有可用 LRA 原语的设备
 * 仍能获得系统调校的提示，而不是退化为普通振动。
 *
 * API 30+ 上直接由 Vibrator 播放使用 VibrationAttributes.USAGE_TOUCH。
 * API 26 的 VibrationEffect/振幅控制以及 API 30/31/预定义类型位于嵌套类中，
 * 仅在 SDK 门控之后加载；外层类从不引用它们，API 24/25 使用旧版
 * Vibrator 时序模式。所有播放
 * 都在主线程运行（网页桥接从它自己的后台
 * 线程调用），锚点 View 是由每个 Activity 在
 * onResume 中设置的 WeakReference，设备/能力探测只缓存一次。
 * 缺少锚点、原生调用失败、原语被拒或任何框架
 * 异常都只会落入下一条路径，绝不破坏
 * 交互。
 *
 * 用户设置是唯一的门控。强度缩放原语 scale
 * 和波形振幅；平台原生触感效果保留
 * 系统赋予它们的强度。
 */
final class Haptics {

    // 原生应用交互。
    static final int TAP = 1;
    static final int LINK = 2;
    static final int TOGGLE_ON = 3;
    static final int TOGGLE_OFF = 4;
    static final int SELECT = 5;
    static final int SLIDER_TICK = 6;
    static final int NAV_BACK = 7;
    static final int NAV_FORWARD = 8;
    static final int DRAWER_OPEN = 9;
    static final int DRAWER_CLOSE = 10;
    static final int DRAG_START = 11;
    static final int SNAP = 12;
    static final int SUCCESS = 13;
    static final int ERROR = 14;
    static final int REFRESH = 15;
    static final int EXIT = 16;
    static final int SPIN = 17;
    static final int SWIPE_ARM = 18;
    static final int SWIPE_TICK = 19;
    static final int FAVORITE_ADD = 20;
    static final int FAVORITE_REMOVE = 21;
    static final int REORDER_TICK = 22;
    static final int LOGO_TAP = 23;
    static final int LOGO_SPIN = 24;
    static final int DRAWER_TAP = 25;

    // 开屏 intro / 加载节拍。由 SplashView 在
    // 与绘制图层相同的动画播放头位置播放，因此暂停
    // 开屏也会暂停其触感。
    static final int SPLASH_DOODLE = 30;
    static final int SPLASH_INFINITY_START = 31;
    static final int SPLASH_INFINITY_CROSS = 32;
    static final int SPLASH_WORD = 33;
    static final int SPLASH_SWASH = 34;
    static final int SPLASH_LOADING_TICK = 35;
    static final int SPLASH_DOT = 36;

    // 来自 VibrationEffect.Composition 的组合原语 ID（API 30）。
    // 它们使用纯 int 而非直接引用，因此
    // 在 API 26-29 上加载本类时永远不需要较新的嵌套类；verify_haptics.py 会
    // 对照编译 SDK 的常量检查这些值。
    private static final int P_CLICK = 1;       // 对应 PRIMITIVE_CLICK（轻点）
    private static final int P_THUD = 2;        // 对应 PRIMITIVE_THUD（重击）
    private static final int P_SPIN = 3;        // 对应 PRIMITIVE_SPIN（旋转）
    private static final int P_QUICK_RISE = 4;  // 对应 PRIMITIVE_QUICK_RISE（快速上扬）
    private static final int P_QUICK_FALL = 6;  // 对应 PRIMITIVE_QUICK_FALL（快速下坠）
    private static final int P_TICK = 7;        // 对应 PRIMITIVE_TICK（刻度）
    private static final int P_LOW_TICK = 8;    // 对应 PRIMITIVE_LOW_TICK（轻刻度）

    // 发送给框架支持查询的有序列表。
    private static final int[] PRIMITIVE_ORDER = {
            P_CLICK, P_THUD, P_SPIN, P_QUICK_RISE, P_QUICK_FALL, P_TICK, P_LOW_TICK,
    };

    // 当设备缺少某个原语时，使用它确实支持的
    // 最接近原语，而不是丢弃整个组合。按
    // 原语 id（1..8）索引。每条链都以 CLICK 结尾，因此任何
    // 支持一种原语的设备都能保留组合。
    private static final int[][] PRIMITIVE_FALLBACKS = new int[9][];

    static {
        PRIMITIVE_FALLBACKS[P_CLICK] = new int[]{P_CLICK, P_TICK, P_LOW_TICK};
        PRIMITIVE_FALLBACKS[P_THUD] = new int[]{P_THUD, P_CLICK, P_LOW_TICK};
        PRIMITIVE_FALLBACKS[P_SPIN] = new int[]{
                P_SPIN, P_QUICK_RISE, P_TICK, P_CLICK};
        PRIMITIVE_FALLBACKS[P_QUICK_RISE] = new int[]{
                P_QUICK_RISE, P_TICK, P_CLICK};
        PRIMITIVE_FALLBACKS[P_QUICK_FALL] = new int[]{
                P_QUICK_FALL, P_LOW_TICK, P_TICK, P_CLICK};
        PRIMITIVE_FALLBACKS[P_TICK] = new int[]{P_TICK, P_LOW_TICK, P_CLICK};
        PRIMITIVE_FALLBACKS[P_LOW_TICK] = new int[]{
                P_LOW_TICK, P_TICK, P_CLICK};
    }

    // 与 VibrationEffect.EFFECT_* 常量一致（API 29 预定义效果）；
    // 用纯 int 保存，避免 API 24/25 加载外层 Haptics 时解析 VibrationEffect。
    private static final int PREDEFINED_CLICK = 0;
    private static final int PREDEFINED_DOUBLE_CLICK = 1;
    private static final int PREDEFINED_TICK = 2;
    private static final int PREDEFINED_HEAVY_CLICK = 5;
    private static final int[] PREDEFINED_IDS = {
            PREDEFINED_CLICK,
            PREDEFINED_DOUBLE_CLICK,
            PREDEFINED_TICK,
            PREDEFINED_HEAVY_CLICK,
    };
    private static final int PREDEFINED_SLOTS = 6;
    private static final int EFFECT_SLOTS = 64;

    private static final float DEFAULT_STRENGTH_SCALE = 0.85f;
    private static final float SOFT_STRENGTH_SCALE = 0.60f;
    private static final float STRONG_STRENGTH_SCALE = 1.00f;

    // HapticFeedbackConstants.TOGGLE_ON/OFF、DRAG_START、
    // GESTURE_THRESHOLD_ACTIVATE 和 SEGMENT_TICK/FREQUENT_TICK 自 Android 15
    // （API 35）起公开；CONFIRM/REJECT 自 Android 11（API 30）起公开。
    private static final int NATIVE_EXTRA_API = 35;
    private static final int NATIVE_CONFIRM_API = 30;

    // 振动器及其能力在进程运行期间不会改变。
    // 只探测一次，避免开屏密集的节拍计划在每拍
    // 都执行若干系统服务调用。
    private static volatile Device cachedDevice;

    // 逐效果 / 逐预定义效果的拒绝标记。效果只跳过
    // 实际失败的路径；这刻意不是全局的
    // “禁用组合”开关。
    private static final boolean[] compositionRejected = new boolean[EFFECT_SLOTS];
    private static final boolean[] predefinedRejected =
            new boolean[PREDEFINED_SLOTS];

    // 当前前台 Activity 的 decor view，仅用作
    // View.performHapticFeedback() 的来源。每个 Activity
    // 在 onResume 中刷新它；已分离/被回收的视图只会
    // 落入 Vibrator。
    private static WeakReference<View> anchorRef;
    private static final Handler mainHandler = new Handler(Looper.getMainLooper());

    private static final class Device {
        final Vibrator vibrator;
        final boolean hasVibrator;
        final boolean amplitudeControl;
        final boolean primitiveSupportKnown;
        final boolean[] primitiveSupported;
        final boolean predefinedSupportKnown;
        final boolean[] predefinedSupported;

        Device(Vibrator vibrator, boolean hasVibrator, boolean amplitudeControl,
               boolean primitiveSupportKnown, boolean[] primitiveSupported,
               boolean predefinedSupportKnown, boolean[] predefinedSupported) {
            this.vibrator = vibrator;
            this.hasVibrator = hasVibrator;
            this.amplitudeControl = amplitudeControl;
            this.primitiveSupportKnown = primitiveSupportKnown;
            this.primitiveSupported = primitiveSupported;
            this.predefinedSupportKnown = predefinedSupportKnown;
            this.predefinedSupported = predefinedSupported;
        }
    }

    private Haptics() {
    }

    /** 刷新用于 View.performHapticFeedback() 的 decor view。 */
    static void setAnchor(View view) {
        anchorRef = view == null ? null : new WeakReference<>(view);
    }

    private static View attachedAnchor() {
        WeakReference<View> ref = anchorRef;
        if (ref == null) {
            return null;
        }
        View view = ref.get();
        return view != null && view.isAttachedToWindow() ? view : null;
    }

    /**
     * 效果的一步：API 30+ 的框架原语及其 scale，
     * 以及供波形路径使用的等效回退脉冲（其前的静默、
     * 持续时间，以及 1..255 的基础振幅）。
     */
    private static final class Step {
        final int primitive;
        final float scale;
        final int gapMs;
        final int onMs;
        final int amplitude;

        Step(int primitive, float scale, int gapMs, int onMs, int amplitude) {
            this.primitive = primitive;
            this.scale = scale;
            this.gapMs = gapMs;
            this.onMs = onMs;
            this.amplitude = amplitude;
        }
    }

    private static Step step(int primitive, float scale, int gapMs, int onMs,
                             int amplitude) {
        return new Step(primitive, scale, gapMs, onMs, amplitude);
    }

    private static final Step[] E_TAP = {
            step(P_CLICK, 0.45f, 0, 10, 110),
    };
    private static final Step[] E_LINK = {
            step(P_TICK, 0.60f, 0, 7, 130),
            step(P_CLICK, 0.30f, 14, 6, 75),
    };
    private static final Step[] E_TOGGLE_ON = {
            step(P_TICK, 0.40f, 0, 7, 85),
            step(P_QUICK_RISE, 0.65f, 14, 14, 150),
    };
    private static final Step[] E_TOGGLE_OFF = {
            step(P_QUICK_FALL, 0.55f, 0, 14, 145),
            step(P_LOW_TICK, 0.35f, 14, 8, 75),
    };
    private static final Step[] E_SELECT = {
            step(P_TICK, 0.40f, 0, 8, 90),
    };
    private static final Step[] E_SLIDER_TICK = {
            step(P_LOW_TICK, 0.30f, 0, 5, 65),
    };
    private static final Step[] E_SWIPE_TICK = {
            step(P_LOW_TICK, 0.26f, 0, 5, 55),
    };
    private static final Step[] E_FAVORITE_ADD = {
            step(P_TICK, 0.35f, 0, 7, 82),
            step(P_QUICK_RISE, 0.40f, 14, 12, 120),
    };
    private static final Step[] E_FAVORITE_REMOVE = {
            step(P_QUICK_FALL, 0.40f, 0, 12, 110),
            step(P_LOW_TICK, 0.30f, 14, 8, 72),
    };
    private static final Step[] E_REORDER_TICK = {
            step(P_LOW_TICK, 0.28f, 0, 5, 62),
    };
    private static final Step[] E_NAV_BACK = {
            step(P_QUICK_FALL, 0.55f, 0, 14, 150),
            step(P_LOW_TICK, 0.40f, 16, 10, 85),
    };
    private static final Step[] E_NAV_FORWARD = {
            step(P_TICK, 0.35f, 0, 7, 80),
            step(P_QUICK_RISE, 0.60f, 12, 14, 155),
    };
    private static final Step[] E_DRAWER_OPEN = {
            step(P_QUICK_RISE, 0.50f, 0, 12, 125),
            step(P_CLICK, 0.30f, 12, 7, 80),
    };
    private static final Step[] E_DRAWER_CLOSE = {
            step(P_QUICK_FALL, 0.45f, 0, 12, 115),
    };
    private static final Step[] E_DRAG_START = {
            step(P_LOW_TICK, 0.40f, 0, 7, 80),
    };
    private static final Step[] E_SNAP = {
            step(P_LOW_TICK, 0.35f, 0, 8, 85),
            step(P_THUD, 0.50f, 16, 18, 150),
    };
    private static final Step[] E_SUCCESS = {
            step(P_TICK, 0.35f, 0, 7, 85),
            step(P_CLICK, 0.55f, 26, 10, 125),
    };
    private static final Step[] E_ERROR = {
            step(P_THUD, 0.60f, 0, 24, 175),
            step(P_QUICK_FALL, 0.45f, 30, 16, 115),
    };
    private static final Step[] E_REFRESH = {
            step(P_TICK, 0.35f, 0, 7, 80),
            step(P_QUICK_RISE, 0.45f, 14, 11, 130),
    };
    private static final Step[] E_EXIT = {
            step(P_QUICK_FALL, 0.45f, 0, 14, 130),
            step(P_THUD, 0.55f, 30, 20, 160),
    };
    private static final Step[] E_SPIN = {
            step(P_LOW_TICK, 0.30f, 0, 7, 75),
            step(P_SPIN, 0.55f, 16, 50, 140),
    };
    // 满量程 logo 彩蛋提示：没有首选原生映射（见
    // 类注释），因此由配置的强度档位缩放它们；组合
    // 优先，然后是原生/预定义回退，最后是波形。
    private static final Step[] E_LOGO_TAP = {
            step(P_THUD, 1.0f, 0, 18, 255),
    };
    private static final Step[] E_LOGO_SPIN = {
            step(P_THUD, 1.0f, 0, 18, 255),
            step(P_SPIN, 1.0f, 16, 50, 255),
    };
    // 由每个侧栏行（功能按钮和收藏）共享：满
    // 量程，组合原语优先，然后是与 logo 提示
    // 相同的原生/预定义回退。
    private static final Step[] E_DRAWER_TAP = {
            step(P_THUD, 1.0f, 0, 18, 255),
    };
    private static final Step[] E_SWIPE_ARM = {
            step(P_TICK, 0.35f, 0, 6, 75),
    };
    private static final Step[] E_SPLASH_DOODLE = {
            step(P_TICK, 0.34f, 0, 8, 72),
    };
    private static final Step[] E_SPLASH_INFINITY_START = {
            step(P_LOW_TICK, 0.40f, 0, 8, 85),
            step(P_QUICK_RISE, 0.55f, 14, 15, 140),
    };
    private static final Step[] E_SPLASH_INFINITY_CROSS = {
            step(P_CLICK, 0.42f, 0, 8, 105),
    };
    private static final Step[] E_SPLASH_WORD = {
            step(P_LOW_TICK, 0.40f, 0, 7, 80),
    };
    private static final Step[] E_SPLASH_SWASH = {
            step(P_QUICK_RISE, 0.40f, 0, 10, 105),
            step(P_QUICK_FALL, 0.45f, 12, 11, 115),
    };
    private static final Step[] E_SPLASH_LOADING_TICK = {
            step(P_TICK, 0.30f, 0, 6, 70),
    };
    private static final Step[] E_SPLASH_DOT = {
            step(P_TICK, 0.28f, 0, 5, 60),
    };

    private static Step[] spec(int effect) {
        switch (effect) {
            case TAP: return E_TAP;
            case LINK: return E_LINK;
            case TOGGLE_ON: return E_TOGGLE_ON;
            case TOGGLE_OFF: return E_TOGGLE_OFF;
            case SELECT: return E_SELECT;
            case SLIDER_TICK: return E_SLIDER_TICK;
            case SWIPE_TICK: return E_SWIPE_TICK;
            case FAVORITE_ADD: return E_FAVORITE_ADD;
            case FAVORITE_REMOVE: return E_FAVORITE_REMOVE;
            case REORDER_TICK: return E_REORDER_TICK;
            case NAV_BACK: return E_NAV_BACK;
            case NAV_FORWARD: return E_NAV_FORWARD;
            case DRAWER_OPEN: return E_DRAWER_OPEN;
            case DRAWER_CLOSE: return E_DRAWER_CLOSE;
            case DRAG_START: return E_DRAG_START;
            case SNAP: return E_SNAP;
            case SUCCESS: return E_SUCCESS;
            case ERROR: return E_ERROR;
            case REFRESH: return E_REFRESH;
            case EXIT: return E_EXIT;
            case SPIN: return E_SPIN;
            case LOGO_TAP: return E_LOGO_TAP;
            case LOGO_SPIN: return E_LOGO_SPIN;
            case DRAWER_TAP: return E_DRAWER_TAP;
            case SWIPE_ARM: return E_SWIPE_ARM;
            case SPLASH_DOODLE: return E_SPLASH_DOODLE;
            case SPLASH_INFINITY_START: return E_SPLASH_INFINITY_START;
            case SPLASH_INFINITY_CROSS: return E_SPLASH_INFINITY_CROSS;
            case SPLASH_WORD: return E_SPLASH_WORD;
            case SPLASH_SWASH: return E_SPLASH_SWASH;
            case SPLASH_LOADING_TICK: return E_SPLASH_LOADING_TICK;
            case SPLASH_DOT: return E_SPLASH_DOT;
            default: return null;
        }
    }

    /**
     * 交互对应的系统原生触感反馈常量，如果此 API 级别上
     * 没有该平台常量，或者该效果是自定义组合
     * （见 fallbackNativeFeedback / spec），则为 -1。
     */
    private static int preferredNativeFeedback(int effect) {
        int sdk = Build.VERSION.SDK_INT;
        switch (effect) {
            case TAP:
                return HapticFeedbackConstants.VIRTUAL_KEY;
            case LINK:
                return HapticFeedbackConstants.KEYBOARD_TAP;
            case SELECT:
                return HapticFeedbackConstants.CLOCK_TICK;
            case SLIDER_TICK:
                return sdk >= NATIVE_EXTRA_API
                        ? HapticFeedbackConstants.SEGMENT_TICK
                        : HapticFeedbackConstants.CLOCK_TICK;
            case SWIPE_TICK:
                return sdk >= NATIVE_EXTRA_API
                        ? HapticFeedbackConstants.SEGMENT_FREQUENT_TICK
                        : HapticFeedbackConstants.CLOCK_TICK;
            case REORDER_TICK:
                return sdk >= NATIVE_EXTRA_API
                        ? HapticFeedbackConstants.SEGMENT_TICK
                        : HapticFeedbackConstants.CLOCK_TICK;
            case SWIPE_ARM:
                return sdk >= NATIVE_EXTRA_API
                        ? HapticFeedbackConstants.GESTURE_THRESHOLD_ACTIVATE
                        : HapticFeedbackConstants.CLOCK_TICK;
            case TOGGLE_ON:
                return sdk >= NATIVE_EXTRA_API
                        ? HapticFeedbackConstants.TOGGLE_ON : -1;
            case TOGGLE_OFF:
                return sdk >= NATIVE_EXTRA_API
                        ? HapticFeedbackConstants.TOGGLE_OFF : -1;
            case DRAG_START:
                return sdk >= NATIVE_EXTRA_API
                        ? HapticFeedbackConstants.DRAG_START : -1;
            case SUCCESS:
                return sdk >= NATIVE_CONFIRM_API
                        ? HapticFeedbackConstants.CONFIRM : -1;
            case FAVORITE_ADD:
                return sdk >= NATIVE_CONFIRM_API
                        ? HapticFeedbackConstants.CONFIRM : -1;
            case FAVORITE_REMOVE:
                return sdk >= NATIVE_EXTRA_API
                        ? HapticFeedbackConstants.TOGGLE_OFF : -1;
            case ERROR:
                return sdk >= NATIVE_CONFIRM_API
                        ? HapticFeedbackConstants.REJECT : -1;
            case SPLASH_DOODLE:
                return HapticFeedbackConstants.KEYBOARD_TAP;
            case SPLASH_INFINITY_START:
                return HapticFeedbackConstants.GESTURE_START;
            case SPLASH_INFINITY_CROSS:
                return HapticFeedbackConstants.CONTEXT_CLICK;
            case SPLASH_WORD:
                return HapticFeedbackConstants.CLOCK_TICK;
            case SPLASH_DOT:
                return sdk >= NATIVE_EXTRA_API
                        ? HapticFeedbackConstants.SEGMENT_FREQUENT_TICK
                        : HapticFeedbackConstants.CLOCK_TICK;
            case SPLASH_SWASH:
                return HapticFeedbackConstants.GESTURE_END;
            case SPLASH_LOADING_TICK:
                return sdk >= NATIVE_EXTRA_API
                        ? HapticFeedbackConstants.SEGMENT_FREQUENT_TICK
                        : HapticFeedbackConstants.CLOCK_TICK;
            default:
                return -1;
        }
    }

    /**
     * 组合路径之后用于自身没有平台常量的效果的
     * 原生常量，这样即使没有原语的设备也能获得
     * 系统调校的手势/点击效果，而不是原始波形。
     */
    private static int fallbackNativeFeedback(int effect) {
        switch (effect) {
            case NAV_BACK:
                return HapticFeedbackConstants.GESTURE_END;
            case NAV_FORWARD:
                return HapticFeedbackConstants.GESTURE_START;
            case DRAWER_OPEN:
                return HapticFeedbackConstants.GESTURE_START;
            case DRAWER_CLOSE:
                return HapticFeedbackConstants.GESTURE_END;
            case SNAP:
                return HapticFeedbackConstants.CONTEXT_CLICK;
            case REFRESH:
                return HapticFeedbackConstants.CLOCK_TICK;
            case EXIT:
                return HapticFeedbackConstants.GESTURE_END;
            case SPIN:
                return HapticFeedbackConstants.GESTURE_START;
            case TOGGLE_ON:
            case TOGGLE_OFF:
                return HapticFeedbackConstants.VIRTUAL_KEY;
            case DRAG_START:
                return HapticFeedbackConstants.CONTEXT_CLICK;
            case SUCCESS:
                return HapticFeedbackConstants.VIRTUAL_KEY;
            case FAVORITE_ADD:
                return HapticFeedbackConstants.VIRTUAL_KEY;
            case FAVORITE_REMOVE:
                return HapticFeedbackConstants.GESTURE_END;
            case REORDER_TICK:
                return HapticFeedbackConstants.CLOCK_TICK;
            case ERROR:
                return HapticFeedbackConstants.CONTEXT_CLICK;
            case DRAWER_TAP:
            case LOGO_TAP:
            case LOGO_SPIN:
                return Build.VERSION.SDK_INT >= NATIVE_CONFIRM_API
                        ? HapticFeedbackConstants.CONFIRM
                        : HapticFeedbackConstants.CONTEXT_CLICK;
            default:
                return -1;
        }
    }

    /** 当原生/原语路径都不工作时使用的预定义平台效果。 */
    private static int predefinedForEffect(int effect) {
        switch (effect) {
            case TAP:
            case LINK:
            case SELECT:
            case SLIDER_TICK:
            case SWIPE_TICK:
            case SWIPE_ARM:
            case FAVORITE_REMOVE:
            case REORDER_TICK:
            case TOGGLE_ON:
            case TOGGLE_OFF:
            case DRAG_START:
            case SPLASH_DOODLE:
            case SPLASH_INFINITY_CROSS:
            case SPLASH_DOT:
            case SPLASH_LOADING_TICK:
                return PREDEFINED_CLICK;
            case SPLASH_WORD:
                return PREDEFINED_TICK;
            case SUCCESS:
            case FAVORITE_ADD:
            case DRAWER_OPEN:
            case NAV_FORWARD:
            case REFRESH:
            case SPIN:
            case SPLASH_INFINITY_START:
            case SPLASH_SWASH:
                return PREDEFINED_DOUBLE_CLICK;
            case ERROR:
            case EXIT:
            case SNAP:
            case DRAWER_CLOSE:
            case NAV_BACK:
            case DRAWER_TAP:
            case LOGO_TAP:
            case LOGO_SPIN:
                return PREDEFINED_HEAVY_CLICK;
            default:
                return -1;
        }
    }

    static void play(Context context, int effect) {
        play(context, effect, 1f);
    }

    /**
     * 播放语义效果。
     *
     * @param intensity 逐事件的额外缩放，0.25..1.5（例如
     *                  手写圆点比完整字母更轻）；对组合/波形
     *                  路径会与用户的强度设置相乘
     */
    static void play(Context context, int effect, float intensity) {
        if (context == null || spec(effect) == null) {
            return;
        }
        if (Looper.myLooper() != Looper.getMainLooper()) {
            final Context appContext = context.getApplicationContext() != null
                    ? context.getApplicationContext() : context;
            mainHandler.post(new Runnable() {
                @Override
                public void run() {
                    play(appContext, effect, intensity);
                }
            });
            return;
        }
        playOnMain(context, effect, intensity);
    }

    private static void playOnMain(Context context, int effect, float intensity) {
        if (!AppSettings.isHapticsEnabled(context)) {
            return;
        }
        Device device = device(context);
        if (device.vibrator == null || !device.hasVibrator) {
            return;
        }
        float level = clamp(intensity, 0.25f, 1.5f)
                * strengthScale(AppSettings.getHapticsStrength(context));

        // 1) 平台自身的语义触摸触感（OEM 调校的马达效果）。
        int nativeConstant = preferredNativeFeedback(effect);
        if (nativeConstant >= 0 && performNative(nativeConstant)) {
            return;
        }
        // 2) 线性马达组合原语，仅使用本设备支持的
        // 原语，并为每一步替换为受支持的回退原语。
        if (tryComposition(device, effect, level)) {
            return;
        }
        // 3) 对于没有原生常量的效果，系统手势/点击
        // 回退仍能像 OS 一样，而不是原始波形。
        if (nativeConstant < 0) {
            int fallback = fallbackNativeFeedback(effect);
            if (fallback >= 0 && performNative(fallback)) {
                return;
            }
        }
        // 4) 预定义的平台点击/刻度/重击/双击。
        if (tryPredefined(device, effect)) {
            return;
        }
        // 5) 最后手段：振幅可控波形（API 24/25 退回旧的时序模式）。
        try {
            playWaveform(device, effect, level);
        } catch (RuntimeException e) {
            // 触感是尽力而为：一次失败的振动绝不能破坏操作。
        }
    }

    private static boolean performNative(int constant) {
        View anchor = attachedAnchor();
        if (anchor == null) {
            return false;
        }
        try {
            return anchor.performHapticFeedback(constant,
                    HapticFeedbackConstants.FLAG_IGNORE_VIEW_SETTING);
        } catch (RuntimeException e) {
            return false;
        }
    }

    private static boolean tryComposition(Device device, int effect, float level) {
        if (Build.VERSION.SDK_INT < 30) {
            return false;
        }
        if (effect < 0 || effect >= EFFECT_SLOTS || compositionRejected[effect]) {
            return false;
        }
        Step[] steps = spec(effect);
        if (steps == null) {
            return false;
        }
        boolean anySupported = false;
        for (Step step : steps) {
            if (resolvePrimitive(device, step.primitive) != 0) {
                anySupported = true;
                break;
            }
        }
        if (!anySupported) {
            return false;
        }
        try {
            return PrimitivesApi30.play(device, effect, level);
        } catch (RuntimeException e) {
            compositionRejected[effect] = true;
            return false;
        }
    }

    private static int resolvePrimitive(Device device, int primitive) {
        if (!device.primitiveSupportKnown) {
            // API 30 没有支持查询；尝试精确的原语，并让
            // 拒绝只标记该效果。
            return primitive;
        }
        int[] chain = primitive < PRIMITIVE_FALLBACKS.length
                ? PRIMITIVE_FALLBACKS[primitive] : null;
        if (chain == null) {
            return primitive < device.primitiveSupported.length
                    && device.primitiveSupported[primitive] ? primitive : 0;
        }
        for (int candidate : chain) {
            if (candidate < device.primitiveSupported.length
                    && device.primitiveSupported[candidate]) {
                return candidate;
            }
        }
        return 0;
    }

    private static boolean tryPredefined(Device device, int effect) {
        if (Build.VERSION.SDK_INT < 29) {
            return false;
        }
        int id = predefinedForEffect(effect);
        if (id < 0 || id >= PREDEFINED_SLOTS) {
            return false;
        }
        if (device.predefinedSupportKnown && !device.predefinedSupported[id]) {
            return false;
        }
        if (predefinedRejected[id]) {
            return false;
        }
        try {
            return PredefinedApi29.play(device.vibrator, id);
        } catch (RuntimeException e) {
            predefinedRejected[id] = true;
            return false;
        }
    }

    private static float strengthScale(int strength) {
        if (strength == AppSettings.HAPTICS_SOFT) {
            return SOFT_STRENGTH_SCALE;
        }
        if (strength == AppSettings.HAPTICS_STRONG) {
            return STRONG_STRENGTH_SCALE;
        }
        return DEFAULT_STRENGTH_SCALE;
    }

    private static Device device(Context context) {
        Device current = cachedDevice;
        if (current != null) {
            return current;
        }
        synchronized (Haptics.class) {
            current = cachedDevice;
            if (current != null) {
                return current;
            }
            Vibrator vibrator = getVibrator(context);
            boolean hasVibrator = false;
            boolean amplitudeControl = false;
            boolean primitiveSupportKnown = false;
            boolean predefinedSupportKnown = false;
            boolean[] primitiveSupported = new boolean[9];
            boolean[] predefinedSupported = new boolean[PREDEFINED_SLOTS];
            if (vibrator != null) {
                try {
                    hasVibrator = vibrator.hasVibrator();
                } catch (RuntimeException e) {
                    hasVibrator = false;
                }
                if (hasVibrator) {
                    if (Build.VERSION.SDK_INT >= 26) {
                        amplitudeControl = Api26Vibration.hasAmplitudeControl(vibrator);
                    }
                    if (Build.VERSION.SDK_INT >= 31) {
                        boolean[] queried = Api31.primitivesSupported(vibrator);
                        if (queried != null) {
                            primitiveSupportKnown = true;
                            System.arraycopy(queried, 0, primitiveSupported, 0,
                                    Math.min(queried.length, primitiveSupported.length));
                        }
                        int[] effects = Api31.effectsSupported(vibrator, PREDEFINED_IDS);
                        if (effects != null && effects.length == PREDEFINED_IDS.length) {
                            predefinedSupportKnown = true;
                            for (int i = 0; i < PREDEFINED_IDS.length; i++) {
                                predefinedSupported[PREDEFINED_IDS[i]]
                                        = effects[i] == Vibrator.VIBRATION_EFFECT_SUPPORT_YES;
                            }
                        }
                    }
                }
            }
            current = new Device(vibrator, hasVibrator, amplitudeControl,
                    primitiveSupportKnown, primitiveSupported,
                    predefinedSupportKnown, predefinedSupported);
            cachedDevice = current;
            return current;
        }
    }

    private static Vibrator getVibrator(Context context) {
        if (Build.VERSION.SDK_INT >= 31) {
            return Api31.defaultVibrator(context);
        }
        Object service = context.getSystemService(Context.VIBRATOR_SERVICE);
        return service instanceof Vibrator ? (Vibrator) service : null;
    }

    private static void playWaveform(Device device, int effect, float level) {
        Step[] steps = spec(effect);
        if (steps == null) {
            return;
        }
        boolean amplitudeControl = device.amplitudeControl;
        long[] timings = new long[steps.length * 2];
        int[] amplitudes = amplitudeControl ? new int[steps.length * 2] : null;
        for (int i = 0; i < steps.length; i++) {
            Step step = steps[i];
            timings[i * 2] = Math.max(0, step.gapMs);
            timings[i * 2 + 1] = Math.max(1, step.onMs);
            if (amplitudes != null) {
                amplitudes[i * 2] = 0;
                amplitudes[i * 2 + 1] = (int) clamp(
                        Math.round(step.amplitude * level), 1f, 255f);
            }
        }
        if (Build.VERSION.SDK_INT >= 26) {
            Api26Vibration.play(device.vibrator, timings, amplitudes);
        } else {
            // Android 7.0/7.1（API 24/25）没有 VibrationEffect 与振幅控制，
            // 用改动前的时序模式按相同的开关节奏播放。
            device.vibrator.vibrate(timings, -1);
        }
    }

    private static float clamp(float value, float min, float max) {
        return Math.max(min, Math.min(max, value));
    }

    /** API 26+ 振幅控制与 VibrationEffect 波形。 */
    private static final class Api26Vibration {

        private Api26Vibration() {
        }

        static boolean hasAmplitudeControl(Vibrator vibrator) {
            try {
                return vibrator.hasAmplitudeControl();
            } catch (RuntimeException e) {
                return false;
            }
        }

        static void play(Vibrator vibrator, long[] timings, int[] amplitudes) {
            VibrationEffect waveform = amplitudes != null
                    ? VibrationEffect.createWaveform(timings, amplitudes, -1)
                    : VibrationEffect.createWaveform(timings, -1);
            fire(vibrator, waveform);
        }

        static void fire(Vibrator vibrator, VibrationEffect effect) {
            if (Build.VERSION.SDK_INT >= 30) {
                Api30Vibration.fire(vibrator, effect);
            } else {
                vibrator.vibrate(effect);
            }
        }
    }

    /** API 30 组合路径：仅在平台支持时加载。 */
    private static final class PrimitivesApi30 {

        private PrimitivesApi30() {
        }

        static boolean play(Device device, int effect, float level) {
            VibrationEffect composed = build(effect, level, device);
            if (composed == null) {
                return false;
            }
            Api30Vibration.fire(device.vibrator, composed);
            return true;
        }

        static VibrationEffect build(int effect, float level, Device device) {
            Step[] steps = spec(effect);
            if (steps == null) {
                return null;
            }
            VibrationEffect.Composition composition = VibrationEffect.startComposition();
            boolean added = false;
            for (Step step : steps) {
                int primitive = resolvePrimitive(device, step.primitive);
                if (primitive == 0) {
                    continue;
                }
                composition.addPrimitive(primitive,
                        clamp(step.scale * level, 0.02f, 1f));
                added = true;
            }
            return added ? composition.compose() : null;
        }
    }

    /** API 29+ 预定义效果创建。 */
    private static final class PredefinedApi29 {

        private PredefinedApi29() {
        }

        static boolean play(Vibrator vibrator, int id) {
            VibrationEffect predefined = create(id);
            if (predefined == null) {
                return false;
            }
            Api26Vibration.fire(vibrator, predefined);
            return true;
        }

        static VibrationEffect create(int id) {
            return VibrationEffect.createPredefined(id);
        }
    }

    /** API 30+ 带触摸用途属性的直接振动器播放。 */
    private static final class Api30Vibration {

        private Api30Vibration() {
        }

        static void fire(Vibrator vibrator, VibrationEffect effect) {
            try {
                vibrator.vibrate(effect,
                        VibrationAttributes.createForUsage(
                                VibrationAttributes.USAGE_TOUCH));
            } catch (RuntimeException e) {
                vibrator.vibrate(effect);
            }
        }
    }

    /** API 31+ VibratorManager 及能力查询。 */
    private static final class Api31 {

        private Api31() {
        }

        static Vibrator defaultVibrator(Context context) {
            Object service = context.getSystemService(Context.VIBRATOR_MANAGER_SERVICE);
            if (!(service instanceof VibratorManager)) {
                return null;
            }
            try {
                return ((VibratorManager) service).getDefaultVibrator();
            } catch (RuntimeException e) {
                return null;
            }
        }

        static boolean[] primitivesSupported(Vibrator vibrator) {
            try {
                boolean[] queried = vibrator.arePrimitivesSupported(PRIMITIVE_ORDER);
                if (queried == null || queried.length != PRIMITIVE_ORDER.length) {
                    return null;
                }
                boolean[] result = new boolean[9];
                for (int i = 0; i < PRIMITIVE_ORDER.length; i++) {
                    result[PRIMITIVE_ORDER[i]] = queried[i];
                }
                return result;
            } catch (RuntimeException e) {
                return null;
            }
        }

        static int[] effectsSupported(Vibrator vibrator, int[] ids) {
            try {
                return vibrator.areEffectsSupported(ids);
            } catch (RuntimeException e) {
                return null;
            }
        }
    }
}
