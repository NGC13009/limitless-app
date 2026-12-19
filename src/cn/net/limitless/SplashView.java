package cn.net.limitless;

import android.animation.Animator;
import android.animation.AnimatorListenerAdapter;
import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.ColorMatrix;
import android.graphics.ColorMatrixColorFilter;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.PorterDuff;
import android.graphics.PorterDuffXfermode;
import android.graphics.Rect;
import android.graphics.Shader;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.util.AttributeSet;
import android.view.View;
import android.view.animation.DecelerateInterpolator;

import java.util.ArrayList;
import java.util.List;

/**
 * 冷启动开屏。毛笔痕迹、手写单词和下划线均取自
 * limitless.net.cn 所使用的原始美术资源。
 *
 * 无穷符号以一笔连续笔画显现。一条实测中心线从 NE 臂
 * 距交叉点 28 px 处起笔，绕过完整的右环，穿过交叉点，
 * 绕过完整的左环，在 SW 臂再次穿过交叉点，然后沿
 * 起笔所在的 NE 臂合拢收回。一张逐像素顺序图记录沿该线运动的
 * 圆头画笔何时首次到达每个墨迹像素；
 * 通过该图绘制原位图，符号就会沿着
 * 8 字形流动显现，而不是像两个独立的瓣一样淡入。每一帧
 * 仍然只包含最终美术资源中的像素。
 *
 * 从 NE 臂起笔至关重要。如果从交叉点起笔，起笔圆点会在
 * 画笔绕右环回来之前就画出整个交叉 X；
 * 当回程经过那个预先画好的 X 时，约 34 px 的弧长
 * 已经没有墨迹可供显现。在按面积排名的顺序图下，
 * 穿越交叉点于是取得零进度，可见前沿在一帧内
 * 从 SE 臂瞬移到 NW 臂（60 fps：800 ms 时出现两块不相连的新墨迹，
 * 前沿推进出现 2.4 倍跳变）——这就是机主在右环右下角
 * 看到的“卡顿”。在 NE 臂向上 28 px 起笔，让交叉点保持空白直到回程，
 * 回程时画笔扫过它并逐步画出 X：60 fps 下 X 在连续三个帧内显现，
 * 前沿从不跳过，并且从交叉点回到起点的闭合段跑过已显现的墨迹
 * （其淡出止于 SW 臂）。接缝隐藏在 NE 臂起笔圆点内部。
 *
 * 顺序图按墨迹面积（INK AREA）参数化，而不是按路径长度：每个墨迹
 * 像素按画笔首次到达该像素时已触及的墨迹累计
 * alpha 加权面积排名（见 tools/make_infinity_order.py）。第一笔圆点
 * 从其中心绽放，而不是整个起笔圆帽瞬间出现。
 * 按路径长度排序会在起笔处留下爆发、在交叉点处停顿，
 * 并在闭合段留下死尾，而且其逐帧跳跃肉眼可见地不均匀。
 *
 * 顺序图在红色通道（0..255）中存储显现顺序，
 * 另可在绿色通道存储可选低字节以实现平滑前沿。
 * 原墨迹绘制到一个图层，顺序图以 DST_IN 叠画其上；
 * 每帧的 ColorMatrix 将存储的顺序转换为 alpha：
 *
 *     alpha = clamp((revealProgress - (1 - feather) * order) / feather)
 *
 * 其中 order 和 feather 都是符号墨迹面积的分数。
 * (1 - feather) 因子为最后一条柔边带保留其自身的淡出，因此
 * 最后一点墨迹恰好在 revealProgress 到达 1 时达到完全不透明；
 * 没有它，遮罩在 progress 为 1 时仍在淡出，而 progress >= 1
 * 分支（绘制完整位图）会在一帧内弹出剩余 feather/2 的墨迹。
 * 前沿中心位于墨迹分数 revealProgress 处，
 * 单个像素的淡入持续时间为窗口的 feather 除以局部缓动速度。
 * 当前在相同 0.050 柔边下将无穷窗口设为 600 ms，因此
 * 最快点用 25 ms 淡入（60 fps 下 1.5 帧，120 fps 下 3.0 帧），
 * 慢速端点则为 50 ms。
 *
 * Android ColorMatrix 的分量采用 0..255 通道单位：R/G 为
 * 0..255 的像素字节，系数归一化（0..1），偏置
 * 列为 0..255（在到达 Skia 前会除以 255）。
 * 因此 alpha 行在 0..255 单位下必须为
 *
 *     A = clamp( (-R - G/256) / feather + 255 * progress / feather )
 *
 * 其中 order = (R + G/256) / 255。把偏置上的 255 因子弄错
 * 会让整个符号在 progress 到达 1 之前都不可见（预览使用
 * 归一化数值，因此不会暴露该错误）。
 *
 * 动画时钟锚定到实际绘制到屏幕上的第一帧，
 * 而不是 onCreate：Activity 启动（WebView 初始化 / loadUrl）可能
 * 延迟第一帧，而且 activity 可能被暂停和恢复。
 * 播放头仅在窗口可见且宿主 activity 处于 resumed 时前进，
 * 开屏淡出、隐私提示以及 getRemainingIntroMs()
 * 都跟随播放头。
 *
 * 播放头有逐帧步长上限。如果按墙钟时间推进 intro，
 * 当手机在开屏期间掉帧时——WebView 在
 * 并行加载页面、GC 暂停、刷新率切换
 * 或调度抖动——下一绘制帧会让笔画向前跳过 2-3 帧。
 * 这是“卡顿”可能出现在 logo 恰好位于屏幕上的任何部位的
 * 方式之一；这也是为什么动画时间轴变化时
 * 报告的位置会移动。现在播放头按 min(墙钟 dt,
 * 近期帧间隔中位数的 1.25 倍，夹取到 8..50 ms) 前进：掉帧
 * 会让笔画短暂放慢而不是跳过，intro
 * 只是因被吞掉的毫秒数而稍微变长（淡出、
 * 隐私提示、dismiss 和回调都跟随播放头）。在稳定的 60 或
 * 120 Hz 帧上上限从不生效，因此播放头与墙钟
 * 完全一致，已验证的帧网格帧保持不变。暂停、隐藏
 * 窗口和分离会重置帧计时器，因此暂停时间永远不会被计入。
 *
 * 串行页面加载 + 加载态。如果在 start()
 * 之后立刻启动 MainActivity.loadInitialPage()，WebView 的
 * 网络、HTML/JS 解析、渲染器启动和首次绘制会与
 * intro 争夺 CPU、GPU、UI 线程和射频。飞行模式测试（没有
 * 真实页面要加载）让 intro 完全顺滑，这证明
 * 剩余卡顿来自那种争抢，而不是动画本身。现在让
 * intro 先结束，然后才启动首次页面加载；同时
 * 开屏切换到轻量加载态：单词、下划线和涂鸦
 * 溶解，原始无穷符号滑到屏幕中心
 * 并旋转，直到页面就绪（或失败，或 12 s 兜底触发）。
 * 加载态每帧只绘制一张位图——没有显现图层，没有颜色
 * 矩阵——因此当 WebView 执行最重的工作时它仍保持顺滑。它的
 * 时钟是同一个带掉帧上限的播放头（继续越过 INTRO_MS），所以
 * 掉帧会放慢旋转而不是跳过。MainActivity 负责
 * 串行交接（onCreate -> whenIntroComplete -> loadInitialPage）。
 *
 * 涂鸦、单词和划线在其窗口内线性（LINEARLY）推进；
 * 无穷笔画以 p(t) = 0.6t + 0.4*smoothstep(t) 缓入缓出：
 * 两端为平均速度的 0.6 倍，中段为 1.2 倍，即
 * 机主所要求的“两端慢、中间快”运动。若使用
 * smoothstep（两端 0，中段 1.5 倍），最快、最粗的
 * 帧会落在右下 / SE 臂（60 fps：每帧 582-598 墨迹，1.73
 * 帧淡入）；当前曲线将峰值降至 1.2 倍，同时保持两端缓慢
 * （0.6 倍）。配合按面积排名的顺序图，缓动加载是一条平滑的
 * 单峰曲线——没有局部突起，没有凹陷。四个窗口略微重叠
 * （涂鸦/无穷、无穷/单词、单词/划线），使一次交接流入
 * 下一次，并且 intro 在下划线之后不久结束，
 * 而不是保留一段死尾。无穷笔画当前在 600 ms 内完成（速度为
 * 旧窗口 1200 ms 的两倍），同时保持相同的 0.050 柔边和温和缓动，因此整段
 * 绘制提前 600 ms：单词 700、划线 1430、intro 1750。
 * 其他图层保持各自的线性速度、时长和重叠长度。
 * 下面的常量必须与 tools/render_preview.py 一致。
 *
 * 手写字母逐个部件书写，随后是
 * 下划线花饰。没有蓝色点缀，没有中文标语——只有
 * 纸色 #EFEFEF 和墨色 #1E1E1E。
 */
