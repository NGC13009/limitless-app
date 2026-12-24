package cn.net.limitless;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Color;

import java.io.File;
import java.util.Locale;

/**
 * 持久化的应用设置。用户可以调整的所有内容都存放在同一个
 * SharedPreferences 文件中，因此主界面和设置页不会对当前值产生分歧。
 */
public final class AppSettings {

    public static final String PREFS = "limitless_prefs";

    public static final String KEY_PRIVACY_AGREED = "privacy_agreed_v1";

    public static final String KEY_MENU_COLOR = "menu_bg_color";
    public static final String KEY_MENU_OPACITY = "menu_bg_opacity";
    public static final String KEY_MENU_BLUR_DP = "menu_blur_dp";
    public static final String KEY_MENU_WIDTH = "menu_width_percent";

    public static final String KEY_SPLASH_ANIMATION = "splash_animation";
    public static final String KEY_GESTURE_MODE = "gesture_mode";
    public static final String KEY_HAPTICS_ENABLED = "haptics_enabled";
    public static final String KEY_HAPTICS_STRENGTH = "haptics_strength";
    public static final String KEY_AUTO_UPDATE = "auto_update_enabled";
    public static final String KEY_IGNORED_UPDATE_VERSION = "update_ignored_version";

    public static final String KEY_FAVORITES = "drawer_favorites_v1";
    public static final String KEY_DRAWER_ITEM_HIDDEN_PREFIX = "drawer_item_hidden_";
    public static final String KEY_FAVORITE_LONG_PRESS_MS = "favorite_long_press_ms";

    public static final int MIN_FAVORITE_LONG_PRESS_MS = 500;
    public static final int MAX_FAVORITE_LONG_PRESS_MS = 2000;
    public static final int DEFAULT_FAVORITE_LONG_PRESS_MS = 1000;
    public static final int FAVORITE_LONG_PRESS_STEP_MS = 100;

    public static final String DRAWER_ITEM_REFRESH = "refresh";
    public static final String DRAWER_ITEM_SHARE = "share";
    public static final String DRAWER_ITEM_COPY_LINK = "copy_link";
    public static final String DRAWER_ITEM_FAVORITE = "favorite";
    public static final String DRAWER_ITEM_OFFLINE_CACHE = "offline_cache";
    public static final String DRAWER_ITEM_BROWSER = "browser";
    public static final String DRAWER_ITEM_EXIT = "exit";

    // 主页和设置是固定项；其他所有抽屉功能都可以在设置页中隐藏。
    public static final String[] HIDEABLE_DRAWER_ITEMS = {
            DRAWER_ITEM_REFRESH,
            DRAWER_ITEM_SHARE,
            DRAWER_ITEM_COPY_LINK,
            DRAWER_ITEM_FAVORITE,
            DRAWER_ITEM_OFFLINE_CACHE,
            DRAWER_ITEM_BROWSER,
            DRAWER_ITEM_EXIT,
    };

    public static final String KEY_BALL_VISIBILITY = "ball_visibility";
    public static final String KEY_BALL_EDGE = "ball_edge";
    public static final String KEY_BALL_X_FRACTION = "ball_x_fraction";
    public static final String KEY_BALL_Y_FRACTION = "ball_y_fraction";

    // 旧版只有一个开/关式的“自动隐藏”开关。它保留为只读的
    // 迁移数据来源，供仍保存着旧设置的用户使用。
    private static final String LEGACY_KEY_BALL_AUTO_HIDE = "ball_auto_hide";

    public static final int DEFAULT_MENU_COLOR = 0xFFEFEFEF;
    public static final int DEFAULT_MENU_OPACITY = 25;
    public static final int DEFAULT_MENU_BLUR_DP = 30;
    public static final int DEFAULT_MENU_WIDTH = 70;
    public static final int MIN_MENU_WIDTH = 60;
    public static final int MAX_MENU_WIDTH = 90;
    public static final boolean DEFAULT_SPLASH_ANIMATION = true;

    // 触感反馈默认开启：应用的交互（导航、按钮、链接、开屏动画）都会有马达反馈，
    // 除非用户将其关闭。强度会缩放马达振幅，因此不支持振幅控制的设备保持相同的
    // 时序，只按固定强度播放。
    public static final boolean DEFAULT_HAPTICS_ENABLED = true;
    public static final int HAPTICS_SOFT = 0;
    public static final int HAPTICS_NORMAL = 1;
    public static final int HAPTICS_STRONG = 2;
    public static final int DEFAULT_HAPTICS_STRENGTH = HAPTICS_NORMAL;

