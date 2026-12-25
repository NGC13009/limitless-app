package cn.net.limitless;

import android.animation.ObjectAnimator;
import android.animation.ValueAnimator;
import android.app.Activity;
import android.app.Dialog;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.DialogInterface;
import android.content.Intent;
import android.content.res.Configuration;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.Insets;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.drawable.ColorDrawable;
import android.net.Uri;
import android.net.http.SslError;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.Message;
import android.os.SystemClock;
import android.util.DisplayMetrics;
import android.util.Log;
import android.view.DisplayCutout;
import android.view.MenuItem;
import android.view.MotionEvent;
import android.view.PixelCopy;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.ViewGroup;
import android.view.ViewParent;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.view.animation.AccelerateInterpolator;
import android.view.animation.DecelerateInterpolator;
import android.view.animation.LinearInterpolator;
import android.webkit.CookieManager;
import android.webkit.DownloadListener;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.SslErrorHandler;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.EditText;
import android.widget.PopupMenu;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

public class MainActivity extends Activity
        implements ScrollAwareWebView.OnHorizontalSwipeListener {

    private static final String TAG = "Limitless";
    private static final String STATE_URL = "last_url";
    static final String EXTRA_OPEN_URL = "open_url";
    private static final int REQUEST_FILE_CHOOSER = 1001;

    private static final int SCROLL_TRIGGER_DP = 12;
    private static final float PAGE_EDGE_EXTRA_TOP_DP = 12f;
    private static final float PAGE_EDGE_EXTRA_BOTTOM_DP = 12f;
    private static final int DRAWER_BAR_SCRIM = 0x66000000;
    private static final int LOGO_EASTER_EGG_TAPS = 5;
    private static final long LOGO_EASTER_EGG_WINDOW_MS = 800L;
    private static final long LOGO_SPIN_DURATION_MS = 1200L;
    private static final int SWIPE_ACTION_NONE = 0;
    private static final int SWIPE_ACTION_BACK = 1;
    private static final int SWIPE_ACTION_FORWARD = 2;
    private static final int SWIPE_ACTION_MENU = 3;
    private static final float SWIPE_HINT_SHIFT_DP = 32f;
    private static final float SWIPE_HINT_BOTTOM_DP = 72f;
    private static final long SWIPE_HINT_HOLD_MS = 500L;
    private static final long SWIPE_HINT_FADE_MS = 180L;
    private static final int FAVORITE_MENU_RENAME = 1;
    private static final int FAVORITE_MENU_REMOVE = 2;
    private static final long OFFLINE_CAPTURE_TIMEOUT_MS = 120000L;
    private static final float FAVORITE_DRAG_SCALE = 1.03f;
    private static final float FAVORITE_DRAG_ALPHA = 0.85f;

    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    private FrameLayout root;
    private ScrollAwareWebView webView;
    private ProgressBar progressBar;
    private SplashView splashView;
    private View errorView;
    private TextView errorTitleView;
    private TextView errorMessageView;
    private FloatingBallView menuButton;
    private View swipeHint;
    private ImageView swipeHintIcon;
    private TextView swipeHintText;

    private FrameLayout drawerLayer;
    private View drawerScrim;
    private FrameLayout drawerContainer;
    private BackdropView drawerBackdrop;
    private MenuTintView drawerTint;
    private ImageView drawerLogo;
    private LinearLayout drawerContent;
    private LinearLayout drawerMenu;
    private ScrollView drawerScroll;
    private View drawerHeaderDivider;
    private final List<DrawerRow> drawerRows = new ArrayList<>();
    private final List<DrawerCommand> drawerCommands = new ArrayList<>();
    private final List<FavoriteRow> favoriteRows = new ArrayList<>();
    private List<DrawerFavorites.Favorite> favorites = new ArrayList<>();
    private View favoritesSeparator;

    private FavoriteRow favoritePressRow;
    private float favoritePressDownRawY;
    private float favoritePressRawY;
    private boolean favoritePressMoved;
    private Runnable favoriteLongPressRunnable;
    private FavoriteRow favoriteDragRow;
    private float favoriteDragStartRawY;
    private int favoriteDragStartScrollY;
    private int favoriteDragStartIndex;
    private int favoriteDragTargetIndex;
    private boolean favoriteDragMoved;

    private ValueCallback<Uri[]> pendingFileChooser;
    private Runnable privacyPromptRunnable;

    private Dialog privacyDialog;
    private boolean splashGone;
    private boolean splashDismissScheduled;
    private boolean loadFailed;
    private boolean pageLoadStarted;
    private boolean drawerOpen;
    private boolean drawerOpening;
    private boolean drawerClosing;
    private int drawerToken;
    private int drawerPanelWidth;
    private int drawerBlurPx;
    private Bitmap backdropSnapshotBitmap;

    private String lastUrl = "";
    private String failedUrl;
    private long lastBackPressedAt;

    private LimitlessDialog offlineCaptureDialog;
    private OfflineBridgeHost offlineBridgeHost;
    private OfflineSnapshotBridge offlineBridge;
    private Runnable offlineCaptureTimeout;
    private boolean offlineCaptureRunning;
    private int offlineCaptureToken;
    private String offlineCaptureUrl = "";
    private String offlineCaptureTitle = "";
    private String activeOfflineOriginalUrl;
    private volatile boolean offlinePageActive;

    private int scrollThresholdPx;
    private int scrollDirection;
    private int scrollAccum;
    private int insetLeftPx;
    private int insetTopPx;
    private int insetRightPx;
    private int insetBottomPx;
    private int lastLayoutWidthPx;
    private int drawerLogoClickCount;
    private long drawerLogoLastClickAt;
    private ObjectAnimator drawerLogoSpinAnimator;
    private int swipeHintToken;
    private int swipeHintAction = SWIPE_ACTION_NONE;
    private boolean swipeHintArmed;
    private int swipeHintTickBucket;

    private final class DrawerRow {
        final View item;
        final ImageView icon;
        final TextView title;
        final ImageView chevron;
        final View divider;

        DrawerRow(View item, ImageView icon, TextView title, ImageView chevron, View divider) {
            this.item = item;
            this.icon = icon;
            this.title = title;
            this.chevron = chevron;
            this.divider = divider;
        }
    }

    private static final class DrawerCommand {
        final int iconRes;
        final int titleRes;
        final String itemId;
        final Runnable action;

        DrawerCommand(int iconRes, int titleRes, String itemId, Runnable action) {
            this.iconRes = iconRes;
            this.titleRes = titleRes;
            this.itemId = itemId;
            this.action = action;
        }
    }

    private final class FavoriteRow {
        final DrawerFavorites.Favorite favorite;
        final DrawerRow row;

        FavoriteRow(DrawerFavorites.Favorite favorite, DrawerRow row) {
            this.favorite = favorite;
            this.row = row;
        }
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        scrollThresholdPx = Math.max(1, Math.round(SCROLL_TRIGGER_DP
                * getResources().getDisplayMetrics().density));

        setContentView(R.layout.activity_main);

        root = findViewById(R.id.root);
        webView = findViewById(R.id.webview);
        progressBar = findViewById(R.id.progress);
        splashView = findViewById(R.id.splash);
        errorView = findViewById(R.id.error);
        errorTitleView = findViewById(R.id.error_title);
        errorMessageView = findViewById(R.id.error_message);
        menuButton = findViewById(R.id.menu);
        swipeHint = findViewById(R.id.swipe_hint);
        swipeHintIcon = findViewById(R.id.swipe_hint_icon);
        swipeHintText = findViewById(R.id.swipe_hint_text);

        drawerLayer = findViewById(R.id.drawer_layer);
        drawerScrim = findViewById(R.id.drawer_scrim);
        drawerContainer = findViewById(R.id.drawer_container);
        drawerBackdrop = findViewById(R.id.drawer_backdrop);
        drawerTint = findViewById(R.id.drawer_tint);
        drawerLogo = findViewById(R.id.drawer_logo);
        drawerContent = findViewById(R.id.drawer_content);
        drawerMenu = findViewById(R.id.drawer_menu);
        drawerScroll = findViewById(R.id.drawer_scroll);
        drawerHeaderDivider = findViewById(R.id.drawer_header_divider);

        setupEdgeToEdge();
        AppSettings.removeLegacyMenuImage(this);
        setupFloatingBall();
        setupDrawer();
        setupErrorRetry();
        configureWebView();
        applyBarTint();

        String startUrl = getString(R.string.app_url);
        if (savedInstanceState != null) {
            String saved = savedInstanceState.getString(STATE_URL);
            if (saved != null && !saved.isEmpty() && !saved.startsWith("about:")) {
                startUrl = saved;
            }
        }
        String requested = takeOpenUrl(getIntent());
        if (requested != null) {
            startUrl = requested;
        }
        lastUrl = startUrl;

        boolean animateSplash = AppSettings.isSplashAnimationEnabled(this);
        if (animateSplash) {
            splashView.start();
        } else {
            // 用户关闭了开屏。完全跳过品牌画面，
            // 这样首帧就已经是页面（或隐私对话框）。
            splashGone = true;
            splashView.setVisibility(View.GONE);
            menuButton.setActive(true);
            applyBarTint();
        }

        if (AppSettings.isPrivacyAgreed(this)) {
            if (animateSplash) {
                // 首次页面加载等待开屏动画结束。如果并行加载，
                // 会让 WebView 的网络、解析、JS 和首帧绘制工作与开屏动画的
                // 帧争夺资源；飞行模式测试（没有真实页面要加载）完全顺滑，
                // 由此把剩余的卡顿定位到这种争抢上。开屏结束后，开屏画面会
                // 切换到轻量的旋转 ∞ 加载态
                // （loadInitialPage -> SplashView.startLoading），
                // 直到页面就绪（或失败，或 12 s 兜底触发）。
                splashView.whenIntroComplete(new Runnable() {
                    @Override
                    public void run() {
                        loadInitialPage();
                    }
                });
            } else {
                loadInitialPage();
            }
        } else {
            // 隐私提示跟随真实的开屏播放头。开屏时钟从首个可见帧开始计时
            // （而不是在 onCreate 中），因此用墙钟延迟会在这台慢速冷启动设备上
            // 动画尚未开始时就弹出对话框。关闭开屏时，回调仍像以前一样
            // 立即执行。
            schedulePrivacyPrompt(animateSplash);
        }

    }

    private void loadInitialPage() {
        if (pageLoadStarted) {
            return;
        }
        pageLoadStarted = true;
        if (!splashGone && splashView != null) {
            // 串行加载：开屏动画已结束；趁 WebView 还未开始其最繁重的
            // 工作，把开屏切换到轻量加载态（旋转的无穷符号）。关闭开屏动画时
            // splash 已经消失，会跳过这一步。
            splashView.startLoading();
        }
        webView.loadUrl(lastUrl);
        UpdateManager.checkForUpdate(this, false);
        // 如果网络一直挂起，绝不能让用户一直困在品牌画面/加载态中。
        // 开屏通常会在首个页面完成（或失败）后立即自行消失；
        // 这里只是较长的兜底。
        mainHandler.postDelayed(new Runnable() {
            @Override
            public void run() {
                if (!splashGone && !splashDismissScheduled) {
                    if (errorView.getVisibility() != View.VISIBLE) {
                        showProgress(false);
                        if (progressBar.getProgress() <= 0) {
                            progressBar.setProgress(5);
                        }
                    }
                    scheduleSplashDismiss();
                }
            }
        }, 12000L);
    }

    // ---------------------------------------------------------------------
    // 边到边窗口与滚动区域 inset
    // ---------------------------------------------------------------------

    private void setupEdgeToEdge() {
        Window window = getWindow();
        if (Build.VERSION.SDK_INT >= 30) {
            window.setDecorFitsSystemWindows(false);
        } else {
            int flags = window.getDecorView().getSystemUiVisibility();
            flags |= View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                    | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION;
            window.getDecorView().setSystemUiVisibility(flags);
        }
        if (Build.VERSION.SDK_INT >= 29) {
            window.setStatusBarContrastEnforced(false);
            window.setNavigationBarContrastEnforced(false);
        }
        if (Build.VERSION.SDK_INT >= 28) {
            window.setNavigationBarDividerColor(Color.TRANSPARENT);
            WindowManager.LayoutParams attrs = window.getAttributes();
            attrs.layoutInDisplayCutoutMode =
                    WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            window.setAttributes(attrs);
        }
        window.addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
        window.setStatusBarColor(Color.TRANSPARENT);
        window.setNavigationBarColor(Color.TRANSPARENT);
        root.setOnApplyWindowInsetsListener(new EdgeInsetsListener());
        root.addOnLayoutChangeListener(new EdgeLayoutListener());
        root.requestApplyInsets();
    }

    private final class EdgeInsetsListener implements View.OnApplyWindowInsetsListener {
        @Override
        public WindowInsets onApplyWindowInsets(View v, WindowInsets insets) {
            int[] barInsets;
            if (Build.VERSION.SDK_INT >= 30) {
                barInsets = InsetsApi30.read(insets);
            } else if (Build.VERSION.SDK_INT >= 28) {
                barInsets = InsetsApi28.read(insets);
            } else {
                barInsets = new int[]{
                        insets.getStableInsetLeft(),
                        insets.getStableInsetTop(),
                        insets.getStableInsetRight(),
                        insets.getStableInsetBottom(),
                };
            }
            int left = barInsets[0];
            int top = barInsets[1];
            int right = barInsets[2];
            int bottom = barInsets[3];
            updateEdgeInsets(left, top, right, bottom);
            return withoutSystemBarInsets(insets);
        }
    }

    /**
     * 传给子视图的 insets 中，系统栏和显示挖孔已由原生布局与 PageInsetScript 处理，
     * 清零这些类型可避免 WebView 在支持 WindowInsets 的内核上再通过
     * safe-area-inset-* 垫一层。IME insets 必须原样保留给 WebView：内核据此调整
     * 可视视口，把页面缩到键盘上方。
     *
     * 不要根据 IME insets 修改 WebView 的原生尺寸（例如给页面容器加底部 padding）：
     * 键盘弹出时 WebView 被重新布局会让 Chromium 的输入连接失效并立刻收起键盘，
     * 表现为点击输入框却弹不出输入法。
     */
    private static WindowInsets withoutSystemBarInsets(WindowInsets insets) {
        if (Build.VERSION.SDK_INT >= 30) {
            return InsetsApi30.withoutSystemBarInsets(insets);
        }
        if (Build.VERSION.SDK_INT >= 29) {
            return InsetsApi29.withoutSystemBarInsets(insets);
        }
        return insets.replaceSystemWindowInsets(new Rect(0, 0, 0, 0));
    }

    /** API 30+ 的 systemBars + displayCutout insets；类型隔离在嵌套类中。 */
    private static final class InsetsApi30 {
        static int[] read(WindowInsets insets) {
            Insets bars = insets.getInsets(
                    WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
            return new int[]{bars.left, bars.top, bars.right, bars.bottom};
        }

        static WindowInsets withoutSystemBarInsets(WindowInsets insets) {
            return new WindowInsets.Builder(insets)
                    .setInsets(WindowInsets.Type.systemBars()
                            | WindowInsets.Type.displayCutout(), Insets.NONE)
                    .build();
        }
    }

    /** API 29 的 WindowInsets.Builder；没有 WindowInsets.Type。 */
    private static final class InsetsApi29 {
        static WindowInsets withoutSystemBarInsets(WindowInsets insets) {
            return new WindowInsets.Builder(insets)
                    .setSystemWindowInsets(Insets.NONE)
                    .setStableInsets(Insets.NONE)
                    .build();
        }
    }

    /** API 28–29：稳定栏 insets 与显示挖孔安全区取最大值。 */
    private static final class InsetsApi28 {
        static int[] read(WindowInsets insets) {
            int left = insets.getStableInsetLeft();
            int top = insets.getStableInsetTop();
            int right = insets.getStableInsetRight();
            int bottom = insets.getStableInsetBottom();
            DisplayCutout cutout = insets.getDisplayCutout();
            if (cutout != null) {
                left = Math.max(left, cutout.getSafeInsetLeft());
                top = Math.max(top, cutout.getSafeInsetTop());
                right = Math.max(right, cutout.getSafeInsetRight());
                bottom = Math.max(bottom, cutout.getSafeInsetBottom());
            }
            return new int[]{left, top, right, bottom};
        }
    }

    private final class EdgeLayoutListener implements View.OnLayoutChangeListener {
        @Override
        public void onLayoutChange(View v, int left, int top, int right, int bottom,
                                   int oldLeft, int oldTop, int oldRight, int oldBottom) {
            int width = right - left;
            if (width > 0 && width != lastLayoutWidthPx) {
                lastLayoutWidthPx = width;
                applyPageInsets();
            }
        }
    }

    private void updateEdgeInsets(int left, int top, int right, int bottom) {
        boolean barInsetsChanged = left != insetLeftPx || top != insetTopPx
                || right != insetRightPx || bottom != insetBottomPx;
        insetLeftPx = left;
        insetTopPx = top;
        insetRightPx = right;
        insetBottomPx = bottom;
        if (barInsetsChanged) {
            int base = dp(32f);
            errorView.setPadding(base + left, base + top, base + right, base + bottom);
            drawerContent.setPadding(left, top, right, bottom);
            menuButton.setSafeInsets(left, top, right, bottom);
            ViewGroup.LayoutParams swipeHintParams = swipeHint.getLayoutParams();
            if (swipeHintParams instanceof FrameLayout.LayoutParams) {
                FrameLayout.LayoutParams params =
                        (FrameLayout.LayoutParams) swipeHintParams;
                int hintBottom = bottom + dp(SWIPE_HINT_BOTTOM_DP);
                if (params.bottomMargin != hintBottom) {
                    params.bottomMargin = hintBottom;
                    swipeHint.setLayoutParams(params);
                }
            }
            ViewGroup.LayoutParams progressParams = progressBar.getLayoutParams();
            if (progressParams instanceof FrameLayout.LayoutParams) {
                FrameLayout.LayoutParams params = (FrameLayout.LayoutParams) progressParams;
                if (params.leftMargin != left || params.topMargin != top
                        || params.rightMargin != right) {
                    params.leftMargin = left;
                    params.topMargin = top;
                    params.rightMargin = right;
                    progressBar.setLayoutParams(params);
                }
            }
            applyPageInsets();
        }
    }

    /**
     * 页面一直绘制到透明系统栏后方，但其文档会获得额外的顶部/底部 padding，
     * 使开头和末尾的内容避开状态栏区域、手势区域和导航栏。
     * 数值使用当前视口缩放从 dp 转换为 CSS px，因此没有
     * width=device-width 视口的页面也能得到正确的视觉间距。
     * 在同一文档上重复运行会保留页面自身的 body padding
     * （原始值只在页面中记录一次）。
     */
    private void applyPageInsets() {
        if (webView == null) {
            return;
        }
        String url = webView.getUrl();
        if (url == null || url.isEmpty() || url.startsWith("about:")) {
            return;
        }
        float density = getResources().getDisplayMetrics().density;
        if (density <= 0f) {
            density = 1f;
        }
        float leftDp = insetLeftPx / density;
        float topDp = insetTopPx / density + PAGE_EDGE_EXTRA_TOP_DP;
        float rightDp = insetRightPx / density;
        float bottomDp = insetBottomPx / density + PAGE_EDGE_EXTRA_BOTTOM_DP;
        int widthPx = root.getWidth();
        if (widthPx <= 0) {
            widthPx = lastLayoutWidthPx;
        }
        float windowDp = widthPx > 0 ? widthPx / density : 0f;
        if (windowDp <= 0f) {
            windowDp = getResources().getConfiguration().screenWidthDp;
        }
        if (windowDp <= 0f) {
            windowDp = getResources().getDisplayMetrics().widthPixels / density;
        }
        String js = PageInsetScript.build(leftDp, topDp, rightDp, bottomDp, windowDp);
        webView.evaluateJavascript(js, null);
    }

    // ---------------------------------------------------------------------
    // 悬浮按钮与滚动行为
    // ---------------------------------------------------------------------

    private void setupFloatingBall() {
        menuButton.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(MainActivity.this, Haptics.DRAWER_OPEN);
                openDrawer();
            }
        });
        menuButton.setOnLongPressListener(new FloatingBallView.OnLongPressListener() {
            @Override
            public void onLongPress(FloatingBallView view) {
                if (!splashGone || !AppSettings.isPrivacyAgreed(MainActivity.this)
                        || drawerOpen || drawerOpening || drawerClosing) {
                    return;
                }
                addCurrentPageToFavorites();
            }
        });
        menuButton.setActive(false);
    }

    private void setupErrorRetry() {
        View retry = findViewById(R.id.error_retry);
        if (retry == null) {
            return;
        }
        retry.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(MainActivity.this, Haptics.TAP);
                retryLoad();
            }
        });
    }

    private void onPageScrolled(int deltaY, int scrollY) {
        if (scrollY <= 0) {
            scrollDirection = 0;
            scrollAccum = 0;
            menuButton.notifyScrollUp();
            return;
        }
        if (deltaY > 0) {
            if (scrollDirection != 1) {
                scrollDirection = 1;
                scrollAccum = 0;
            }
            scrollAccum += deltaY;
            if (scrollAccum >= scrollThresholdPx) {
                scrollAccum = 0;
                menuButton.notifyScrollDown();
            }
        } else if (deltaY < 0) {
            if (scrollDirection != -1) {
                scrollDirection = -1;
                scrollAccum = 0;
            }
            scrollAccum += -deltaY;
            if (scrollAccum >= scrollThresholdPx) {
                scrollAccum = 0;
                menuButton.notifyScrollUp();
            }
        }
    }

    private void resetScrollTracking() {
        scrollDirection = 0;
        scrollAccum = 0;
        menuButton.resetScrollHidden();
    }

    /**
     * 页面横滑手势。用户设置决定右滑（从左到右）归哪个动作所有：
     * 页面后退，还是侧边抽屉。在导航模式下，当没有可后退的历史时
     * 抽屉仍会打开，因此在首页也绝不会无法通过手势打开菜单。
     * 手指移动期间，同一动作会由一个小胶囊形提示进行预览。
     * 在手指抬起前不会执行任何操作；之后提示停留 0.5 s 再淡出。
     */
    private int resolveSwipeAction(int direction) {
        if (!splashGone || !AppSettings.isPrivacyAgreed(this)
                || drawerOpen || drawerOpening || drawerClosing) {
            return SWIPE_ACTION_NONE;
        }
        int mode = AppSettings.getGestureMode(this);
        if (direction > 0) {
            if (mode == AppSettings.GESTURE_DRAWER) {
                return SWIPE_ACTION_MENU;
            }
            if (webView != null && webView.canGoBack()) {
                return SWIPE_ACTION_BACK;
            }
            return SWIPE_ACTION_MENU;
        }
        if (mode == AppSettings.GESTURE_WEB_NAVIGATION && webView != null
                && webView.canGoForward()) {
            return SWIPE_ACTION_FORWARD;
        }
        return SWIPE_ACTION_NONE;
    }

    @Override
    public boolean onHorizontalSwipeProgress(int direction, float progress) {
        int action = resolveSwipeAction(direction);
        if (action == SWIPE_ACTION_NONE) {
            hideSwipeHint(true);
            return false;
        }
        showSwipeHint(action, direction, progress);
        return true;
    }

    @Override
    public void onHorizontalSwipeCancel() {
        hideSwipeHint(false);
    }

    @Override
    public void onHorizontalSwipeReleased() {
        holdSwipeHintAfterRelease();
    }

    @Override
    public boolean onHorizontalSwipe(int direction) {
        int action = resolveSwipeAction(direction);
        if (action == SWIPE_ACTION_NONE) {
            hideSwipeHint(true);
            return false;
        }
        showSwipeHint(action, direction, 1f);
        if (action == SWIPE_ACTION_BACK) {
            Haptics.play(this, Haptics.NAV_BACK);
            webView.goBack();
        } else if (action == SWIPE_ACTION_FORWARD) {
            Haptics.play(this, Haptics.NAV_FORWARD);
            webView.goForward();
        } else {
            Haptics.play(this, Haptics.DRAWER_OPEN);
            openDrawer();
        }
        return true;
    }

    private void showSwipeHint(int action, int direction, float progress) {
        if (swipeHint == null) {
            return;
        }
        if (swipeHintAction != action) {
            int labelRes;
            if (action == SWIPE_ACTION_BACK) {
                swipeHintIcon.setImageResource(R.drawable.ic_back);
                swipeHintIcon.setRotation(0f);
                labelRes = R.string.swipe_hint_back;
            } else if (action == SWIPE_ACTION_FORWARD) {
                swipeHintIcon.setImageResource(R.drawable.ic_back);
                swipeHintIcon.setRotation(180f);
                labelRes = R.string.swipe_hint_forward;
            } else {
                swipeHintIcon.setImageResource(R.drawable.ic_menu);
                swipeHintIcon.setRotation(0f);
                labelRes = R.string.swipe_hint_menu;
            }
            swipeHintText.setText(labelRes);
            swipeHintAction = action;
        }
        float p = Math.max(0f, Math.min(1f, progress));
        int bucket = Math.min(3, (int) Math.floor(p * 4f));
        if (bucket > swipeHintTickBucket) {
            Haptics.play(this, Haptics.SWIPE_TICK);
        }
        swipeHintTickBucket = bucket;
        swipeHintToken++;
        swipeHint.animate().cancel();
        swipeHint.setVisibility(View.VISIBLE);
        swipeHint.setAlpha(0.35f + 0.65f * p);
        float scale = 0.88f + 0.12f * p;
        swipeHint.setScaleX(scale);
        swipeHint.setScaleY(scale);
        swipeHint.setTranslationX(direction * dp(SWIPE_HINT_SHIFT_DP) * p);
        boolean armed = p >= 1f;
        if (armed && !swipeHintArmed) {
            Haptics.play(this, Haptics.SWIPE_ARM);
        }
        swipeHintArmed = armed;
    }

    private void holdSwipeHintAfterRelease() {
        if (swipeHint == null || swipeHint.getVisibility() != View.VISIBLE) {
            return;
        }
        final int token = ++swipeHintToken;
        swipeHint.animate().cancel();
        swipeHintAction = SWIPE_ACTION_NONE;
        swipeHintArmed = false;
        swipeHintTickBucket = 0;
        mainHandler.postDelayed(new Runnable() {
            @Override
            public void run() {
                if (token != swipeHintToken) {
                    return;
                }
                swipeHint.animate()
                        .alpha(0f)
                        .setDuration(SWIPE_HINT_FADE_MS)
                        .setInterpolator(new AccelerateInterpolator(1.2f))
                        .withEndAction(new Runnable() {
                            @Override
                            public void run() {
                                if (token == swipeHintToken) {
                                    swipeHint.setVisibility(View.INVISIBLE);
                                }
                            }
                        })
                        .start();
            }
        }, SWIPE_HINT_HOLD_MS);
    }

    /**
     * @param immediate 手势从未是有效动作、提示应立即消失时为 true；
     *                  拖动中途转为纵向或取消时，为 false，走快速中止淡出。
     */
    private void hideSwipeHint(boolean immediate) {
        if (swipeHint == null) {
            return;
        }
        final int token = ++swipeHintToken;
        swipeHint.animate().cancel();
        swipeHintAction = SWIPE_ACTION_NONE;
        swipeHintArmed = false;
        swipeHintTickBucket = 0;
        if (immediate) {
            swipeHint.setVisibility(View.INVISIBLE);
            swipeHint.setAlpha(0f);
            swipeHint.setTranslationX(0f);
            return;
        }
        if (swipeHint.getVisibility() != View.VISIBLE) {
            return;
        }
        swipeHint.animate()
                .alpha(0f)
                .setDuration(120L)
                .setInterpolator(new AccelerateInterpolator(1.2f))
                .withEndAction(new Runnable() {
                    @Override
                    public void run() {
                        if (token == swipeHintToken) {
                            swipeHint.setVisibility(View.INVISIBLE);
                        }
                    }
                })
                .start();
    }

    // ---------------------------------------------------------------------
    // 侧边抽屉
    // ---------------------------------------------------------------------

    private void setupDrawer() {
        drawerScrim.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(MainActivity.this, Haptics.DRAWER_CLOSE);
                closeDrawer(null);
            }
        });

        drawerLogo.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                registerDrawerLogoClick();
            }
        });

        addDrawerItem(R.drawable.ic_menu_home, R.string.menu_home,
                null, new Runnable() {
            @Override
            public void run() {
                webView.loadUrl(getString(R.string.app_url));
            }
        });
        addDrawerItem(R.drawable.ic_menu_refresh, R.string.menu_refresh,
                AppSettings.DRAWER_ITEM_REFRESH, new Runnable() {
            @Override
            public void run() {
                if (errorView.getVisibility() == View.VISIBLE) {
                    retryLoad();
                } else {
                    webView.reload();
                }
            }
        });
        addDrawerItem(R.drawable.ic_menu_share, R.string.menu_share,
                AppSettings.DRAWER_ITEM_SHARE, new Runnable() {
            @Override
            public void run() {
                shareCurrentPage();
            }
        });
        addDrawerItem(R.drawable.ic_menu_copy, R.string.menu_copy_link,
                AppSettings.DRAWER_ITEM_COPY_LINK, new Runnable() {
            @Override
            public void run() {
                copyCurrentUrl();
            }
        });
        addDrawerItem(R.drawable.ic_menu_favorite_add, R.string.menu_favorite,
                AppSettings.DRAWER_ITEM_FAVORITE, new Runnable() {
            @Override
            public void run() {
                addCurrentPageToFavorites();
            }
        });
        addDrawerItem(R.drawable.ic_menu_offline, R.string.menu_offline_cache,
                AppSettings.DRAWER_ITEM_OFFLINE_CACHE, new Runnable() {
            @Override
            public void run() {
                cacheCurrentPageOffline();
            }
        });
        addDrawerItem(R.drawable.ic_menu_browser, R.string.menu_browser,
                AppSettings.DRAWER_ITEM_BROWSER, new Runnable() {
            @Override
            public void run() {
                openExternal(currentUrl());
            }
        });
        addDrawerItem(R.drawable.ic_settings, R.string.settings_title,
                null, new Runnable() {
            @Override
            public void run() {
                startSettings();
            }
        });
        addDrawerItem(R.drawable.ic_menu_exit, R.string.menu_exit,
                AppSettings.DRAWER_ITEM_EXIT, new Runnable() {
            @Override
            public void run() {
                finish();
            }
        });
        rebuildDrawerMenu();
    }

    private void addDrawerItem(int iconRes, int titleRes,
                               String itemId, final Runnable action) {
        drawerCommands.add(new DrawerCommand(iconRes, titleRes, itemId, action));
    }

    private DrawerRow createDrawerRow(final int iconRes, int titleRes,
                                      final Runnable action) {
        View item = getLayoutInflater().inflate(R.layout.item_drawer_menu, drawerMenu, false);
        final ImageView icon = item.findViewById(R.id.drawer_item_icon);
        TextView title = item.findViewById(R.id.drawer_item_title);
        final ImageView chevron = item.findViewById(R.id.drawer_item_chevron);
        final View divider = item.findViewById(R.id.drawer_item_divider);
        icon.setImageResource(iconRes);
        title.setText(titleRes);
        item.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                if (drawerClosing || !drawerOpen) {
                    return;
                }
                Haptics.play(MainActivity.this, Haptics.DRAWER_TAP);
                closeDrawer(action);
            }
        });
        return new DrawerRow(item, icon, title, chevron, divider);
    }

    private void rebuildDrawerMenu() {
        if (drawerMenu == null) {
            return;
        }
        cancelFavoriteInteraction();
        drawerMenu.removeAllViews();
        drawerRows.clear();
        favoriteRows.clear();
        favorites = DrawerFavorites.load(this);
        favoritesSeparator = null;

        List<DrawerCommand> visibleCommands = new ArrayList<>();
        for (DrawerCommand command : drawerCommands) {
            if (command.itemId == null
                    || AppSettings.isDrawerItemVisible(this, command.itemId)) {
                visibleCommands.add(command);
            }
        }
        boolean hasFavorites = !favorites.isEmpty();
        for (int i = 0; i < visibleCommands.size(); i++) {
            DrawerCommand command = visibleCommands.get(i);
            DrawerRow row = createDrawerRow(command.iconRes, command.titleRes,
                    command.action);
            if (hasFavorites && i == visibleCommands.size() - 1) {
                row.divider.setVisibility(View.GONE);
            }
            drawerMenu.addView(row.item);
            drawerRows.add(row);
        }
        if (hasFavorites) {
            favoritesSeparator = new View(this);
            LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, dp(1f));
            params.topMargin = dp(8f);
            params.bottomMargin = dp(8f);
            favoritesSeparator.setLayoutParams(params);
            drawerMenu.addView(favoritesSeparator);
            for (DrawerFavorites.Favorite favorite : favorites) {
                addFavoriteRow(favorite);
            }
        }
        updateDrawerTone(AppSettings.isDarkColor(AppSettings.getMenuColor(this)));
    }

    private void addFavoriteRow(final DrawerFavorites.Favorite favorite) {
        View item = getLayoutInflater().inflate(R.layout.item_drawer_menu, drawerMenu, false);
        final ImageView icon = item.findViewById(R.id.drawer_item_icon);
        final TextView title = item.findViewById(R.id.drawer_item_title);
        final ImageView chevron = item.findViewById(R.id.drawer_item_chevron);
        final View divider = item.findViewById(R.id.drawer_item_divider);
        icon.setImageResource(favorite.offline
                ? R.drawable.ic_menu_offline : R.drawable.ic_menu_bookmark);
        title.setText(favorite.title);
        final DrawerRow row = new DrawerRow(item, icon, title, chevron, divider);
        final FavoriteRow entry = new FavoriteRow(favorite, row);
        item.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                if (drawerClosing || !drawerOpen) {
                    return;
                }
                Haptics.play(MainActivity.this, Haptics.DRAWER_TAP);
                closeDrawer(new Runnable() {
                    @Override
                    public void run() {
                        openFavoriteUrl(favorite);
                    }
                });
            }
        });
        item.setOnTouchListener(new View.OnTouchListener() {
            @Override
            public boolean onTouch(View v, MotionEvent event) {
                return handleFavoriteTouch(entry, v, event);
            }
        });
        drawerMenu.addView(item);
        drawerRows.add(row);
        favoriteRows.add(entry);
    }

    private boolean handleFavoriteTouch(final FavoriteRow entry, final View view,
                                        MotionEvent event) {
        int action = event.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            cancelFavoriteInteraction();
            favoritePressRow = entry;
            favoritePressDownRawY = event.getRawY();
            favoritePressRawY = favoritePressDownRawY;
            favoritePressMoved = false;
            view.setPressed(true);
            final View pressedView = view;
            favoriteLongPressRunnable = new Runnable() {
                @Override
                public void run() {
                    favoriteLongPressRunnable = null;
                    if (favoritePressRow != entry || favoritePressMoved
                            || favoriteDragRow != null) {
                        return;
                    }
                    beginFavoriteDrag(entry, pressedView);
                }
            };
            mainHandler.postDelayed(favoriteLongPressRunnable,
                    ViewConfiguration.getLongPressTimeout());
            return true;
        }
        if (favoriteDragRow == entry) {
            if (action == MotionEvent.ACTION_MOVE) {
                updateFavoriteDrag(entry, view, event.getRawY());
            } else if (action == MotionEvent.ACTION_UP) {
                finishFavoriteDrag(entry, view, event.getRawY(), true);
            } else if (action == MotionEvent.ACTION_CANCEL) {
                finishFavoriteDrag(entry, view, event.getRawY(), false);
            }
            return true;
        }
        if (favoritePressRow != entry) {
            return false;
        }
        if (action == MotionEvent.ACTION_MOVE) {
            favoritePressRawY = event.getRawY();
            int slop = ViewConfiguration.get(this).getScaledTouchSlop();
            if (Math.abs(favoritePressRawY - favoritePressDownRawY) > slop) {
                favoritePressMoved = true;
                view.setPressed(false);
                cancelFavoriteLongPress();
            }
            return true;
        }
        if (action == MotionEvent.ACTION_UP) {
            boolean click = !favoritePressMoved;
            clearFavoritePress();
            view.setPressed(false);
            if (click) {
                view.performClick();
            }
            return true;
        }
        if (action == MotionEvent.ACTION_CANCEL) {
            clearFavoritePress();
            view.setPressed(false);
            return true;
        }
        return true;
    }

    private void beginFavoriteDrag(FavoriteRow entry, View view) {
        if (favoriteDragRow != null || !favoriteRows.contains(entry)) {
            return;
        }
        cancelFavoriteLongPress();
        favoritePressRow = null;
        favoritePressMoved = false;
        view.setPressed(false);
        favoriteDragRow = entry;
        favoriteDragStartIndex = favoriteRows.indexOf(entry);
        favoriteDragTargetIndex = favoriteDragStartIndex;
        favoriteDragStartRawY = favoritePressRawY;
        favoriteDragStartScrollY = drawerScroll == null ? 0 : drawerScroll.getScrollY();
        favoriteDragMoved = false;
        view.setScaleX(FAVORITE_DRAG_SCALE);
        view.setScaleY(FAVORITE_DRAG_SCALE);
        view.setAlpha(FAVORITE_DRAG_ALPHA);
        view.setTranslationZ(dp(6f));
        ViewParent parent = view.getParent();
        if (parent != null) {
            parent.requestDisallowInterceptTouchEvent(true);
        }
        Haptics.play(this, Haptics.DRAG_START);
    }

    private void updateFavoriteDrag(FavoriteRow entry, View view, float rawY) {
        if (favoriteDragRow != entry) {
            return;
        }
        int slop = ViewConfiguration.get(this).getScaledTouchSlop();
        float deltaY = rawY - favoriteDragStartRawY;
        if (Math.abs(deltaY) > slop) {
            favoriteDragMoved = true;
        }
        autoScrollFavoriteDrag(rawY);
        int scrollDelta = drawerScroll == null ? 0
                : drawerScroll.getScrollY() - favoriteDragStartScrollY;
        view.setTranslationY(deltaY + scrollDelta);
        if (!favoriteDragMoved) {
            return;
        }
        int target = computeFavoriteDropIndex(entry, rawY);
        if (target != favoriteDragTargetIndex) {
            favoriteDragTargetIndex = target;
            applyFavoriteDragOffsets();
            Haptics.play(this, Haptics.REORDER_TICK);
        }
    }

    private void applyFavoriteDragOffsets() {
        if (favoriteDragRow == null) {
            return;
        }
        int draggedIndex = favoriteDragStartIndex;
        int target = favoriteDragTargetIndex;
        int shift = favoriteDragRow.row.item.getHeight();
        for (int i = 0; i < favoriteRows.size(); i++) {
            FavoriteRow row = favoriteRows.get(i);
            if (row == favoriteDragRow) {
                continue;
            }
            float offset = 0f;
            if (target > draggedIndex && i > draggedIndex && i <= target) {
                offset = -shift;
            } else if (target < draggedIndex && i >= target && i < draggedIndex) {
                offset = shift;
            }
            row.row.item.setTranslationY(offset);
        }
    }

    private void resetFavoriteDragOffsets() {
        for (FavoriteRow row : favoriteRows) {
            row.row.item.setTranslationY(0f);
        }
    }

    private void autoScrollFavoriteDrag(float rawY) {
        if (drawerScroll == null || drawerScroll.getHeight() <= 0) {
            return;
        }
        int[] location = new int[2];
        drawerScroll.getLocationOnScreen(location);
        int top = location[1];
        int bottom = top + drawerScroll.getHeight();
        int edge = dp(48f);
        int dy = 0;
        if (rawY < top + edge) {
            float ratio = Math.min(1f, (top + edge - rawY) / (float) edge);
            dy = -Math.max(1, Math.round(dp(12f) * ratio));
        } else if (rawY > bottom - edge) {
            float ratio = Math.min(1f, (rawY - (bottom - edge)) / (float) edge);
            dy = Math.max(1, Math.round(dp(12f) * ratio));
        }
        if (dy != 0) {
            drawerScroll.scrollBy(0, dy);
        }
    }

    private int computeFavoriteDropIndex(FavoriteRow dragged, float rawY) {
        int index = 0;
        int[] menuLocation = new int[2];
        drawerMenu.getLocationOnScreen(menuLocation);
        for (FavoriteRow row : favoriteRows) {
            if (row == dragged) {
                continue;
            }
            float center = menuLocation[1] + row.row.item.getTop()
                    + row.row.item.getHeight() / 2f;
            if (rawY > center) {
                index++;
            }
        }
        return index;
    }

    private void finishFavoriteDrag(FavoriteRow entry, View view, float rawY,
                                    boolean commit) {
        if (favoriteDragRow != entry) {
            return;
        }
        boolean moved = favoriteDragMoved;
        int from = favoriteDragStartIndex;
        int to = favoriteDragTargetIndex;
        if (commit && moved) {
            to = computeFavoriteDropIndex(entry, rawY);
        }
        resetFavoriteDragVisual(view);
        resetFavoriteDragOffsets();
        favoriteDragRow = null;
        favoritePressRow = null;
        favoritePressMoved = false;
        if (!commit) {
            return;
        }
        if (!moved) {
            showFavoriteMenu(entry);
            return;
        }
        Haptics.play(this, Haptics.SNAP);
        if (to != from) {
            moveListItem(favorites, from, to);
            moveListItem(favoriteRows, from, to);
            DrawerFavorites.save(this, favorites);
            mainHandler.post(new Runnable() {
                @Override
                public void run() {
                    rebuildDrawerMenu();
                }
            });
        }
    }

    private static <T> void moveListItem(List<T> list, int from, int to) {
        if (from == to || from < 0 || to < 0
                || from >= list.size() || to >= list.size()) {
            return;
        }
        T item = list.remove(from);
        list.add(to, item);
    }

    private void resetFavoriteDragVisual(View view) {
        view.setTranslationY(0f);
        view.setScaleX(1f);
        view.setScaleY(1f);
        view.setAlpha(1f);
        view.setTranslationZ(0f);
        ViewParent parent = view.getParent();
        if (parent != null) {
            parent.requestDisallowInterceptTouchEvent(false);
        }
    }

    private void cancelFavoriteLongPress() {
        if (favoriteLongPressRunnable != null) {
            mainHandler.removeCallbacks(favoriteLongPressRunnable);
            favoriteLongPressRunnable = null;
        }
    }

    private void clearFavoritePress() {
        favoritePressRow = null;
        favoritePressMoved = false;
        cancelFavoriteLongPress();
    }

    private void cancelFavoriteInteraction() {
        cancelFavoriteLongPress();
        if (favoriteDragRow != null) {
            resetFavoriteDragVisual(favoriteDragRow.row.item);
            resetFavoriteDragOffsets();
            favoriteDragRow = null;
        }
        if (favoritePressRow != null) {
            favoritePressRow.row.item.setPressed(false);
            favoritePressRow = null;
        }
        favoritePressMoved = false;
    }

    private void showFavoriteMenu(final FavoriteRow entry) {
        Haptics.play(this, Haptics.SELECT);
        final String url = entry.favorite.url;
        PopupMenu menu = new PopupMenu(this, entry.row.item);
        menu.getMenu().add(0, FAVORITE_MENU_RENAME, 0, R.string.favorite_rename);
        menu.getMenu().add(0, FAVORITE_MENU_REMOVE, 1, R.string.favorite_remove);
        menu.setOnMenuItemClickListener(new PopupMenu.OnMenuItemClickListener() {
            @Override
            public boolean onMenuItemClick(MenuItem item) {
                int id = item.getItemId();
                if (id == FAVORITE_MENU_RENAME) {
                    Haptics.play(MainActivity.this, Haptics.TAP);
                    showRenameFavoriteDialog(url);
                    return true;
                }
                if (id == FAVORITE_MENU_REMOVE) {
                    removeFavorite(url);
                    return true;
                }
                return false;
            }
        });
        menu.show();
    }

    private void removeFavorite(String url) {
        List<DrawerFavorites.Favorite> current = DrawerFavorites.load(this);
        int index = DrawerFavorites.indexOfUrl(current, url);
        if (index < 0) {
            return;
        }
        DrawerFavorites.Favorite removed = current.remove(index);
        DrawerFavorites.save(this, current);
        if (removed.offline) {
            OfflineStore.deleteSnapshot(this, removed.url);
        }
        Haptics.play(this, Haptics.FAVORITE_REMOVE);
        mainHandler.post(new Runnable() {
            @Override
            public void run() {
                rebuildDrawerMenu();
            }
        });
        Toast.makeText(this, R.string.favorite_removed, Toast.LENGTH_SHORT).show();
    }

    private void showRenameFavoriteDialog(final String url) {
        List<DrawerFavorites.Favorite> current = DrawerFavorites.load(this);
        int index = DrawerFavorites.indexOfUrl(current, url);
        if (index < 0) {
            return;
        }
        DrawerFavorites.Favorite existing = current.get(index);
        View content = getLayoutInflater().inflate(R.layout.dialog_rename_favorite, null);
        final EditText input = content.findViewById(R.id.favorite_rename_input);
        input.setText(existing.title);
        input.setSelection(input.getText().length());
        final LimitlessDialog alert = new LimitlessDialog.Builder(this)
                .setTitle(R.string.favorite_rename_title)
                .setView(content)
                .setPositiveButton(R.string.favorite_rename_confirm, null)
                .setNegativeButton(R.string.favorite_cancel,
                        new DialogInterface.OnClickListener() {
                            @Override
                            public void onClick(DialogInterface d, int which) {
                                Haptics.play(MainActivity.this, Haptics.TAP);
                            }
                        })
                .create();
        alert.show();
        alert.getButton(LimitlessDialog.BUTTON_POSITIVE).setOnClickListener(
                new View.OnClickListener() {
                    @Override
                    public void onClick(View v) {
                        String text = input.getText().toString().trim();
                        if (text.isEmpty()) {
                            Haptics.play(MainActivity.this, Haptics.ERROR);
                            input.setError(getString(R.string.favorite_title_empty));
                            return;
                        }
                        renameFavorite(url, text);
                        alert.dismiss();
                    }
                });
        input.requestFocus();
        Window window = alert.getWindow();
        if (window != null) {
            window.setSoftInputMode(
                    WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE);
        }
    }

    private void renameFavorite(String url, String newTitle) {
        List<DrawerFavorites.Favorite> current = DrawerFavorites.load(this);
        int index = DrawerFavorites.indexOfUrl(current, url);
        if (index < 0) {
            return;
        }
        current.set(index, current.get(index).withTitle(newTitle));
        DrawerFavorites.save(this, current);
        Haptics.play(this, Haptics.SUCCESS);
        rebuildDrawerMenu();
    }

    private void addCurrentPageToFavorites() {
        String url = currentUrl();
        if (url != null) {
            url = url.trim();
        }
        String initialUrl = url == null ? "" : url;
        String initialTitle = DrawerFavorites.cleanTitle(currentTitle(), initialUrl);
        Haptics.play(this, Haptics.SELECT);
        showAddFavoriteDialog(initialTitle, initialUrl);
    }

    private void showAddFavoriteDialog(final String initialTitle,
                                       final String initialUrl) {
        View content = getLayoutInflater().inflate(R.layout.dialog_add_favorite, null);
        final EditText titleInput = content.findViewById(R.id.favorite_add_title_input);
        final EditText urlInput = content.findViewById(R.id.favorite_add_url_input);
        titleInput.setText(initialTitle);
        titleInput.setSelection(titleInput.getText().length());
        urlInput.setText(initialUrl);
        urlInput.setSelection(urlInput.getText().length());
        final LimitlessDialog alert = new LimitlessDialog.Builder(this)
                .setTitle(R.string.favorite_add_title)
                .setView(content)
                .setPositiveButton(R.string.favorite_add_confirm, null)
                .setNegativeButton(R.string.favorite_cancel,
                        new DialogInterface.OnClickListener() {
                            @Override
                            public void onClick(DialogInterface d, int which) {
                                Haptics.play(MainActivity.this, Haptics.TAP);
                            }
                        })
                .create();
        alert.show();
        alert.getButton(LimitlessDialog.BUTTON_POSITIVE).setOnClickListener(
                new View.OnClickListener() {
                    @Override
                    public void onClick(View v) {
                        String title = titleInput.getText().toString().trim();
                        String url = urlInput.getText().toString().trim();
                        titleInput.setError(null);
                        urlInput.setError(null);
                        if (title.isEmpty()) {
                            Haptics.play(MainActivity.this, Haptics.ERROR);
                            titleInput.setError(
                                    getString(R.string.favorite_title_empty));
                            return;
                        }
                        if (!DrawerFavorites.isSupportedUrl(url)) {
                            Haptics.play(MainActivity.this, Haptics.ERROR);
                            urlInput.setError(
                                    getString(R.string.favorite_url_invalid));
                            return;
                        }
                        List<DrawerFavorites.Favorite> current =
                                DrawerFavorites.load(MainActivity.this);
                        if (DrawerFavorites.indexOfUrl(current, url) >= 0) {
                            Haptics.play(MainActivity.this, Haptics.ERROR);
                            urlInput.setError(
                                    getString(R.string.favorite_url_exists));
                            return;
                        }
                        current.add(new DrawerFavorites.Favorite(
                                DrawerFavorites.cleanTitle(title, url), url));
                        DrawerFavorites.save(MainActivity.this, current);
                        Haptics.play(MainActivity.this, Haptics.FAVORITE_ADD);
                        rebuildDrawerMenu();
                        Toast.makeText(MainActivity.this,
                                R.string.favorite_added, Toast.LENGTH_SHORT).show();
                        alert.dismiss();
                    }
                });
        titleInput.requestFocus();
        Window window = alert.getWindow();
        if (window != null) {
            window.setSoftInputMode(
                    WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE);
        }
    }

    private void openFavoriteUrl(DrawerFavorites.Favorite favorite) {
        if (favorite == null || !DrawerFavorites.isSupportedUrl(favorite.url)) {
            return;
        }
        if (favorite.offline) {
            openOfflineFavorite(favorite);
            return;
        }
        if (!handleUrl(webView, favorite.url, true)) {
            webView.loadUrl(favorite.url);
        }
    }

    private void openOfflineFavorite(DrawerFavorites.Favorite favorite) {
        if (webView == null) {
            return;
        }
        if (!OfflineStore.hasSnapshot(this, favorite.url)) {
            List<DrawerFavorites.Favorite> current = DrawerFavorites.load(this);
            int index = DrawerFavorites.indexOfUrl(current, favorite.url);
            if (index >= 0 && current.get(index).offline) {
                current.set(index, current.get(index).withOffline(false));
                DrawerFavorites.save(this, current);
                rebuildDrawerMenu();
            }
            Haptics.play(this, Haptics.ERROR);
            Toast.makeText(this, R.string.offline_cache_missing, Toast.LENGTH_SHORT).show();
            return;
        }
        activeOfflineOriginalUrl = favorite.url;
        offlinePageActive = true;
        Toast.makeText(this, R.string.offline_view_opened, Toast.LENGTH_SHORT).show();
        webView.loadUrl(OfflineStore.viewUrl(favorite.url));
    }

    // ---------------------------------------------------------------------
    // 离线缓存当前页面
    // ---------------------------------------------------------------------

    private void cacheCurrentPageOffline() {
        if (!splashGone || !AppSettings.isPrivacyAgreed(this) || webView == null) {
            return;
        }
        if (offlineCaptureRunning) {
            Toast.makeText(this, R.string.offline_cache_busy, Toast.LENGTH_SHORT).show();
            return;
        }
        String viewUrl = webView.getUrl();
        if (viewUrl == null || viewUrl.isEmpty() || viewUrl.startsWith("about:")) {
            Toast.makeText(this, R.string.offline_cache_unavailable, Toast.LENGTH_SHORT).show();
            return;
        }
        if (OfflineStore.isOfflineViewUrl(viewUrl) || offlinePageActive) {
            Toast.makeText(this, R.string.offline_cache_viewing, Toast.LENGTH_SHORT).show();
            return;
        }
        if (errorView.getVisibility() == View.VISIBLE || loadFailed) {
            Toast.makeText(this, R.string.offline_cache_unavailable, Toast.LENGTH_SHORT).show();
            return;
        }
        Uri uri = Uri.parse(viewUrl);
        String scheme = uri.getScheme();
        if (scheme == null || (!"http".equalsIgnoreCase(scheme)
                && !"https".equalsIgnoreCase(scheme)) || !isSiteHost(uri.getHost())) {
            Toast.makeText(this, R.string.offline_cache_unavailable, Toast.LENGTH_SHORT).show();
            return;
        }
        String url = viewUrl.trim();
        String title = DrawerFavorites.cleanTitle(currentTitle(), url);
        startOfflineCapture(url, title);
    }

    private void startOfflineCapture(final String url, final String title) {
        offlineCaptureRunning = true;
        offlineCaptureUrl = url;
        offlineCaptureTitle = title;
        final int token = ++offlineCaptureToken;

        View content = getLayoutInflater().inflate(R.layout.dialog_offline_cache, null);
        final LimitlessDialog dialog = new LimitlessDialog.Builder(this)
                .setTitle(R.string.offline_cache_title)
                .setView(content)
                .setNegativeButton(R.string.offline_cache_cancel,
                        new DialogInterface.OnClickListener() {
                            @Override
                            public void onClick(DialogInterface d, int which) {
                                Haptics.play(MainActivity.this, Haptics.TAP);
                                if (offlineCaptureRunning && token == offlineCaptureToken) {
                                    cancelOfflineCapture();
                                }
                            }
                        })
                .create();
        dialog.setCanceledOnTouchOutside(false);
        dialog.setOnCancelListener(new DialogInterface.OnCancelListener() {
            @Override
            public void onCancel(DialogInterface dialogInterface) {
                if (offlineCaptureRunning && token == offlineCaptureToken) {
                    cancelOfflineCapture();
                }
            }
        });
        dialog.show();
        offlineCaptureDialog = dialog;

        OfflineSnapshotBridge bridge = new OfflineSnapshotBridge(this, url,
                webView.getSettings().getUserAgentString(),
                new OfflineSnapshotBridge.Listener() {
                    @Override
                    public void onOfflineCaptureSucceeded() {
                        handleOfflineCaptureSucceeded(token, url, title);
                    }

                    @Override
                    public void onOfflineCaptureFailed(int code, int detail) {
                        handleOfflineCaptureFailed(token, code);
                    }
                });
        offlineBridge = bridge;
        if (offlineBridgeHost != null) {
            offlineBridgeHost.setActive(bridge);
        }
        offlineCaptureTimeout = new Runnable() {
            @Override
            public void run() {
                if (offlineCaptureRunning && token == offlineCaptureToken
                        && offlineBridge != null) {
                    offlineBridge.cancel(OfflineSnapshotBridge.CODE_TIMEOUT);
                }
            }
        };
        mainHandler.postDelayed(offlineCaptureTimeout, OFFLINE_CAPTURE_TIMEOUT_MS);
        webView.evaluateJavascript(OfflineSnapshotScript.build(this), null);
    }

    private void cancelOfflineCapture() {
        if (!offlineCaptureRunning) {
            return;
        }
        OfflineSnapshotBridge bridge = offlineBridge;
        cleanupOfflineCaptureUi();
        if (bridge != null) {
            bridge.cancel(OfflineSnapshotBridge.CODE_CANCELLED);
        }
    }

    private void cleanupOfflineCaptureUi() {
        if (offlineCaptureTimeout != null) {
            mainHandler.removeCallbacks(offlineCaptureTimeout);
            offlineCaptureTimeout = null;
        }
        if (offlineCaptureDialog != null) {
            LimitlessDialog dialog = offlineCaptureDialog;
            offlineCaptureDialog = null;
            dialog.setOnCancelListener(null);
            if (dialog.isShowing()) {
                dialog.dismiss();
            }
        }
        if (offlineBridgeHost != null) {
            offlineBridgeHost.setActive(null);
        }
        offlineBridge = null;
        offlineCaptureRunning = false;
        offlineCaptureToken++;
        offlineCaptureUrl = "";
        offlineCaptureTitle = "";
    }

    private void handleOfflineCaptureSucceeded(int token, String url, String title) {
        if (!offlineCaptureRunning || token != offlineCaptureToken) {
            return;
        }
        cleanupOfflineCaptureUi();
        List<DrawerFavorites.Favorite> current = DrawerFavorites.load(this);
        int index = DrawerFavorites.indexOfUrl(current, url);
        boolean updatedOffline = false;
        if (index >= 0) {
            DrawerFavorites.Favorite existing = current.get(index);
            updatedOffline = existing.offline;
            current.set(index, existing.withOffline(true));
        } else {
            current.add(new DrawerFavorites.Favorite(
                    DrawerFavorites.cleanTitle(title, url), url, true));
        }
        DrawerFavorites.save(this, current);
        Haptics.play(this, Haptics.SUCCESS);
        rebuildDrawerMenu();
        Toast.makeText(this, updatedOffline
                ? R.string.offline_cache_updated : R.string.offline_cache_saved,
                Toast.LENGTH_SHORT).show();
    }

    private void handleOfflineCaptureFailed(int token, int code) {
        if (!offlineCaptureRunning || token != offlineCaptureToken) {
            return;
        }
        cleanupOfflineCaptureUi();
        if (code == OfflineSnapshotBridge.CODE_CANCELLED) {
            return;
        }
        Haptics.play(this, Haptics.ERROR);
        int messageRes;
        if (code == OfflineSnapshotBridge.CODE_INCOMPLETE) {
            messageRes = R.string.offline_cache_incomplete;
        } else if (code == OfflineSnapshotBridge.CODE_TOO_LARGE) {
            messageRes = R.string.offline_cache_too_large;
        } else if (code == OfflineSnapshotBridge.CODE_RENDER) {
            messageRes = R.string.offline_cache_render;
        } else if (code == OfflineSnapshotBridge.CODE_TIMEOUT) {
            messageRes = R.string.offline_cache_timeout;
        } else {
            messageRes = R.string.offline_cache_failed;
        }
        Toast.makeText(this, messageRes, Toast.LENGTH_SHORT).show();
    }

    private String resolveOfflineOriginalUrl(String viewUrl) {
        String id = OfflineStore.idFromViewUrl(viewUrl);
        if (id == null) {
            return null;
        }
        if (activeOfflineOriginalUrl != null
                && id.equals(OfflineStore.snapshotId(activeOfflineOriginalUrl))) {
            return activeOfflineOriginalUrl;
        }
        List<DrawerFavorites.Favorite> current = DrawerFavorites.load(this);
        for (int i = 0; i < current.size(); i++) {
            DrawerFavorites.Favorite favorite = current.get(i);
            if (favorite.offline && id.equals(OfflineStore.snapshotId(favorite.url))) {
                return favorite.url;
            }
        }
        return null;
    }

    private void registerDrawerLogoClick() {
        long now = SystemClock.uptimeMillis();
        if (drawerLogoLastClickAt == 0L
                || now - drawerLogoLastClickAt > LOGO_EASTER_EGG_WINDOW_MS) {
            drawerLogoClickCount = 0;
        }
        drawerLogoLastClickAt = now;
        drawerLogoClickCount++;
        if (drawerLogoClickCount >= LOGO_EASTER_EGG_TAPS) {
            drawerLogoClickCount = 0;
            drawerLogoLastClickAt = 0L;
            startDrawerLogoSpin();
        } else {
            Haptics.play(this, Haptics.LOGO_TAP);
        }
    }

    private void startDrawerLogoSpin() {
        if (drawerLogoSpinAnimator != null) {
            return;
        }
        ObjectAnimator animator = ObjectAnimator.ofFloat(drawerLogo, View.ROTATION, 0f, 360f);
        animator.setDuration(LOGO_SPIN_DURATION_MS);
        animator.setInterpolator(new LinearInterpolator());
        animator.setRepeatCount(ValueAnimator.INFINITE);
        animator.start();
        drawerLogoSpinAnimator = animator;
        Haptics.play(this, Haptics.LOGO_SPIN);
    }

    private void resetDrawerLogoSpin() {
        if (drawerLogoSpinAnimator != null) {
            drawerLogoSpinAnimator.cancel();
            drawerLogoSpinAnimator = null;
        }
        drawerLogo.setRotation(0f);
        drawerLogoClickCount = 0;
        drawerLogoLastClickAt = 0L;
    }

    private void applyAppearance() {
        rebuildDrawerMenu();
        int color = AppSettings.getMenuColor(this);
        int opacity = AppSettings.getMenuOpacity(this);
        drawerTint.setColor(color);
        drawerTint.setOpacity(opacity / 100f);
        menuButton.setVisibilityMode(AppSettings.getBallVisibility(this));
        updateDrawerTone(AppSettings.isDarkColor(color));
    }

    private void updateDrawerTone(boolean dark) {
        int contentColor = dark ? 0xFFF7F7F7 : 0xFF1E1E1E;
        int dividerColor = dark ? 0x33FFFFFF : 0x1F1E1E1E;
        if (dark) {
            drawerLogo.setColorFilter(contentColor);
        } else {
            drawerLogo.clearColorFilter();
        }
        drawerHeaderDivider.setBackgroundColor(dividerColor);
        if (favoritesSeparator != null) {
            favoritesSeparator.setBackgroundColor(dividerColor);
        }
        for (DrawerRow row : drawerRows) {
            row.title.setTextColor(contentColor);
            row.icon.setColorFilter(contentColor);
            row.chevron.setColorFilter(contentColor);
            row.divider.setBackgroundColor(dividerColor);
        }
    }

    private int computeDrawerWidth(int widthPercent) {
        int rootWidth = root.getWidth();
        if (rootWidth <= 0) {
            rootWidth = getResources().getDisplayMetrics().widthPixels;
        }
        int desired = Math.round(rootWidth * widthPercent / 100f);
        int maxWidth = dp(400f);
        int minWidth = dp(220f);
        return Math.max(minWidth, Math.min(desired, Math.min(maxWidth, rootWidth - dp(36f))));
    }

    private void openDrawer() {
        if (!splashGone || !AppSettings.isPrivacyAgreed(this)
                || drawerOpen || drawerOpening || drawerClosing) {
            return;
        }
        drawerOpening = true;
        final int token = ++drawerToken;

        menuButton.setMenuOpen(true, true);

        int widthPercent = AppSettings.getMenuWidthPercent(this);
        int blurDp = AppSettings.getMenuBlurDp(this);
        int opacity = AppSettings.getMenuOpacity(this);
        drawerPanelWidth = computeDrawerWidth(widthPercent);
        drawerBlurPx = Math.round(blurDp * getResources().getDisplayMetrics().density);
        boolean blurEnabled = blurDp > 0 && opacity < 100;
        drawerTint.setColor(AppSettings.getMenuColor(this));
        drawerTint.setOpacity(opacity / 100f);

        clearBackdropBitmap();

        if (!blurEnabled) {
            showDrawer(token, null);
        } else {
            // 在每个 Android 版本上都自行截取真实快照并模糊。
            // 这样磨砂层会被裁剪到抽屉范围，玻璃层绝不会看起来像
            // 悬浮在面板内的小卡片，而 RenderEffect 不会模糊的
            // 页面内容（尤其是网页自带的白色卡片）也不会显示为生硬的内边框。
            root.postDelayed(new Runnable() {
                @Override
                public void run() {
                    if (token == drawerToken) {
                        captureBackdrop(token);
                    }
                }
            }, 32L);
        }
    }

    private void captureBackdrop(final int token) {
        if (token != drawerToken || isFinishing() || isDestroyed()
                || root.getWidth() <= 0 || root.getHeight() <= 0) {
            cancelPendingOpen(token);
            return;
        }
        int[] location = new int[2];
        root.getLocationInWindow(location);
        int width = root.getWidth();
        int height = root.getHeight();
        Rect source = new Rect(location[0], location[1],
                location[0] + width, location[1] + height);
        final Bitmap bitmap;
        try {
            bitmap = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888);
        } catch (OutOfMemoryError e) {
            showDrawer(token, null);
            return;
        }
        try {
            PixelCopy.request(getWindow(), source, bitmap, new PixelCopy.OnPixelCopyFinishedListener() {
                @Override
                public void onPixelCopyFinished(int copyResult) {
                    if (isFinishing() || isDestroyed() || token != drawerToken) {
                        bitmap.recycle();
                        return;
                    }
                    if (copyResult == PixelCopy.SUCCESS) {
                        showDrawer(token, bitmap);
                    } else {
                        bitmap.recycle();
                        showDrawer(token, null);
                    }
                }
            }, mainHandler);
        } catch (Exception e) {
            bitmap.recycle();
            showDrawer(token, null);
        }
    }

    private void cancelPendingOpen(int token) {
        if (drawerOpening && token == drawerToken) {
            drawerOpening = false;
            drawerToken++;
            menuButton.setMenuOpen(false, true);
        }
    }

    private void showDrawer(final int token, Bitmap snapshot) {
        if (token != drawerToken || isFinishing() || isDestroyed()) {
            if (snapshot != null && !snapshot.isRecycled()) {
                snapshot.recycle();
            }
            return;
        }
        drawerOpening = false;
        if (drawerOpen || drawerClosing) {
            if (snapshot != null && !snapshot.isRecycled()) {
                snapshot.recycle();
            }
            return;
        }

        int panelWidth = Math.max(1, drawerPanelWidth);
        FrameLayout.LayoutParams containerParams =
                (FrameLayout.LayoutParams) drawerContainer.getLayoutParams();
        containerParams.width = panelWidth;
        containerParams.height = ViewGroup.LayoutParams.MATCH_PARENT;
        drawerContainer.setLayoutParams(containerParams);

        boolean useBackdrop = snapshot != null
                && drawerBlurPx > 0 && AppSettings.getMenuOpacity(this) < 100;
        clearBackdropBitmap();
        if (useBackdrop) {
            // 对快照模糊一次，并将其保存在滑动面板之外的固定图层中。
            // 将绘制裁剪到面板边界，使磨砂区域与抽屉大小完全一致。
            BlurUtils.Result result = BlurUtils.blur(snapshot, drawerBlurPx);
            backdropSnapshotBitmap = result.bitmap;
            drawerBackdrop.setSnapshot(result.bitmap,
                    Math.max(1, result.targetWidth), Math.max(1, result.targetHeight));
            drawerBackdrop.setClipBounds(new Rect(0, 0, 0,
                    Math.max(1, root.getHeight())));
            drawerBackdrop.setAlpha(1f);
            drawerBackdrop.setVisibility(View.VISIBLE);
        } else if (snapshot != null && !snapshot.isRecycled()) {
            snapshot.recycle();
        }

        drawerTint.setColor(AppSettings.getMenuColor(this));
        drawerTint.setOpacity(AppSettings.getMenuOpacity(this) / 100f);

        drawerContainer.setTranslationX(-panelWidth);
        drawerScrim.setAlpha(0f);
        drawerLayer.setVisibility(View.VISIBLE);
        drawerOpen = true;
        applyBarTint();

        drawerContainer.animate()
                .translationX(0f)
                .setDuration(250L)
                .setInterpolator(new DecelerateInterpolator(1.6f))
                .setUpdateListener(new android.animation.ValueAnimator.AnimatorUpdateListener() {
                    @Override
                    public void onAnimationUpdate(android.animation.ValueAnimator animation) {
                        syncBackdropClipToDrawer();
                    }
                })
                .withEndAction(new Runnable() {
                    @Override
                    public void run() {
                        if (drawerBackdrop.getVisibility() == View.VISIBLE) {
                            drawerBackdrop.setClipBounds(new Rect(0, 0, panelWidth,
                                    Math.max(1, root.getHeight())));
                        }
                    }
                })
                .start();
        drawerScrim.animate()
                .alpha(1f)
                .setDuration(210L)
                .start();
    }

    private void closeDrawer(final Runnable after) {
        cancelFavoriteInteraction();
        if (drawerClosing) {
            return;
        }
        if (drawerOpening) {
            drawerOpening = false;
            drawerToken++;
            menuButton.setMenuOpen(false, true);
            if (after != null) {
                mainHandler.post(after);
            }
            return;
        }
        if (!drawerOpen) {
            if (after != null) {
                after.run();
            }
            return;
        }

        drawerClosing = true;
        drawerOpen = false;
        int width = drawerContainer.getWidth() > 0
                ? drawerContainer.getWidth() : drawerPanelWidth;
        drawerScrim.animate()
                .alpha(0f)
                .setDuration(190L)
                .start();
        if (drawerBackdrop.getVisibility() == View.VISIBLE) {
            drawerBackdrop.animate()
                    .alpha(0f)
                    .setDuration(190L)
                    .start();
        }
        drawerContainer.animate()
                .translationX(-Math.max(1, width))
                .setDuration(220L)
                .setInterpolator(new AccelerateInterpolator(1.2f))
                .setUpdateListener(new android.animation.ValueAnimator.AnimatorUpdateListener() {
                    @Override
                    public void onAnimationUpdate(android.animation.ValueAnimator animation) {
                        syncBackdropClipToDrawer();
                    }
                })
                .withEndAction(new Runnable() {
                    @Override
                    public void run() {
                        finishCloseDrawer(after);
                    }
                })
                .start();
    }

    private void finishCloseDrawer(Runnable after) {
        if (!drawerClosing) {
            return;
        }
        drawerClosing = false;
        drawerOpen = false;
        drawerLayer.setVisibility(View.GONE);
        drawerScrim.setAlpha(0f);
        drawerContainer.setTranslationX(0f);
        resetDrawerLogoSpin();
        clearBackdropBitmap();
        menuButton.setMenuOpen(false, true);
        if (!isFinishing() && !isDestroyed()) {
            applyBarTint();
        }
        if (after != null) {
            after.run();
        }
    }

    private void clearBackdropBitmap() {
        drawerBackdrop.animate().cancel();
        drawerBackdrop.setClipBounds(null);
        drawerBackdrop.clearSnapshot();
        if (backdropSnapshotBitmap != null) {
            if (!backdropSnapshotBitmap.isRecycled()) {
                backdropSnapshotBitmap.recycle();
            }
            backdropSnapshotBitmap = null;
        }
        drawerBackdrop.setAlpha(1f);
        drawerBackdrop.setVisibility(View.INVISIBLE);
    }

    /**
     * 让模糊图层始终恰好位于滑动面板下方：其右边缘跟随抽屉的右边缘，
     * 因此在抽屉打开或关闭期间，绝不会在抽屉外侧露出任何一条模糊页面。
     */
    private void syncBackdropClipToDrawer() {
        if (drawerBackdrop.getVisibility() != View.VISIBLE) {
            return;
        }
        int right = Math.round(drawerPanelWidth + drawerContainer.getTranslationX());
        right = Math.max(0, Math.min(drawerPanelWidth, right));
        drawerBackdrop.setClipBounds(new Rect(0, 0, right,
                Math.max(1, root.getHeight())));
    }

    private void closeDrawerImmediately() {
        cancelFavoriteInteraction();
        drawerToken++;
        drawerOpening = false;
        drawerClosing = false;
        drawerOpen = false;
        drawerContainer.animate().cancel();
        drawerScrim.animate().cancel();
        drawerLayer.setVisibility(View.GONE);
        drawerScrim.setAlpha(0f);
        drawerContainer.setTranslationX(0f);
        resetDrawerLogoSpin();
        clearBackdropBitmap();
        if (!isFinishing() && !isDestroyed()) {
            applyBarTint();
        }
    }

    private void startSettings() {
        Intent intent = new Intent(this, SettingsActivity.class);
        startActivity(intent);
        overridePendingTransition(android.R.anim.fade_in, android.R.anim.fade_out);
    }

    private void openPrivacyPage() {
        PrivacyActivity.start(this, PrivacyActivity.DOCUMENT_PRIVACY);
        overridePendingTransition(android.R.anim.fade_in, android.R.anim.fade_out);
    }

    private void openUserAgreementPage() {
        PrivacyActivity.start(this, PrivacyActivity.DOCUMENT_USER_AGREEMENT);
        overridePendingTransition(android.R.anim.fade_in, android.R.anim.fade_out);
    }

    // ---------------------------------------------------------------------
    // 隐私协议
    // ---------------------------------------------------------------------

    private void schedulePrivacyPrompt(boolean waitForIntro) {
        privacyPromptRunnable = new Runnable() {
            @Override
            public void run() {
                privacyPromptRunnable = null;
                if (!isFinishing() && !isDestroyed()
                        && !AppSettings.isPrivacyAgreed(MainActivity.this)) {
                    showPrivacyDialog();
                }
            }
        };
        if (waitForIntro && splashView != null) {
            splashView.whenIntroComplete(privacyPromptRunnable);
        } else {
            // 与旧的 postDelayed(..., 0) 一致：对话框在首次布局之后、
            // 下一轮主循环中显示。
            mainHandler.post(privacyPromptRunnable);
        }
    }

    private void showPrivacyDialog() {
        if (isFinishing() || isDestroyed()
                || (privacyDialog != null && privacyDialog.isShowing())) {
            return;
        }
        final Dialog dialog = new Dialog(this);
        dialog.requestWindowFeature(Window.FEATURE_NO_TITLE);
        dialog.setContentView(R.layout.dialog_privacy);
        dialog.setCancelable(false);
        dialog.setCanceledOnTouchOutside(false);
        privacyDialog = dialog;

        TextView userAgreementLink = dialog.findViewById(R.id.user_agreement_link);
        userAgreementLink.setPaintFlags(userAgreementLink.getPaintFlags()
                | Paint.UNDERLINE_TEXT_FLAG);
        userAgreementLink.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(MainActivity.this, Haptics.LINK);
                openUserAgreementPage();
            }
        });
        TextView link = dialog.findViewById(R.id.privacy_link);
        link.setPaintFlags(link.getPaintFlags() | Paint.UNDERLINE_TEXT_FLAG);
        link.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(MainActivity.this, Haptics.LINK);
                openPrivacyPage();
            }
        });

        dialog.findViewById(R.id.privacy_disagree).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(MainActivity.this, Haptics.TAP);
                dialog.dismiss();
                privacyDialog = null;
                finishAndRemoveTask();
            }
        });
        dialog.findViewById(R.id.privacy_agree).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(MainActivity.this, Haptics.SUCCESS);
                AppSettings.setPrivacyAgreed(MainActivity.this, true);
                dialog.dismiss();
                privacyDialog = null;
                loadInitialPage();
            }
        });

        dialog.show();
        Window window = dialog.getWindow();
        if (window != null) {
            window.setBackgroundDrawable(new ColorDrawable(Color.TRANSPARENT));
            window.addFlags(WindowManager.LayoutParams.FLAG_DIM_BEHIND);
            window.setDimAmount(0.42f);
            DisplayMetrics metrics = getResources().getDisplayMetrics();
            window.setLayout(Math.round(metrics.widthPixels * 0.92f),
                    ViewGroup.LayoutParams.WRAP_CONTENT);
        }
    }

    // ---------------------------------------------------------------------
    // WebView 配置
    // ---------------------------------------------------------------------

    private void configureWebView() {
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setDatabaseEnabled(true);
        settings.setLoadWithOverviewMode(true);
        settings.setUseWideViewPort(true);
        settings.setSupportZoom(true);
        settings.setBuiltInZoomControls(true);
        settings.setDisplayZoomControls(false);
        settings.setJavaScriptCanOpenWindowsAutomatically(true);
        settings.setSupportMultipleWindows(true);
        settings.setMediaPlaybackRequiresUserGesture(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(true);
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);

        if (Build.VERSION.SDK_INT >= 33) {
            settings.setAlgorithmicDarkeningAllowed(false);
        } else if (Build.VERSION.SDK_INT >= 29) {
            settings.setForceDark(WebSettings.FORCE_DARK_OFF);
        }

        CookieManager cookies = CookieManager.getInstance();
        cookies.setAcceptCookie(true);
        cookies.setAcceptThirdPartyCookies(webView, true);

        webView.setBackgroundColor(Color.WHITE);
        webView.setOverScrollMode(View.OVER_SCROLL_NEVER);
        webView.setSaveEnabled(false);
        WebHaptics.attach(webView, this);
        webView.setOnVerticalScrollListener(new ScrollAwareWebView.OnVerticalScrollListener() {
            @Override
            public void onVerticalScroll(int deltaY, int scrollY) {
                onPageScrolled(deltaY, scrollY);
            }
        });
        webView.setOnHorizontalSwipeListener(this);

        if (Build.VERSION.SDK_INT >= 26) {
            webView.setWebViewClient(new LimitlessClientApi26());
        } else {
            webView.setWebViewClient(new LimitlessClient());
        }
        webView.setWebChromeClient(new LimitlessChrome());
        // addJavascriptInterface 只对之后加载的页面生效；必须在页面加载前注册持久桥，
        // 每次离线捕获只切换 active 桥的状态，不能给已加载页面临时注入。
        offlineBridgeHost = new OfflineBridgeHost();
        webView.addJavascriptInterface(offlineBridgeHost, OfflineSnapshotBridge.JS_NAME);
        webView.setDownloadListener(new DownloadListener() {
            @Override
            public void onDownloadStart(String url, String userAgent, String contentDisposition,
                                        String mimetype, long contentLength) {
                Uri uri = Uri.parse(url);
                String scheme = uri.getScheme();
                if ("http".equalsIgnoreCase(scheme) || "https".equalsIgnoreCase(scheme)) {
                    Toast.makeText(MainActivity.this, R.string.download_in_browser,
                            Toast.LENGTH_SHORT).show();
                    openExternal(url);
                } else {
                    Toast.makeText(MainActivity.this, R.string.download_unsupported,
                            Toast.LENGTH_SHORT).show();
                }
            }
        });
    }

    // ---------------------------------------------------------------------
    // 窗口与通用操作
    // ---------------------------------------------------------------------

    private void applyBarTint() {
        Window window = getWindow();
        boolean drawerVisible = drawerLayer != null
                && drawerLayer.getVisibility() == View.VISIBLE;
        // 深色抽屉需要浅色图标，但抽屉只覆盖大部分栏宽；半透明遮罩
        // 让图标在未覆盖的页面条带上也保持可读。浅色背景保持透明栏。
        boolean darkDrawer = drawerVisible
                && AppSettings.isDarkColor(AppSettings.getMenuColor(this));
        int barColor = darkDrawer ? DRAWER_BAR_SCRIM : Color.TRANSPARENT;
        window.setStatusBarColor(barColor);
        window.setNavigationBarColor(barColor);
        boolean darkIcons = !darkDrawer;
        if (Build.VERSION.SDK_INT >= 30) {
            BarTintApi30.setSystemBarsAppearance(window, darkIcons);
        }
        int flags = window.getDecorView().getSystemUiVisibility();
        int lightMask = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR
                | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
        if (darkIcons) {
            flags |= lightMask;
        } else {
            flags &= ~lightMask;
        }
        window.getDecorView().setSystemUiVisibility(flags);
    }

    /** API 30+ 系统栏图标深浅色；WindowInsetsController 类型隔离在嵌套类中。 */
    private static final class BarTintApi30 {
        static void setSystemBarsAppearance(Window window, boolean darkIcons) {
            WindowInsetsController controller = window.getInsetsController();
            if (controller != null) {
                int mask = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS
                        | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
                controller.setSystemBarsAppearance(darkIcons ? mask : 0, mask);
            }
        }
    }

    private String currentUrl() {
        if (errorView.getVisibility() == View.VISIBLE && failedUrl != null && !failedUrl.isEmpty()) {
            if (OfflineStore.isOfflineViewUrl(failedUrl)) {
                String original = resolveOfflineOriginalUrl(failedUrl);
                if (original != null) {
                    return original;
                }
            }
            return failedUrl;
        }
        String url = webView.getUrl();
        if (url != null && OfflineStore.isOfflineViewUrl(url)) {
            String original = resolveOfflineOriginalUrl(url);
            if (original != null) {
                return original;
            }
        }
        if (url != null && !url.isEmpty() && !url.startsWith("about:")) {
            return url;
        }
        return lastUrl != null && !lastUrl.isEmpty() ? lastUrl : getString(R.string.app_url);
    }

    private String currentTitle() {
        String title = webView.getTitle();
        return title != null && !title.isEmpty() ? title : getString(R.string.app_name);
    }

    private void shareCurrentPage() {
        String url = currentUrl();
        Intent send = new Intent(Intent.ACTION_SEND);
        send.setType("text/plain");
        send.putExtra(Intent.EXTRA_SUBJECT, currentTitle());
        send.putExtra(Intent.EXTRA_TEXT, currentTitle() + "\n" + url);
        try {
            startActivity(Intent.createChooser(send, getString(R.string.share_chooser)));
        } catch (Exception e) {
            Toast.makeText(this, R.string.share_unavailable, Toast.LENGTH_SHORT).show();
        }
    }

    private void copyCurrentUrl() {
        ClipboardManager clipboard = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
        if (clipboard == null) {
            return;
        }
        clipboard.setPrimaryClip(ClipData.newPlainText(getString(R.string.app_name), currentUrl()));
        if (Build.VERSION.SDK_INT < 33) {
            Toast.makeText(this, R.string.copied, Toast.LENGTH_SHORT).show();
        }
    }

    private void openExternal(String url) {
        if (url == null || url.isEmpty()) {
            return;
        }
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
        } catch (Exception e) {
            Toast.makeText(this, R.string.no_app_for_link, Toast.LENGTH_SHORT).show();
        }
    }

    private void showErrorView(String title, String message) {
        Haptics.play(this, Haptics.ERROR);
        hideProgress();
        failedUrl = failedUrl != null ? failedUrl : lastUrl;
        errorTitleView.setText(title);
        errorMessageView.setText(message);
        errorView.setVisibility(View.VISIBLE);
        applyBarTint();
        scheduleSplashDismiss();
    }

    private void hideErrorView() {
        if (errorView.getVisibility() != View.GONE) {
            errorView.setVisibility(View.GONE);
        }
        applyBarTint();
    }

    private void retryLoad() {
        String url = failedUrl;
        if (url == null || url.isEmpty()) {
            url = getString(R.string.app_url);
        }
        hideErrorView();
        loadFailed = false;
        if (splashGone) {
            showProgress(true);
        }
        webView.loadUrl(url);
    }

    private void showProgress(boolean reset) {
        if (reset) {
            progressBar.setProgress(0);
        }
        progressBar.setVisibility(View.VISIBLE);
    }

    private void hideProgress() {
        progressBar.setVisibility(View.GONE);
    }

    private void scheduleSplashDismiss() {
        if (splashGone || splashDismissScheduled || splashView == null) {
            return;
        }
        splashDismissScheduled = true;
        // Activity 可能在开屏动画中途暂停，页面理论上也可能提前加载完成。
        // SplashView 会等到实际播放头完成开屏后再淡出，因此动画永远不会被截断，
        // 暂停后也不会向前跳过；在正常的串行流程中，开屏（以及加载态）
        // 已经结束，所以现在就开始淡出。
        splashView.dismiss(new Runnable() {
            @Override
            public void run() {
                if (isFinishing() || isDestroyed()) {
                    return;
                }
                splashGone = true;
                menuButton.setActive(true);
                applyBarTint();
            }
        });
    }

    private void routePopupUrl(String url, boolean hasGesture) {
        if (url == null) {
            return;
        }
        if (OfflineStore.isOfflineViewUrl(url)) {
            webView.loadUrl(url);
            return;
        }
        if (offlinePageActive) {
            Toast.makeText(this, R.string.offline_link_blocked, Toast.LENGTH_SHORT).show();
            return;
        }
        Uri uri = Uri.parse(url);
        String scheme = uri.getScheme();
        if (scheme == null) {
            return;
        }
        scheme = scheme.toLowerCase(Locale.ROOT);
        if (("http".equals(scheme) || "https".equals(scheme)) && isSiteHost(uri.getHost())) {
            String target = url;
            if ("http".equals(scheme)) {
                target = uri.buildUpon().scheme("https").build().toString();
            }
            webView.loadUrl(target);
        } else {
            handleUrl(webView, url, hasGesture);
        }
    }

    private boolean handleUrl(WebView view, String url, boolean hasGesture) {
        Uri uri = Uri.parse(url);
        String scheme = uri.getScheme();
        if (scheme == null) {
            return false;
        }
        scheme = scheme.toLowerCase(Locale.ROOT);

        if ("http".equals(scheme) || "https".equals(scheme)) {
            String siteUrl = normalizeSiteUrl(url);
            if (siteUrl != null) {
                if (!siteUrl.equals(url)) {
                    view.loadUrl(siteUrl);
                    return true;
                }
                return false;
            }
            openExternal(url);
            return true;
        }

        if ("about".equals(scheme) || "javascript".equals(scheme)
                || "data".equals(scheme) || "blob".equals(scheme)) {
            return false;
        }
        if ("file".equals(scheme) || "content".equals(scheme)) {
            return true;
        }
        if (hasGesture) {
            openExternal(url);
        }
        return true;
    }

    static String normalizeSiteUrl(String url) {
        if (url == null || url.isEmpty()) {
            return null;
        }
        Uri uri = Uri.parse(url);
        String scheme = uri.getScheme();
        if (scheme == null) {
            return null;
        }
        scheme = scheme.toLowerCase(Locale.ROOT);
        if (!"http".equals(scheme) && !"https".equals(scheme)) {
            return null;
        }
        if (!isSiteHost(uri.getHost())) {
            return null;
        }
        if ("http".equals(scheme)) {
            return uri.buildUpon().scheme("https").build().toString();
        }
        return url;
    }

    static boolean isSiteHost(String host) {
        if (host == null) {
            return false;
        }
        host = host.toLowerCase(Locale.ROOT);
        return host.equals("limitless.net.cn") || host.endsWith(".limitless.net.cn");
    }

    static void openUrlInApp(Activity activity, String url) {
        if (activity == null || url == null || url.isEmpty()) {
            return;
        }
        Intent intent = new Intent(activity, MainActivity.class);
        intent.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        intent.putExtra(EXTRA_OPEN_URL, url);
        activity.startActivity(intent);
    }

    private static String takeOpenUrl(Intent intent) {
        if (intent == null) {
            return null;
        }
        String url = intent.getStringExtra(EXTRA_OPEN_URL);
        if (url != null) {
            intent.removeExtra(EXTRA_OPEN_URL);
        }
        return normalizeSiteUrl(url);
    }

    private int dp(float value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    // ---------------------------------------------------------------------
    // Activity 生命周期
    // ---------------------------------------------------------------------

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        outState.putString(STATE_URL, lastUrl);
        super.onSaveInstanceState(outState);
    }

    @Override
    protected void onResume() {
        Haptics.setAnchor(getWindow().getDecorView());
        UpdateManager.resumePendingInstall(this);
        if (webView != null) {
            webView.onResume();
        }
        if (splashView != null) {
            // 开屏播放头随 Activity 一起暂停，并在此处恢复，
            // 因此应用退到后台后返回时绝不会跳过动画。
            splashView.onHostResume();
        }
        applyAppearance();
        applyBarTint();
        super.onResume();
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        String target = takeOpenUrl(intent);
        if (target == null) {
            return;
        }
        lastUrl = target;
        failedUrl = null;
        loadFailed = false;
        hideErrorView();
        boolean hadDrawer = drawerOpen || drawerOpening || drawerClosing;
        closeDrawerImmediately();
        if (hadDrawer) {
            menuButton.setMenuOpen(false, true);
        }
        if (!AppSettings.isPrivacyAgreed(this) || !pageLoadStarted) {
            // 尚未同意协议或首屏尚未开始加载：lastUrl 已更新，等同意/开屏结束后的
            // 串行加载直接打开目标页面；同意前绝不发起网络请求。
            return;
        }
        if (webView != null) {
            webView.loadUrl(target);
        }
    }

    @Override
    protected void onPause() {
        if (webView != null) {
            webView.onPause();
        }
        if (splashView != null) {
            splashView.onHostPause();
        }
        cancelOfflineCapture();
        cancelFavoriteInteraction();
        hideSwipeHint(true);
        super.onPause();
    }

    @Override
    public void onConfigurationChanged(Configuration newConfig) {
        super.onConfigurationChanged(newConfig);
        boolean hadDrawer = drawerOpen || drawerOpening || drawerClosing;
        closeDrawerImmediately();
        if (hadDrawer) {
            menuButton.setMenuOpen(false, true);
        }
        if (privacyDialog != null && privacyDialog.isShowing()) {
            Window window = privacyDialog.getWindow();
            if (window != null) {
                DisplayMetrics metrics = getResources().getDisplayMetrics();
                window.setLayout(Math.round(metrics.widthPixels * 0.92f),
                        ViewGroup.LayoutParams.WRAP_CONTENT);
            }
        }
        applyPageInsets();
    }

    @Override
    public void onBackPressed() {
        if (drawerOpen || drawerOpening || drawerClosing) {
            Haptics.play(this, Haptics.DRAWER_CLOSE);
            closeDrawer(null);
            return;
        }
        if (privacyDialog != null && privacyDialog.isShowing()) {
            return;
        }
        if (webView != null && webView.canGoBack()) {
            Haptics.play(this, Haptics.NAV_BACK);
            webView.goBack();
            return;
        }
        long now = SystemClock.uptimeMillis();
        if (now - lastBackPressedAt <= 2000L) {
            Haptics.play(this, Haptics.EXIT);
            finish();
        } else {
            lastBackPressedAt = now;
            Haptics.play(this, Haptics.TAP);
            Toast.makeText(this, R.string.exit_hint, Toast.LENGTH_SHORT).show();
        }
    }

    @Override
    protected void onDestroy() {
        cancelOfflineCapture();
        if (privacyPromptRunnable != null) {
            mainHandler.removeCallbacks(privacyPromptRunnable);
            privacyPromptRunnable = null;
        }
        mainHandler.removeCallbacksAndMessages(null);
        if (splashView != null) {
            // 丢弃视图中仍在排队的延迟淡出/开屏回调。
            splashView.release();
        }
        if (privacyDialog != null) {
            if (privacyDialog.isShowing()) {
                privacyDialog.dismiss();
            }
            privacyDialog = null;
        }
        closeDrawerImmediately();
        if (pendingFileChooser != null) {
            pendingFileChooser.onReceiveValue(null);
            pendingFileChooser = null;
        }
        if (webView != null) {
            webView.stopLoading();
            webView.setWebChromeClient(null);
            webView.setWebViewClient(new WebViewClient());
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == REQUEST_FILE_CHOOSER) {
            if (pendingFileChooser != null) {
                Uri[] result = WebChromeClient.FileChooserParams.parseResult(resultCode, data);
                pendingFileChooser.onReceiveValue(result);
                pendingFileChooser = null;
            }
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    // ---------------------------------------------------------------------
    // WebView 客户端
    // ---------------------------------------------------------------------

    private class LimitlessClient extends WebViewClient {

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            if (request == null || request.getUrl() == null) {
                return null;
            }
            String requestUrl = request.getUrl().toString();
            if (OfflineStore.isOfflineViewUrl(requestUrl)) {
                String id = OfflineStore.idFromViewUrl(requestUrl);
                File file = id == null ? null : OfflineStore.snapshotFileForId(MainActivity.this, id);
                if (file != null && file.isFile() && file.length() > 0L) {
                    try {
                        Map<String, String> headers = new HashMap<>();
                        headers.put("Cache-Control", "no-store");
                        headers.put("Content-Type", "text/html; charset=utf-8");
                        return new WebResourceResponse("text/html", "utf-8", 200, "OK",
                                headers, new FileInputStream(file));
                    } catch (Exception e) {
                        Log.w(TAG, "offline snapshot open failed", e);
                    }
                }
                return null;
            }
            if (offlinePageActive && !request.isForMainFrame()) {
                // 离线快照理应完全自包含；残留外链请求直接在本机拒绝，避免联网。
                try {
                    Map<String, String> headers = new HashMap<>();
                    headers.put("Cache-Control", "no-store");
                    return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found",
                            headers, new ByteArrayInputStream(new byte[0]));
                } catch (Exception e) {
                    return null;
                }
            }
            return null;
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            if (request == null || request.getUrl() == null) {
                return false;
            }
            if (!request.isForMainFrame()) {
                return false;
            }
            String target = request.getUrl().toString();
            if (OfflineStore.isOfflineViewUrl(target)) {
                return false;
            }
            String current = view.getUrl();
            if (OfflineStore.isOfflineViewUrl(current) || offlinePageActive) {
                Toast.makeText(MainActivity.this, R.string.offline_link_blocked,
                        Toast.LENGTH_SHORT).show();
                return true;
            }
            return handleUrl(view, target, request.hasGesture());
        }

        @Override
        public void onPageStarted(WebView view, String url, Bitmap favicon) {
            boolean offlineView = OfflineStore.isOfflineViewUrl(url);
            offlinePageActive = offlineView;
            if (offlineView) {
                String original = resolveOfflineOriginalUrl(url);
                if (original != null) {
                    activeOfflineOriginalUrl = original;
                }
            } else {
                activeOfflineOriginalUrl = null;
            }
            lastUrl = url;
            loadFailed = false;
            failedUrl = null;
            hideErrorView();
            resetScrollTracking();
            if (splashGone) {
                showProgress(true);
            }
        }

        @Override
        public void onPageFinished(WebView view, String url) {
            if (loadFailed) {
                hideProgress();
                return;
            }
            lastUrl = url;
            hideProgress();
            applyPageInsets();
            WebHaptics.install(view);
            scheduleSplashDismiss();
        }

        @Override
        public void onPageCommitVisible(WebView view, String url) {
            // 在新文档开始显示时立即应用滚动区域 padding，
            // 这样加载结束时页面不会突然向下跳动。
            WebHaptics.install(view);
            applyPageInsets();
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
            if (request != null && !request.isForMainFrame()) {
                return;
            }
            loadFailed = true;
            Uri failedUri = request != null ? request.getUrl() : null;
            failedUrl = failedUri != null ? failedUri.toString() : lastUrl;
            lastUrl = failedUrl;
            if (OfflineStore.isOfflineViewUrl(failedUrl)) {
                showErrorView(getString(R.string.offline_error_title),
                        getString(R.string.offline_cache_missing));
                return;
            }

            int code = error != null ? error.getErrorCode() : -1;
            int messageRes;
            if (code == WebViewClient.ERROR_TIMEOUT) {
                messageRes = R.string.error_timeout;
            } else if (code == WebViewClient.ERROR_HOST_LOOKUP
                    || code == WebViewClient.ERROR_CONNECT
                    || code == WebViewClient.ERROR_IO) {
                messageRes = R.string.error_network;
            } else if (code == WebViewClient.ERROR_FAILED_SSL_HANDSHAKE) {
                messageRes = R.string.error_ssl;
            } else {
                messageRes = R.string.error_generic;
            }
            showErrorView(getString(R.string.error_title), getString(messageRes));
        }

        @Override
        public void onReceivedSslError(WebView view, SslErrorHandler handler, SslError error) {
            handler.cancel();
            loadFailed = true;
            failedUrl = error != null ? error.getUrl() : lastUrl;
            lastUrl = failedUrl != null ? failedUrl : lastUrl;
            showErrorView(getString(R.string.error_title), getString(R.string.error_ssl));
        }
    }

    /** API 26+ 渲染进程异常退出回调（RenderProcessGoneDetail 在 API 26 才存在）。 */
    private final class LimitlessClientApi26 extends LimitlessClient {
        @Override
        public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
            if (isFinishing() || isDestroyed()) {
                return true;
            }
            Log.w(TAG, "WebView renderer is gone");
            Haptics.play(MainActivity.this, Haptics.ERROR);
            Toast.makeText(MainActivity.this, R.string.renderer_restarting,
                    Toast.LENGTH_SHORT).show();
            mainHandler.post(new Runnable() {
                @Override
                public void run() {
                    if (!isFinishing() && !isDestroyed()) {
                        recreate();
                    }
                }
            });
            return true;
        }
    }

    private class LimitlessChrome extends WebChromeClient {

        @Override
        public void onProgressChanged(WebView view, int newProgress) {
            progressBar.setProgress(Math.max(0, Math.min(100, newProgress)));
        }

        @Override
        public boolean onCreateWindow(WebView view, boolean isDialog, boolean isUserGesture,
                                       Message resultMsg) {
            if (resultMsg == null || !(resultMsg.obj instanceof WebView.WebViewTransport)) {
                return false;
            }
            final WebView popup = new WebView(MainActivity.this);
            final boolean[] routed = {false};
            popup.setWebViewClient(new WebViewClient() {
                private void route(String url) {
                    if (routed[0]) {
                        return;
                    }
                    routed[0] = true;
                    routePopupUrl(url, isUserGesture);
                    popup.stopLoading();
                    popup.post(new Runnable() {
                        @Override
                        public void run() {
                            popup.destroy();
                        }
                    });
                }

                @Override
                public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest request) {
                    if (request != null && request.getUrl() != null) {
                        String url = request.getUrl().toString();
                        if (!"about:blank".equals(url)) {
                            route(url);
                            return true;
                        }
                    }
                    return false;
                }

                @Override
                public void onPageStarted(WebView v, String url, Bitmap favicon) {
                    if (url != null && !"about:blank".equals(url)) {
                        route(url);
                    }
                }
            });
            WebView.WebViewTransport transport = (WebView.WebViewTransport) resultMsg.obj;
            transport.setWebView(popup);
            resultMsg.sendToTarget();
            return true;
        }

        @Override
        public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> filePathCallback,
                                         FileChooserParams fileChooserParams) {
            if (pendingFileChooser != null) {
                pendingFileChooser.onReceiveValue(null);
                pendingFileChooser = null;
            }
            pendingFileChooser = filePathCallback;
            Intent intent;
            try {
                intent = fileChooserParams.createIntent();
                startActivityForResult(intent, REQUEST_FILE_CHOOSER);
                return true;
            } catch (Exception e) {
                pendingFileChooser = null;
                if (filePathCallback != null) {
                    filePathCallback.onReceiveValue(null);
                }
                Toast.makeText(MainActivity.this, R.string.file_chooser_unavailable,
                        Toast.LENGTH_SHORT).show();
                return true;
            }
        }
    }

}