public class SplashView extends View {

    private static final long INTRO_MS = 1750L;

    private static final long FADE_MS = 420L;

    // 加载态：在 intro 之后显示，此时首次页面加载
    // 串行运行。单词/下划线/涂鸦溶解，无穷符号
    // 滑到视图中心并以恒定速率旋转；每帧只绘制一张
    // 位图，使该状态在 WebView 加载时保持轻量。
    // 同一个播放头继续越过 INTRO_MS 前进（仍有步长上限），所以
    // 掉帧会放慢旋转而不是跳过。必须与
    // tools/render_preview.py 一致。
    private static final long LOADING_DISSOLVE_MS = 300L;
    private static final long LOADING_MOVE_MS = 480L;
    private static final long LOADING_SPIN_PERIOD_MS = 1500L;
    private static final float LOADING_INFINITY_SCALE = 0.92f;
    // 加载期间播放头可以越过 intro 继续前进。MainActivity 中的 12 s 加载
    // 兜底会在此上限之前很久就结束加载态；
    // 夹取仅用于在始终没有任何 dismiss 时保持角度运算有界。
    private static final long LOADING_MAX_MS = 60000L;
    private static final long PLAYHEAD_MAX_MS = INTRO_MS + LOADING_MAX_MS;

    // 显现窗口（ms）。相邻图层重叠 90-120 ms，让笔
    // 看起来持续运动；intro 在下划线之后 10 ms 结束。无穷笔画
    // 当前使用 600 ms 窗口（速度为 1200 ms 时的两倍），并随之
    // 把 word/swash/INTRO 提前 600 ms；
    // 涂鸦以及单词/划线的时长和所有重叠保持不变。
    // 必须与 render_preview.py 一致。
    private static final long DOODLE_START = 30L;
    private static final long DOODLE_DURATION = 280L;
    private static final long INFINITY_START = 190L;
    private static final long INFINITY_DURATION = 600L;
    private static final long WORD_START = 700L;
    private static final long WORD_DURATION = 850L;
    private static final long SWASH_START = 1430L;
    private static final long SWASH_DURATION = 310L;

    private static final float ARTBOARD = 512f;
    private static final int ARTBOARD_PX = 512;

    // 网站美术资源中两处划线的源空间边界框。
    private static final float[] DOODLE_BOX = {73f, 33f, 313f, 79f};
    private static final float[] SWASH_BOX = {136f, 428f, 471f, 490f};

    // 无穷笔画柔和前沿的宽度，表示为
    // 符号墨迹面积的比例（顺序图的单位；不是路径长度）。
    // 0.050 的墨迹约为 43 px 的前沿。在温和的 0.6/1.2
    // 缓动下，最快点以 1.2 倍移动，因此该处淡入跨度为 0.050*600/
    // 1.2 = 25 ms，即 60 fps 下 1.5 帧（120 fps 下 3.0 帧）；在 0.6 倍
    // 两端为 50 ms。每一帧都在渐变内部推进。柔边和缓动保持不变，
    // 只改变时长；必须与 tools/render_preview.py（INFINITY_FEATHER）及校验器一致。
    private static final float INFINITY_REVEAL_FEATHER = 0.050f;

    // 手写单词部件：x0, y0, x1, y1, 显现方向
    // （0 = 从上到下，1 = 从左到右），相对书写时长。
    private static final float[][] WORD_PARTS = {
            {53f, 310f, 72f, 431f, 0f, 1.15f},   // 字母 l
            {100f, 375f, 110f, 423f, 0f, 0.80f},  // 字母 i
            {106f, 349f, 115f, 361f, 1f, 0.25f},  // i 的点
            {139f, 375f, 184f, 421f, 1f, 1.40f},  // 字母 m
            {207f, 378f, 223f, 433f, 0f, 0.80f},  // 字母 i
            {219f, 356f, 225f, 363f, 1f, 0.25f},  // i 的点
            {241f, 357f, 276f, 427f, 0f, 1.00f},  // 字母 t
            {289f, 321f, 305f, 424f, 0f, 1.00f},  // 字母 l
            {318f, 372f, 354f, 421f, 1f, 1.10f},  // 字母 e
            {374f, 372f, 411f, 419f, 1f, 0.90f},  // 字母 s
            {408f, 375f, 452f, 427f, 1f, 0.90f},  // 字母 s
    };