    // 启动时的更新检查默认开启。关闭后所有自动请求都会停止；设置页的手动检查
    // 仍然可用。被忽略的版本存储时不带前导 v。
    public static final boolean DEFAULT_AUTO_UPDATE = true;

    // 悬浮按钮显示模式。
    public static final int BALL_VISIBILITY_SHOW = 0;
    public static final int BALL_VISIBILITY_HIDE = 1;
    public static final int BALL_VISIBILITY_ALWAYS = 2;
    public static final int DEFAULT_BALL_VISIBILITY = BALL_VISIBILITY_SHOW;

    public static final int BALL_EDGE_LEFT = 0;
    public static final int BALL_EDGE_RIGHT = 1;
    public static final int BALL_EDGE_FREE = -1;

    // 横滑手势模式。两种手势会冲突，因此由用户选择其一；在网页导航模式下，
    // 当页面没有可后退的历史时，右滑仍会打开抽屉。
    public static final int GESTURE_WEB_NAVIGATION = 0;
    public static final int GESTURE_DRAWER = 1;
    public static final int DEFAULT_GESTURE_MODE = GESTURE_WEB_NAVIGATION;

    // 旧版遗留：当时抽屉可以使用自选图片。图片设置已移除；保留这个文件名
    // 只是为了让升级用户不会在应用私有存储中留下无用文件。
    private static final String LEGACY_BG_IMAGE_NAME = "menu_background.jpg";

    private AppSettings() {
    }