    private static final float TOTAL_WORD_WEIGHT;

    static {
        float sum = 0f;
        for (float[] part : WORD_PARTS) {
            sum += part[5];
        }
        TOTAL_WORD_WEIGHT = sum;
    }

    // 触感编排。节拍跟随与绘制相同的播放头，
    // 因此暂停开屏也会暂停其反馈。intro 以
    // 涂鸦（30 ms）开始，接着是无穷笔画（190 ms），
    // 当回程到达交叉 X 时一个清脆节拍（约 510 ms；当前 60 fps 下
    // 约 500-533 ms 画出它），每个手写字母开始书写时一个轻
    // 刻度，以及下划线嗖声（1430 ms）。加载态
    // 以起始脉冲回应旋转，并每半圈一个轻柔刻度
    // （750 ms，有上限，避免慢网络无限震动）。
    private static final long INFINITY_CROSS_HAPTIC_OFFSET_MS = 320L;
    private static final long LOADING_HAPTIC_INTERVAL_MS = 750L;
    private static final int LOADING_HAPTIC_MAX_TICKS = 8;
    private static final HapticBeat[] INTRO_HAPTIC_BEATS = buildIntroHapticBeats();

    private static final class HapticBeat {
        final long atMs;
        final int effect;
        final float scale;

        HapticBeat(long atMs, int effect, float scale) {
            this.atMs = atMs;
            this.effect = effect;
            this.scale = scale;
        }
    }

    private static HapticBeat[] buildIntroHapticBeats() {
        List<HapticBeat> beats = new ArrayList<>();
        beats.add(new HapticBeat(DOODLE_START, Haptics.SPLASH_DOODLE, 1f));
        beats.add(new HapticBeat(INFINITY_START, Haptics.SPLASH_INFINITY_START, 1f));
        beats.add(new HapticBeat(INFINITY_START + INFINITY_CROSS_HAPTIC_OFFSET_MS,
                Haptics.SPLASH_INFINITY_CROSS, 1f));
        float consumed = 0f;
        for (float[] part : WORD_PARTS) {
            long at = WORD_START
                    + Math.round(WORD_DURATION * (consumed / TOTAL_WORD_WEIGHT));
            float weight = part[5];
            float intensity = 0.55f + 0.45f * Math.min(1f, weight / 1.4f);
            int effect = weight < 0.4f ? Haptics.SPLASH_DOT : Haptics.SPLASH_WORD;
            beats.add(new HapticBeat(at, effect, intensity));
            consumed += weight;
        }
        beats.add(new HapticBeat(SWASH_START, Haptics.SPLASH_SWASH, 1f));
        // 保持节拍按时间顺序排列（下划线在最后两个
        // 字母之间开始）；相同时刻保留插入顺序。
        for (int i = 1; i < beats.size(); i++) {
            HapticBeat value = beats.get(i);
            int j = i - 1;
            while (j >= 0 && beats.get(j).atMs > value.atMs) {
                beats.set(j + 1, beats.get(j));
                j--;
            }
            beats.set(j + 1, value);
        }
        return beats.toArray(new HapticBeat[0]);
    }

    private final float density;
    private final int bgColor;

    private final Paint bitmapPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final Paint sourceInPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final Paint maskFillPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint maskGradientPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint orderMaskPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final ColorMatrix orderMatrix = new ColorMatrix();
    // 复用，避免 drawInfinity 每帧分配一个 float[20]。
    private final float[] orderMatrixValues = new float[20];

    private final Bitmap doodleBitmap;
    private final Bitmap infinityBitmap;
    private final Bitmap wordBitmap;
    private final Bitmap swashBitmap;

    // 顺序图，加载后始终为 512x512 ARGB_8888：R 保存显现顺序的
    // 高字节，G 为可选低字节，B 未使用。仅当
    // 资源无法解码时为 null（此时 drawInfinity 显示完整符号）。
    private Bitmap infinityOrderBitmap;
    private boolean orderHighPrecision;

    private float width;
    private float height;
    private float artSize;
    private float scale;
    private float originX;
    private float originY;

    // 动画播放头。它在 onDraw 中锚定，即实际出现在屏幕上的
    // 第一帧，并且仅在开屏可见时前进。
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final List<Runnable> introCallbacks = new ArrayList<>();
    private boolean startRequested;
    private boolean clockStarted;
    private boolean hostPaused;
    private boolean introDone;
    private boolean dismissing;
    private boolean pendingDismiss;
    private boolean gone;
    private boolean released;
    private boolean loading;
    private long loadingStartPlayheadMs;
    private Runnable dismissDone;
    private ValueAnimator fadeAnimator;
    private int nextIntroHaptic;
    private boolean loadingHapticStarted;
    private int loadingHapticTicks;

    // 平滑播放头。intro 跟随墙钟，但一个
    // 绘制帧最多可将其推进近期帧间隔中位数的 125%
    // （8..50 ms；在收齐五个间隔前按名义 16 ms）。
    // 在此之前，掉帧会让下一帧一次跳过 2-3 帧的墨迹；
    // 现在笔画会短暂放慢，intro 因被吞掉的毫秒数而
    // 稍微变长。在稳定的 60/120 Hz 帧上上限从不生效（dt <= cap），
    // 因此 playheadMs == 墙钟时间，已验证的帧网格保持不变。
    // 见类注释。
    private static final int FRAME_INTERVAL_RING = 9;
    private static final int FRAME_INTERVAL_WARMUP = 5;
    private static final long FRAME_INTERVAL_FALLBACK_MS = 16L;
    private static final long FRAME_INTERVAL_IGNORE_MS = 80L;
    private static final int FRAME_STEP_CAP_PERCENT = 125;
    private static final long FRAME_STEP_CAP_MIN_MS = 8L;
    private static final long FRAME_STEP_CAP_MAX_MS = 50L;
    private final long[] frameIntervals = new long[FRAME_INTERVAL_RING];
    private final long[] frameIntervalSort = new long[FRAME_INTERVAL_RING];
    private int frameIntervalCount;
    private int frameIntervalNext;
    private long playheadMs;
    private long lastFrameUptime;

    // 无穷位图在画板像素中的 alpha 加权中心；加载态
    // 围绕该轴心旋转并居中符号。
    private float infinityPivotX;
    private float infinityPivotY;

    public SplashView(Context context) {
        this(context, null);
    }

    public SplashView(Context context, AttributeSet attrs) {
        this(context, attrs, 0);
    }

    public SplashView(Context context, AttributeSet attrs, int defStyleAttr) {
        super(context, attrs, defStyleAttr);
        density = context.getResources().getDisplayMetrics().density;
        bgColor = context.getColor(R.color.splash_bg);

        BitmapFactory.Options opts = new BitmapFactory.Options();
        opts.inScaled = false;
        doodleBitmap = BitmapFactory.decodeResource(context.getResources(),
                R.drawable.splash_doodle, opts);
        infinityBitmap = BitmapFactory.decodeResource(context.getResources(),
                R.drawable.splash_infinity, opts);
        wordBitmap = BitmapFactory.decodeResource(context.getResources(),
                R.drawable.splash_word, opts);
        swashBitmap = BitmapFactory.decodeResource(context.getResources(),
                R.drawable.splash_swash, opts);
        computeInfinityPivot();

        loadOrderMap(context);
        initPaints();
    }

    /**
     * 以位图像素为单位求无穷符号的 alpha 加权中心。
     * 加载态围绕该轴心旋转符号并将其滑到
     * 视图中心；从美术资源推导可使轴心与
     * 资源保持同步（当前在 512 画板上约为 (265.5, 189.1)）。
     */
    private void computeInfinityPivot() {
        int w = infinityBitmap.getWidth();
        int h = infinityBitmap.getHeight();
        int[] pixels = new int[w * h];
        infinityBitmap.getPixels(pixels, 0, w, 0, 0, w, h);
        double sum = 0.0;
        double sx = 0.0;
        double sy = 0.0;
        for (int y = 0; y < h; y++) {
            int row = y * w;
            for (int x = 0; x < w; x++) {
                int alpha = (pixels[row + x] >>> 24) & 0xFF;
                if (alpha == 0) {
                    continue;
                }
                sum += alpha;
                sx += (double) alpha * (x + 0.5);
                sy += (double) alpha * (y + 0.5);
            }
        }
        if (sum > 0.0) {
            infinityPivotX = (float) (sx / sum);
            infinityPivotY = (float) (sy / sum);
        } else {
            infinityPivotX = w / 2f;
            infinityPivotY = h / 2f;
        }
    }

    /**
     * 将显现顺序图加载为 512x512 ARGB_8888 位图，其红色
     * 通道为顺序高字节，绿色通道为可选的
     * 低字节。约定（由 tools/make_infinity_order.py 负责）：画板 512 上
     * 的 512x512 不透明 PNG；R = floor(order*255)；对于
     * 高精度变体 G = 顺序的低字节（因此 R != G），B 未使用；
     * 仅 R 的图满足 R = G = B。
     *
     * aapt2 会把 R=G=B 的不透明 PNG 压成 8 位灰度；BitmapFactory
     * 以默认 inPreferredConfig 将灰度 PNG 解码为 ARGB_8888（R=G=B）。
     * 作为防御措施，这里会将解码出的 ALPHA_8 位图（旧版/厂商灰度路径）
     * 扩展为把灰度移入 R，并缩放非 512 的图，
     * 从而确保颜色矩阵始终在画板坐标的红色通道中
     * 看到顺序。
     */
    private void loadOrderMap(Context context) {
        BitmapFactory.Options opts = new BitmapFactory.Options();
        opts.inScaled = false;
        opts.inPreferredConfig = Bitmap.Config.ARGB_8888;
        Bitmap source = BitmapFactory.decodeResource(context.getResources(),
                R.drawable.splash_infinity_order, opts);
        if (source == null) {
            infinityOrderBitmap = null;
            return;
        }
        Bitmap working = source;
        if (source.getConfig() == Bitmap.Config.ALPHA_8) {
            int w = source.getWidth();
            int h = source.getHeight();
            Bitmap expanded = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
            int[] pixels = new int[w * h];
            source.getPixels(pixels, 0, w, 0, 0, w, h);
            for (int i = 0; i < pixels.length; i++) {
                int gray = (pixels[i] >>> 24) & 0xFF;
                pixels[i] = 0xFF000000 | (gray << 16) | (gray << 8) | gray;
            }
            expanded.setPixels(pixels, 0, w, 0, 0, w, h);
            working = expanded;
            source.recycle();
        }
        if (working.getWidth() != ARTBOARD_PX || working.getHeight() != ARTBOARD_PX) {
            Bitmap scaled = Bitmap.createBitmap(ARTBOARD_PX, ARTBOARD_PX,
                    Bitmap.Config.ARGB_8888);
            Canvas canvas = new Canvas(scaled);
            canvas.drawBitmap(working, null, new Rect(0, 0, ARTBOARD_PX, ARTBOARD_PX),
                    bitmapPaint);
            if (working != source) {
                working.recycle();
            } else {
                source.recycle();
            }
            working = scaled;
        }

        boolean highPrecision = false;
        int[] row = new int[ARTBOARD_PX];
        for (int y = 0; y < ARTBOARD_PX && !highPrecision; y++) {
            working.getPixels(row, 0, ARTBOARD_PX, 0, y, ARTBOARD_PX, 1);
            for (int x = 0; x < ARTBOARD_PX; x++) {
                int pixel = row[x];
                int r = (pixel >> 16) & 0xFF;
                int g = (pixel >> 8) & 0xFF;
                if (g != r) {
                    highPrecision = true;
                    break;
                }
            }
        }
        infinityOrderBitmap = working;
        orderHighPrecision = highPrecision;
    }

    private void initPaints() {
        setClickable(true);
        sourceInPaint.setXfermode(new PorterDuffXfermode(PorterDuff.Mode.SRC_IN));
        orderMaskPaint.setXfermode(new PorterDuffXfermode(PorterDuff.Mode.DST_IN));
        maskFillPaint.setStyle(Paint.Style.FILL);
        maskFillPaint.setColor(0xFFFFFFFF);
    }

    /**
     * 请求播放 intro。时钟本身从实际绘制到屏幕上的第一帧开始
     * （见 onDraw），绝不在 onCreate 中启动。
     */
    public void start() {
        if (released) {
            return;
        }
        startRequested = true;
        if (!introDone) {
            invalidate();
        }
    }