    public static SharedPreferences prefs(Context context) {
        return context.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    // ---------------------------------------------------------------------
    // 隐私同意
    // ---------------------------------------------------------------------

    public static boolean isPrivacyAgreed(Context context) {
        return prefs(context).getBoolean(KEY_PRIVACY_AGREED, false);
    }

    public static void setPrivacyAgreed(Context context, boolean agreed) {
        prefs(context).edit().putBoolean(KEY_PRIVACY_AGREED, agreed).apply();
    }

    // ---------------------------------------------------------------------
    // 侧栏菜单外观
    // ---------------------------------------------------------------------

    public static int getMenuColor(Context context) {
        return prefs(context).getInt(KEY_MENU_COLOR, DEFAULT_MENU_COLOR);
    }

    public static void setMenuColor(Context context, int color) {
        prefs(context).edit().putInt(KEY_MENU_COLOR, color | 0xFF000000).apply();
    }

    public static int getMenuOpacity(Context context) {
        return clamp(prefs(context).getInt(KEY_MENU_OPACITY, DEFAULT_MENU_OPACITY), 0, 100);
    }

    public static void setMenuOpacity(Context context, int value) {
        prefs(context).edit().putInt(KEY_MENU_OPACITY, clamp(value, 0, 100)).apply();
    }

    public static int getMenuBlurDp(Context context) {
        return clamp(prefs(context).getInt(KEY_MENU_BLUR_DP, DEFAULT_MENU_BLUR_DP), 0, 30);
    }

    public static void setMenuBlurDp(Context context, int value) {
        prefs(context).edit().putInt(KEY_MENU_BLUR_DP, clamp(value, 0, 30)).apply();
    }

    public static int getMenuWidthPercent(Context context) {
        return clamp(prefs(context).getInt(KEY_MENU_WIDTH, DEFAULT_MENU_WIDTH),
                MIN_MENU_WIDTH, MAX_MENU_WIDTH);
    }

    public static void setMenuWidthPercent(Context context, int value) {
        prefs(context).edit().putInt(KEY_MENU_WIDTH,
                clamp(value, MIN_MENU_WIDTH, MAX_MENU_WIDTH)).apply();
    }

    public static void resetMenuAppearance(Context context) {
        SharedPreferences.Editor editor = prefs(context).edit();
        editor.remove(KEY_MENU_COLOR);
        editor.remove(KEY_MENU_OPACITY);
        editor.remove(KEY_MENU_BLUR_DP);
        editor.remove(KEY_MENU_WIDTH);
        editor.apply();
        removeLegacyMenuImage(context);
    }

    // ---------------------------------------------------------------------
    // 开屏
    // ---------------------------------------------------------------------

    public static boolean isSplashAnimationEnabled(Context context) {
        return prefs(context).getBoolean(KEY_SPLASH_ANIMATION,
                DEFAULT_SPLASH_ANIMATION);
    }

    public static void setSplashAnimationEnabled(Context context, boolean enabled) {
        prefs(context).edit().putBoolean(KEY_SPLASH_ANIMATION, enabled).apply();
    }

    // ---------------------------------------------------------------------
    // 触感反馈
    // ---------------------------------------------------------------------

    public static boolean isHapticsEnabled(Context context) {
        return prefs(context).getBoolean(KEY_HAPTICS_ENABLED,
                DEFAULT_HAPTICS_ENABLED);
    }

    public static void setHapticsEnabled(Context context, boolean enabled) {
        prefs(context).edit().putBoolean(KEY_HAPTICS_ENABLED, enabled).apply();
    }

    public static int getHapticsStrength(Context context) {
        int strength = prefs(context).getInt(KEY_HAPTICS_STRENGTH,
                DEFAULT_HAPTICS_STRENGTH);
        if (strength != HAPTICS_SOFT && strength != HAPTICS_NORMAL
                && strength != HAPTICS_STRONG) {
            return DEFAULT_HAPTICS_STRENGTH;
        }
        return strength;
    }

    public static void setHapticsStrength(Context context, int strength) {
        if (strength != HAPTICS_SOFT && strength != HAPTICS_NORMAL
                && strength != HAPTICS_STRONG) {
            strength = DEFAULT_HAPTICS_STRENGTH;
        }
        prefs(context).edit().putInt(KEY_HAPTICS_STRENGTH, strength).apply();
    }

    // ---------------------------------------------------------------------
    // 应用更新
    // ---------------------------------------------------------------------

    public static boolean isAutoUpdateEnabled(Context context) {
        return prefs(context).getBoolean(KEY_AUTO_UPDATE, DEFAULT_AUTO_UPDATE);
    }

    public static void setAutoUpdateEnabled(Context context, boolean enabled) {
        prefs(context).edit().putBoolean(KEY_AUTO_UPDATE, enabled).apply();
    }

    public static String getIgnoredUpdateVersion(Context context) {
        String version = prefs(context).getString(KEY_IGNORED_UPDATE_VERSION, "");
        return version != null ? version : "";
    }

    public static void setIgnoredUpdateVersion(Context context, String version) {
        prefs(context).edit().putString(KEY_IGNORED_UPDATE_VERSION,
                version != null ? version : "").apply();
    }

    // ---------------------------------------------------------------------
    // 横滑手势
    // ---------------------------------------------------------------------

    public static int getGestureMode(Context context) {
        int mode = prefs(context).getInt(KEY_GESTURE_MODE, DEFAULT_GESTURE_MODE);
        return mode == GESTURE_DRAWER ? GESTURE_DRAWER : GESTURE_WEB_NAVIGATION;
    }

    public static void setGestureMode(Context context, int mode) {
        int value = mode == GESTURE_DRAWER ? GESTURE_DRAWER : GESTURE_WEB_NAVIGATION;
        prefs(context).edit().putInt(KEY_GESTURE_MODE, value).apply();
    }

    // ---------------------------------------------------------------------
    // 侧栏功能显示
    // ---------------------------------------------------------------------

    public static boolean isHideableDrawerItem(String itemId) {
        if (itemId == null) {
            return false;
        }
        for (String id : HIDEABLE_DRAWER_ITEMS) {
            if (id.equals(itemId)) {
                return true;
            }
        }
        return false;
    }

    public static boolean isDrawerItemVisible(Context context, String itemId) {
        if (!isHideableDrawerItem(itemId)) {
            return true;
        }
        return !prefs(context).getBoolean(KEY_DRAWER_ITEM_HIDDEN_PREFIX + itemId,
                false);
    }

    public static void setDrawerItemVisible(Context context, String itemId,
                                            boolean visible) {
        if (!isHideableDrawerItem(itemId)) {
            return;
        }
        prefs(context).edit()
                .putBoolean(KEY_DRAWER_ITEM_HIDDEN_PREFIX + itemId, !visible)
                .apply();
    }

    public static int getFavoriteLongPressMs(Context context) {
        return clamp(prefs(context).getInt(KEY_FAVORITE_LONG_PRESS_MS,
                        DEFAULT_FAVORITE_LONG_PRESS_MS),
                MIN_FAVORITE_LONG_PRESS_MS, MAX_FAVORITE_LONG_PRESS_MS);
    }

    public static void setFavoriteLongPressMs(Context context, int value) {
        prefs(context).edit().putInt(KEY_FAVORITE_LONG_PRESS_MS,
                clamp(value, MIN_FAVORITE_LONG_PRESS_MS,
                        MAX_FAVORITE_LONG_PRESS_MS)).apply();
    }

    // ---------------------------------------------------------------------
    // 悬浮按钮
    // ---------------------------------------------------------------------

    public static int getBallVisibility(Context context) {
        SharedPreferences prefs = prefs(context);
        if (prefs.contains(KEY_BALL_VISIBILITY)) {
            int mode = prefs.getInt(KEY_BALL_VISIBILITY, DEFAULT_BALL_VISIBILITY);
            if (mode == BALL_VISIBILITY_SHOW || mode == BALL_VISIBILITY_HIDE
                    || mode == BALL_VISIBILITY_ALWAYS) {
                return mode;
            }
            return DEFAULT_BALL_VISIBILITY;
        }
        // 升级路径：旧的“自动隐藏”开关映射为“默认显示”（向下滚动时隐藏）
        // 或“始终显示”；新的默认值是显示。
        boolean legacyAutoHide = prefs.getBoolean(LEGACY_KEY_BALL_AUTO_HIDE, true);
        return legacyAutoHide ? BALL_VISIBILITY_SHOW : BALL_VISIBILITY_ALWAYS;
    }

    public static void setBallVisibility(Context context, int mode) {
        if (mode != BALL_VISIBILITY_SHOW && mode != BALL_VISIBILITY_HIDE
                && mode != BALL_VISIBILITY_ALWAYS) {
            mode = DEFAULT_BALL_VISIBILITY;
        }
        prefs(context).edit().putInt(KEY_BALL_VISIBILITY, mode).apply();
    }

    public static int getBallEdge(Context context) {
        int edge = prefs(context).getInt(KEY_BALL_EDGE, BALL_EDGE_RIGHT);
        if (edge != BALL_EDGE_LEFT && edge != BALL_EDGE_RIGHT) {
            return BALL_EDGE_FREE;
        }
        return edge;
    }

    public static void setBallEdge(Context context, int edge) {
        prefs(context).edit().putInt(KEY_BALL_EDGE, edge).apply();
    }

    public static float getBallXFraction(Context context) {
        return clamp(prefs(context).getFloat(KEY_BALL_X_FRACTION, 1f), 0f, 1f);
    }

    public static void setBallXFraction(Context context, float value) {
        prefs(context).edit().putFloat(KEY_BALL_X_FRACTION, clamp(value, 0f, 1f)).apply();
    }

    public static float getBallYFraction(Context context) {
        return clamp(prefs(context).getFloat(KEY_BALL_Y_FRACTION, 0.3f), 0f, 1f);
    }

    public static void setBallYFraction(Context context, float value) {
        prefs(context).edit().putFloat(KEY_BALL_Y_FRACTION, clamp(value, 0f, 1f)).apply();
    }

    // ---------------------------------------------------------------------
    // 旧版背景图片清理
    // ---------------------------------------------------------------------

    /**
     * 旧版可以将自选图片复制到私有存储中供侧边菜单使用。该选项已移除，
     * 因此在新版本启动时和重置设置后删除残留文件。
     */
    public static void removeLegacyMenuImage(Context context) {
        File target = new File(context.getFilesDir(), LEGACY_BG_IMAGE_NAME);
        if (target.exists()) {
            // 尽力而为：删除失败不会再影响抽屉。
            //noinspection ResultOfMethodCallIgnored
            target.delete();
        }
        File temp = new File(context.getFilesDir(), LEGACY_BG_IMAGE_NAME + ".tmp");
        if (temp.exists()) {
            //noinspection ResultOfMethodCallIgnored
            temp.delete();
        }
    }

    // ---------------------------------------------------------------------
    // 颜色辅助方法
    // ---------------------------------------------------------------------

    public static boolean isDarkColor(int color) {
        return Color.luminance(color) < 0.48f;
    }

    public static String colorToHex(int color) {
        return String.format(Locale.ROOT, "#%06X", color & 0xFFFFFF);
    }

    /** 接受 #RRGGBB 或 RRGGBB，返回不透明颜色，无法解析时返回 -1。 */
    public static int parseHexColor(String text) {
        if (text == null) {
            return -1;
        }
        String value = text.trim();
        if (value.startsWith("#")) {
            value = value.substring(1);
        }
        if (value.length() != 6) {
            return -1;
        }
        try {
            return Color.parseColor("#" + value.toUpperCase(Locale.ROOT)) | 0xFF000000;
        } catch (IllegalArgumentException e) {
            return -1;
        }
    }

    private static int clamp(int value, int min, int max) {
        return Math.max(min, Math.min(max, value));
    }

    private static float clamp(float value, float min, float max) {
        return Math.max(min, Math.min(max, value));
    }
}