    /**
     * 切换到加载态。MainActivity 在首次页面加载开始前、
     * intro 结束之后立即调用此方法：
     * logo 溶解为无穷符号，后者滑到视图中心
     * 并旋转直到页面就绪。加载时钟是同一个
     * 带掉帧上限的播放头，因此掉帧会放慢旋转而不是
     * 跳过；暂停/隐藏仍会冻结它。可安全调用一次；开屏
     * 已消失时忽略。
     */
    public void startLoading() {
        if (released || gone || loading || !startRequested) {
            return;
        }
        loading = true;
        loadingStartPlayheadMs = Math.max(playheadMs, INTRO_MS);
        loadingHapticStarted = false;
        loadingHapticTicks = 0;
        lastFrameUptime = 0L;
        resetFrameIntervals();
        invalidate();
    }

    /**
     * 剩余播放头时间。在第一帧可见之前为整个 intro；
     * 暂停期间不会减少；结束后为 0。
     */
    public long getRemainingIntroMs() {
        if (released || !startRequested) {
            return INTRO_MS;
        }
        return Math.max(0L, INTRO_MS - Math.min(INTRO_MS, playheadMs));
    }

    /**
     * 在 intro 真正播放结束后，在主线程运行回调。
     * 如果动画被禁用或已经结束，回调立即运行。用于安排隐私提示的时机，
     * 它必须跟随真实播放头，而不是从 onCreate 起的墙钟延迟。
     */
    public void whenIntroComplete(Runnable callback) {
        if (callback == null || released) {
            return;
        }
        if (!startRequested || introDone) {
            mainHandler.post(callback);
            return;
        }
        introCallbacks.add(callback);
    }

    /**
     * 淡出开屏并隐藏。如果 intro 仍在播放（或
     * 尚未开始，因为第一帧被延迟），淡出会等待
     * 真实播放头结束，因此动画绝不会被截断。
     */
    public void dismiss(final Runnable onDone) {
        if (released || dismissing) {
            return;
        }
        dismissing = true;
        dismissDone = onDone;
        if (gone) {
            dismissDone = null;
            if (onDone != null) {
                onDone.run();
            }
            return;
        }
        if (!startRequested || introDone) {
            startFadeOut();
        } else {
            // 等待真实播放头；finishIntro() 在动画
            // 确实播放完成时启动淡出。
            pendingDismiss = true;
        }
    }

    /** 宿主 activity 暂停时暂停播放头。 */
    public void onHostPause() {
        hostPaused = true;
        pausePlayhead();
    }

    /** 宿主 activity 回到前台时恢复播放头。 */
    public void onHostResume() {
        hostPaused = false;
        if (needsClock()) {
            invalidate();
        }
    }

    /** 由 MainActivity.onDestroy 调用，干净地丢弃待处理工作。 */
    public void release() {
        released = true;
        introCallbacks.clear();
        pendingDismiss = false;
        dismissDone = null;
        if (fadeAnimator != null) {
            fadeAnimator.removeAllListeners();
            fadeAnimator.removeAllUpdateListeners();
            fadeAnimator.cancel();
            fadeAnimator = null;
        }
        mainHandler.removeCallbacksAndMessages(null);
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        // 不要在此启动时钟：附加发生在第一帧
        // 显示到屏幕之前。onDraw 负责锚定；这里只恢复
        // 先前分离 / 暂停所暂停的时钟。（重新）附加后的
        // 第一帧只记录时间戳——见 advancePlayhead。
        lastFrameUptime = 0L;
        if (needsClock()) {
            invalidate();
        }
    }

    @Override
    protected void onDetachedFromWindow() {
        pausePlayhead();
        super.onDetachedFromWindow();
    }

    @Override
    protected void onWindowVisibilityChanged(int visibility) {
        super.onWindowVisibilityChanged(visibility);
        if (visibility == View.VISIBLE) {
            if (needsClock()) {
                invalidate();
            }
        } else {
            pausePlayhead();
        }
    }

    @Override
    protected void onVisibilityChanged(View changedView, int visibility) {
        super.onVisibilityChanged(changedView, visibility);
        if (visibility == View.VISIBLE) {
            if (needsClock()) {
                invalidate();
            }
        } else {
            pausePlayhead();
        }
    }

    @Override
    protected void onSizeChanged(int w, int h, int oldw, int oldh) {
        super.onSizeChanged(w, h, oldw, oldh);
        if (w <= 0 || h <= 0) {
            return;
        }
        width = w;
        height = h;
        artSize = Math.min(Math.min(w * 0.82f, h * 0.72f), dp(360f));
        if (artSize < 1f) {
            artSize = 1f;
        }
        scale = artSize / ARTBOARD;
        originX = (w - artSize) / 2f;
        originY = (h - artSize) / 2f;
    }

    /** 仅当开屏已附加、已显示且位于可见窗口时为 true。 */
    private boolean canAnimate() {
        return startRequested && !hostPaused && isAttachedToWindow() && isShown()
                && getWindowVisibility() == View.VISIBLE;
    }

    /** 播放头仍有内容可驱动（intro 或加载态）时为 true。 */
    private boolean needsClock() {
        return startRequested && (!introDone || loading);
    }

    /**
     * 按距上一绘制帧的时间推进平滑播放头，
     * 上限为近期帧间隔中位数的 1.25 倍，使掉帧
     * 不会让显现跳变。启动 / 恢复后的第一帧只
     * 记录时间戳：暂停时间绝不计入动画时间。
     */
    private void advancePlayhead(long now) {
        if (lastFrameUptime == 0L) {
            lastFrameUptime = now;
            return;
        }
        long dt = now - lastFrameUptime;
        lastFrameUptime = now;
        if (dt <= 0L) {
            return;
        }
        long nominal = nominalFrameIntervalMs();
        long cap = Math.min(FRAME_STEP_CAP_MAX_MS,
                Math.max(FRAME_STEP_CAP_MIN_MS,
                        nominal * FRAME_STEP_CAP_PERCENT / 100L));
        long step = Math.min(dt, cap);
        // intro 将播放头消耗到 INTRO_MS；加载态
        // 让同一时钟继续越过它前进（见 startLoading）。
        playheadMs = Math.min(PLAYHEAD_MAX_MS, playheadMs + step);
        if (dt <= FRAME_INTERVAL_IGNORE_MS) {
            rememberFrameInterval(dt);
        }
    }

    /** 近期帧间隔的中位数（ms）；预热完成前为 16 ms。 */
    private long nominalFrameIntervalMs() {
        if (frameIntervalCount < FRAME_INTERVAL_WARMUP) {
            return FRAME_INTERVAL_FALLBACK_MS;
        }
        System.arraycopy(frameIntervals, 0, frameIntervalSort, 0, frameIntervalCount);
        for (int i = 1; i < frameIntervalCount; i++) {
            long value = frameIntervalSort[i];
            int j = i - 1;
            while (j >= 0 && frameIntervalSort[j] > value) {
                frameIntervalSort[j + 1] = frameIntervalSort[j];
                j--;
            }
            frameIntervalSort[j + 1] = value;
        }
        return frameIntervalSort[frameIntervalCount / 2];
    }

    private void rememberFrameInterval(long dt) {
        frameIntervals[frameIntervalNext] = dt;
        frameIntervalNext = (frameIntervalNext + 1) % FRAME_INTERVAL_RING;
        if (frameIntervalCount < FRAME_INTERVAL_RING) {
            frameIntervalCount++;
        }
    }

    private void resetFrameIntervals() {
        frameIntervalCount = 0;
        frameIntervalNext = 0;
    }

    /** 停止计入墙钟时间，直到下一个可见帧（暂停 / 隐藏）。 */
    private void pausePlayhead() {
        lastFrameUptime = 0L;
        resetFrameIntervals();
    }

    @Override
    protected void onDraw(Canvas canvas) {
        if (gone || released || width <= 0f || height <= 0f) {
            return;
        }
        long now = SystemClock.uptimeMillis();
        if (!startRequested) {
            // 从未有人请求 intro，但视图正在被绘制，
            // 所以它已显示在屏幕上：播放它。（当开屏动画关闭时 MainActivity
            // 会隐藏该视图，因此它永远不会被绘制。）
            startRequested = true;
        }
        boolean animating = canAnimate();
        if (!clockStarted) {
            // 将时钟锚定到实际绘制到屏幕上的第一帧。
            if (animating) {
                clockStarted = true;
                playheadMs = 0L;
                lastFrameUptime = now;
                resetFrameIntervals();
            }
        } else if (!introDone || loading) {
            if (animating) {
                advancePlayhead(now);
            } else {
                pausePlayhead();
            }
        }

        long elapsed = clockStarted ? Math.min(INTRO_MS, playheadMs) : 0L;

        canvas.drawColor(bgColor);

        if (introDone && loading) {
            drawLoading(canvas, playheadMs - loadingStartPlayheadMs);
            if (animating && !dismissing) {
                dispatchLoadingHaptics(playheadMs - loadingStartPlayheadMs);
            }
        } else {
            canvas.save();
            canvas.translate(originX, originY);
            canvas.scale(scale, scale);

            drawDoodle(canvas, elapsed);
            drawInfinity(canvas, elapsed);
            drawWord(canvas, elapsed);
            drawSwash(canvas, elapsed);

            canvas.restore();
        }

        if (!introDone && clockStarted && animating) {
            dispatchIntroHaptics(elapsed);
        }
        if (elapsed >= INTRO_MS) {
            finishIntro();
        }
        if (loading && introDone) {
            // 页面加载、淡出和滑动期间保持加载旋转持续运行；
            // 只有暂停/隐藏的宿主才会停止它。
            if (animating) {
                postInvalidateOnAnimation();
            }
        } else if (clockStarted && animating && !introDone) {
            postInvalidateOnAnimation();
        } else if (!clockStarted && startRequested && !hostPaused
                && getWindowVisibility() == View.VISIBLE) {
            // 窗口已就绪且宿主已 resumed，但此次绘制未
            // 满足第一可见帧条件（例如某个祖先仍处于
            // 隐藏状态）。确保下一帧到来，让时钟真正启动。
            postInvalidateOnAnimation();
        }
    }

    /**
     * 按播放头已到达的时间播放 intro 触感节拍。仅在动画
     * 实际运行时调用，因此暂停 / 隐藏的开屏在返回时
     * 不会补发过期节拍，并且播放头步长上限可防止
     * 掉帧跳过某个节拍。
     */
    private void dispatchIntroHaptics(long elapsed) {
        while (nextIntroHaptic < INTRO_HAPTIC_BEATS.length
                && elapsed >= INTRO_HAPTIC_BEATS[nextIntroHaptic].atMs) {
            HapticBeat beat = INTRO_HAPTIC_BEATS[nextIntroHaptic++];
            Haptics.play(getContext(), beat.effect, beat.scale);
        }
    }

    /**
     * 加载反馈：加载态开始时一个旋转提示，然后每半圈
     * 一个轻柔刻度（驱动旋转的同一个播放头的 750 ms），
     * 最多前 8 个刻度，避免慢网络无限震动。
     * 跳过边界的帧最多播放一个刻度，而不是
     * 连续爆发。
     */
    private void dispatchLoadingHaptics(long t) {
        if (!loadingHapticStarted) {
            loadingHapticStarted = true;
            Haptics.play(getContext(), Haptics.SPIN);
        }
        int target = (int) Math.min(LOADING_HAPTIC_MAX_TICKS,
                t / LOADING_HAPTIC_INTERVAL_MS);
        if (target > loadingHapticTicks) {
            loadingHapticTicks = target;
            Haptics.play(getContext(), Haptics.SPLASH_LOADING_TICK);
        }
    }

    /**
     * 加载态：单词、下划线和涂鸦在 LOADING_DISSOLVE_MS
     * 内溶解，同时无穷符号从其在 logo 中的位置滑到
     * 视图中心，略微缩小并以恒定速率旋转。短溶解之后
     * 只绘制无穷位图（每帧一次位图绘制，无图层、无颜色矩阵），
     * 这使该状态在 WebView 加载页面时保持平滑。
     * t 运行在与 intro 相同的带掉帧上限的播放头上，因此掉帧会
     * 放慢旋转而不是跳过；t = 0 时该帧等于
     * intro 的最终帧，因此交接没有可见的跳切。
     */
    private void drawLoading(Canvas canvas, long t) {
        t = Math.max(0L, Math.min(LOADING_MAX_MS, t));

        float dissolve = Math.min(1f, t / (float) LOADING_DISSOLVE_MS);
        float keep = 1f - smoothstep(dissolve);
        if (keep > 0.004f) {
            int alpha = Math.round(255f * keep);
            canvas.save();
            canvas.translate(originX, originY);
            canvas.scale(scale, scale);
            bitmapPaint.setAlpha(alpha);
            canvas.drawBitmap(doodleBitmap, 0f, 0f, bitmapPaint);
            canvas.drawBitmap(wordBitmap, 0f, 0f, bitmapPaint);
            canvas.drawBitmap(swashBitmap, 0f, 0f, bitmapPaint);
            bitmapPaint.setAlpha(255);
            canvas.restore();
        }

        float move = smoothstep(Math.min(1f, t / (float) LOADING_MOVE_MS));
        float fromX = originX + infinityPivotX * scale;
        float fromY = originY + infinityPivotY * scale;
        float cx = fromX + (width * 0.5f - fromX) * move;
        float cy = fromY + (height * 0.5f - fromY) * move;
        float spinScale = scale * (1f + (LOADING_INFINITY_SCALE - 1f) * move);
        float angle = 360f * ((t % LOADING_SPIN_PERIOD_MS)
                / (float) LOADING_SPIN_PERIOD_MS);

        canvas.save();
        canvas.translate(cx, cy);
        canvas.rotate(angle);
        canvas.scale(spinScale, spinScale);
        canvas.translate(-infinityPivotX, -infinityPivotY);
        canvas.drawBitmap(infinityBitmap, 0f, 0f, bitmapPaint);
        canvas.restore();
    }

    /** 标准 smoothstep，定义域 [0, 1]；仅用于加载过渡。 */
    private static float smoothstep(float t) {
        t = Math.max(0f, Math.min(1f, t));
        return t * t * (3f - 2f * t);
    }

    private void finishIntro() {
        if (introDone) {
            return;
        }
        introDone = true;
        playheadMs = INTRO_MS;
        lastFrameUptime = 0L;
        resetFrameIntervals();
        final List<Runnable> callbacks = new ArrayList<>(introCallbacks);
        introCallbacks.clear();
        mainHandler.post(new Runnable() {
            @Override
            public void run() {
                if (released) {
                    return;
                }
                for (Runnable callback : callbacks) {
                    callback.run();
                }
                if (pendingDismiss) {
                    startFadeOut();
                }
            }
        });
    }

    private void startFadeOut() {
        if (released || gone || fadeAnimator != null) {
            return;
        }
        pendingDismiss = false;
        fadeAnimator = ValueAnimator.ofFloat(getAlpha(), 0f);
        fadeAnimator.setDuration(FADE_MS);
        fadeAnimator.setInterpolator(new DecelerateInterpolator(1.4f));
        fadeAnimator.addUpdateListener(new ValueAnimator.AnimatorUpdateListener() {
            @Override
            public void onAnimationUpdate(ValueAnimator animation) {
                setAlpha((Float) animation.getAnimatedValue());
            }
        });
        fadeAnimator.addListener(new AnimatorListenerAdapter() {
            @Override
            public void onAnimationEnd(Animator animation) {
                fadeAnimator = null;
                if (released || gone) {
                    return;
                }
                gone = true;
                setVisibility(GONE);
                Runnable done = dismissDone;
                dismissDone = null;
                if (done != null) {
                    done.run();
                }
            }
        });
        fadeAnimator.start();
    }

    private void drawDoodle(Canvas canvas, long elapsed) {
        float progress = reveal(elapsed, DOODLE_START, DOODLE_DURATION);
        if (progress <= 0f) {
            return;
        }
        if (progress >= 1f) {
            canvas.drawBitmap(doodleBitmap, 0f, 0f, bitmapPaint);
            return;
        }
        drawSweptLayer(canvas, doodleBitmap, DOODLE_BOX, true, progress, 0.3f);
    }

    private void drawSwash(Canvas canvas, long elapsed) {
        float progress = reveal(elapsed, SWASH_START, SWASH_DURATION);
        if (progress <= 0f) {
            return;
        }
        if (progress >= 1f) {
            canvas.drawBitmap(swashBitmap, 0f, 0f, bitmapPaint);
            return;
        }
        drawSweptLayer(canvas, swashBitmap, SWASH_BOX, true, progress, 0.06f);
    }

    private void drawInfinity(Canvas canvas, long elapsed) {
        // 温和缓入缓出：两端慢、中段快，峰值速度为平均值的 1.2 倍。
        float progress = easeInOut(reveal(elapsed, INFINITY_START, INFINITY_DURATION));
        if (progress <= 0f) {
            return;
        }
        if (progress >= 1f || infinityOrderBitmap == null) {
            canvas.drawBitmap(infinityBitmap, 0f, 0f, bitmapPaint);
            return;
        }

        // 通过一笔顺序图显现原始美术资源。顺序图
        // 的红色通道保存画笔首次触及某个像素时已到达的符号
        // 墨迹比例（另可在绿色通道存可选低
        // 字节）；颜色矩阵将其转换为 alpha，于是墨迹
        // 紧跟在移动画笔后方出现，显现边缘保持
        // 柔和。没有重绘任何内容：每个可见像素都是原始 logo。
        // 顺序按墨迹面积排名，因此显现的墨迹平滑跟随
        // 温和缓动的进度；交叉点在回程中上墨
        // （笔画从 NE 臂起笔），所以前沿从不跳过。
        // 当前笔画在 600 ms 内以两端 0.6 倍 / 窗口中段 1.2 倍缓动，
        // 柔边同为 0.050（最快点淡入 25 ms = 60 fps 下 1.5 帧 /
        // 120 fps 下 3.0 帧）。
        //
        // ColorMatrix 单位：矩阵看到 0..255 的 RGB，偏置
        // 列为 0..255（Android 在交给 Skia 前本地会将其除以 255）。
        // 第 0..2 行清零（遮罩只携带 alpha，DST_IN
        // 只读取 alpha）。alpha 行在 0..255 单位下计算：
        //     A = clamp( (1 - feather) * (-R - G/256) / feather
        //                + 255 * progress / feather )
        // 这正好等于预览中的
        //     clamp((progress - (1 - feather) * (R + G/256) / 255) / feather)。
        // (1 - feather) 因子为最后一条柔边带保留其自身的
        // 淡出，使 progress 为 1 时每个像素的 A 都达到 255，与上面的
        // 完整位图分支一致；没有它，最后一帧会弹出
        // 尚未淡出的尾部。偏置上的 255 因子必不可少：没有它，
        // 整个符号会一直透明直到 progress 到达 1，然后
        // 突然弹出。
        int layer = canvas.saveLayer(0f, 0f, ARTBOARD, ARTBOARD, null, Canvas.ALL_SAVE_FLAG);
        canvas.drawBitmap(infinityBitmap, 0f, 0f, bitmapPaint);

        float inverseFeather = 1f / INFINITY_REVEAL_FEATHER;
        float endSafe = 1f - INFINITY_REVEAL_FEATHER;
        // 复用 float[20] 缓冲区：第 0..2 行保持为零，alpha 行为
        // (-endSafe/feather, -endSafe/(256*feather), 0, 0, 255*progress/feather)。
        java.util.Arrays.fill(orderMatrixValues, 0f);
        orderMatrixValues[15] = -endSafe * inverseFeather;
        orderMatrixValues[16] = orderHighPrecision ? -endSafe * inverseFeather / 256f : 0f;
        orderMatrixValues[19] = 255f * progress * inverseFeather;
        orderMatrix.set(orderMatrixValues);
        orderMaskPaint.setColorFilter(new ColorMatrixColorFilter(orderMatrix));
        canvas.drawBitmap(infinityOrderBitmap, 0f, 0f, orderMaskPaint);
        canvas.restoreToCount(layer);
    }

    private void drawWord(Canvas canvas, long elapsed) {
        long inWord = elapsed - WORD_START;
        if (inWord <= 0L) {
            return;
        }
        if (inWord >= WORD_DURATION) {
            canvas.drawBitmap(wordBitmap, 0f, 0f, bitmapPaint);
            return;
        }

        float written = (inWord / (float) WORD_DURATION) * TOTAL_WORD_WEIGHT;
        int layer = canvas.saveLayer(0f, 0f, ARTBOARD, ARTBOARD, null, Canvas.ALL_SAVE_FLAG);
        float consumed = 0f;
        for (float[] part : WORD_PARTS) {
            float weight = part[5];
            if (written >= consumed + weight) {
                maskFillPaint.setShader(null);
                maskFillPaint.setColor(0xFFFFFFFF);
                canvas.drawRect(part[0] - 1f, part[1] - 1f, part[2] + 1f, part[3] + 1f,
                        maskFillPaint);
                consumed += weight;
                continue;
            }
            float local = (written - consumed) / weight;
            if (local > 0f) {
                boolean horizontal = part[4] == 1f;
                drawProgressMask(canvas,
                        part[0] - 1f, part[1] - 1f, part[2] + 1f, part[3] + 1f,
                        horizontal, local, horizontal ? 0.3f : 0.2f);
            }
            break;
        }
        canvas.drawBitmap(wordBitmap, 0f, 0f, sourceInPaint);
        canvas.restoreToCount(layer);
    }

    private void drawSweptLayer(Canvas canvas, Bitmap bitmap, float[] box,
                                boolean horizontal, float progress, float featherFraction) {
        int layer = canvas.saveLayer(0f, 0f, ARTBOARD, ARTBOARD, null, Canvas.ALL_SAVE_FLAG);
        drawProgressMask(canvas, box[0], box[1], box[2], box[3], horizontal, progress,
                featherFraction);
        canvas.drawBitmap(bitmap, 0f, 0f, sourceInPaint);
        canvas.restoreToCount(layer);
    }

    /**
     * 绘制到当前遮罩图层：柔和前沿之前的所有内容
     * 不透明，前沿本身羽化淡出，使显现看起来像墨迹
     * 而不是硬矩形擦除。
     */
    private void drawProgressMask(Canvas canvas, float x0, float y0, float x1, float y1,
                                  boolean horizontal, float progress, float featherFraction) {
        float p = Math.max(0f, Math.min(1f, progress));
        if (p <= 0f) {
            return;
        }
        float start = horizontal ? x0 : y0;
        float end = horizontal ? x1 : y1;
        float span = end - start;
        if (span <= 0f) {
            return;
        }
        float front = start + span * p;
        float feather = Math.max(2f, span * featherFraction);
        float tail = Math.max(start, front - feather);

        maskFillPaint.setShader(null);
        maskFillPaint.setColor(0xFFFFFFFF);
        if (tail > start) {
            if (horizontal) {
                canvas.drawRect(start, y0, tail, y1, maskFillPaint);
            } else {
                canvas.drawRect(x0, start, x1, tail, maskFillPaint);
            }
        }

        if (front > tail) {
            LinearGradient gradient;
            if (horizontal) {
                gradient = new LinearGradient(tail, 0f, front, 0f,
                        0xFFFFFFFF, 0x00FFFFFF, Shader.TileMode.CLAMP);
            } else {
                gradient = new LinearGradient(0f, tail, 0f, front,
                        0xFFFFFFFF, 0x00FFFFFF, Shader.TileMode.CLAMP);
            }
            maskGradientPaint.setShader(gradient);
            maskGradientPaint.setStyle(Paint.Style.FILL);
            if (horizontal) {
                canvas.drawRect(tail, y0, front, y1, maskGradientPaint);
            } else {
                canvas.drawRect(x0, tail, x1, front, maskGradientPaint);
            }
        }
    }

    /**
     * 单个手势的线性显现进度：开始前为 0，start + duration 之后为 1，
     * 其间为恒定速度。涂鸦、单词和
     * 划线直接使用它；drawInfinity 将其包在 easeInOut() 中。
     */
    private static float reveal(long elapsed, long start, long duration) {
        if (elapsed <= start) {
            return 0f;
        }
        if (elapsed >= start + duration) {
            return 1f;
        }
        float t = (elapsed - start) / (float) duration;
        return t;
    }

    /**
     * 无穷笔画的温和缓入缓出：两端为平均速度的 0.6 倍，
     * 中间为 1.2 倍（机主要求的“两端慢、中间快”）。
     * 导数为 0.6 + 2.4*t*(1-t)，因此 t=0.5 时峰值为 1.2，
     * 且曲线单调；smoothstep（两端 0，中段 1.5 倍）会把
     * 最快、最粗的帧放在右下 / SE 臂，这正是
     * 机主看到的卡顿。仅应用于笔画进度，
     * 不应用于其他图层。
     */
    private static float easeInOut(float t) {
        float smooth = t * t * (3f - 2f * t);
        return 0.6f * t + 0.4f * smooth;
    }

    private float dp(float value) {
        return value * density;
    }
}
