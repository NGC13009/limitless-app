package cn.net.limitless;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.AttributeSet;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.ViewGroup;
import android.view.ViewParent;
import android.view.animation.AccelerateInterpolator;
import android.view.animation.DecelerateInterpolator;
import android.widget.ImageButton;

/**
 * 可拖动的悬浮菜单按钮。它可以停放在应用内的任意位置；在靠近左边缘或
 * 右边缘时松手会吸附到该边缘，否则停留在松手处并记住该自由位置。
 *
 * 显示模式有三种，可由用户选择：
 *   SHOW   - 进入时可见；页面向下滚动时隐藏，向上滚动时重新出现；
 *   HIDE   - 进入时隐藏；页面向上滚动时出现，向下滚动时再次隐藏；
 *   ALWAYS - 无论是否滚动都保持可见。
 * 侧边抽屉打开期间，悬浮按钮也会隐藏。
 */
public class FloatingBallView extends ImageButton {

    private float edgeMargin;
    private int touchSlop;

    // LEFT、RIGHT 或 FREE (-1)。
    private int dockEdge = AppSettings.BALL_EDGE_RIGHT;
    private float xFraction = 1f;
    private float yFraction = 0.3f;
    private int visibilityMode = AppSettings.BALL_VISIBILITY_SHOW;

    private boolean active;
    private boolean menuOpen;
    private boolean hiddenByScroll;
    private boolean currentlyShown;
    private boolean placementPending;
    private boolean dragging;

    private float downRawX;
    private float downRawY;
    private float startX;
    private float startY;
    private boolean moved;
    private boolean longPressed;
    private OnLongPressListener longPressListener;

    /** 在悬浮按钮保持静止达到长按后调用。 */
    public interface OnLongPressListener {
        void onLongPress(FloatingBallView view);
    }

    private final Runnable longPressRunnable = new Runnable() {
        @Override
        public void run() {
            if (longPressed || moved || dragging || !isPressed()
                    || !active || menuOpen || longPressListener == null) {
                return;
            }
            longPressed = true;
            longPressListener.onLongPress(FloatingBallView.this);
        }
    };

    private int lastParentWidth;
    private int lastParentHeight;
    private int safeInsetLeft;
    private int safeInsetTop;
    private int safeInsetRight;
    private int safeInsetBottom;

    private final OnLayoutChangeListener parentLayoutListener =
            new OnLayoutChangeListener() {
                @Override
                public void onLayoutChange(View v, int left, int top, int right, int bottom,
                                           int oldLeft, int oldTop, int oldRight, int oldBottom) {
                    int width = right - left;
                    int height = bottom - top;
                    boolean changed = width != lastParentWidth || height != lastParentHeight;
                    lastParentWidth = width;
                    lastParentHeight = height;
                    if (!changed || dragging) {
                        return;
                    }
                    if (currentlyShown) {
                        if (!hasMetrics()) {
                            return;
                        }
                        placementPending = false;
                        animate().cancel();
                        setX(computeX());
                        setY(computeY());
                        setAlpha(1f);
                    } else if (shouldShow()) {
                        updateVisibility(false);
                    }
                }
            };

    public FloatingBallView(Context context) {
        this(context, null);
    }

    public FloatingBallView(Context context, AttributeSet attrs) {
        this(context, attrs, 0);
    }

    public FloatingBallView(Context context, AttributeSet attrs, int defStyleAttr) {
        super(context, attrs, defStyleAttr);
        init(context);
    }

    private void init(Context context) {
        setClickable(true);
        setFocusable(true);
        setLongClickable(false);
        touchSlop = ViewConfiguration.get(context).getScaledTouchSlop();
        edgeMargin = dp(8f);

        SharedPreferences prefs = AppSettings.prefs(context);
        int savedEdge = prefs.getInt(AppSettings.KEY_BALL_EDGE, AppSettings.BALL_EDGE_RIGHT);
        dockEdge = (savedEdge == AppSettings.BALL_EDGE_LEFT
                || savedEdge == AppSettings.BALL_EDGE_RIGHT)
                ? savedEdge : AppSettings.BALL_EDGE_FREE;
        xFraction = AppSettings.getBallXFraction(context);
        yFraction = AppSettings.getBallYFraction(context);
        visibilityMode = AppSettings.getBallVisibility(context);
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        ViewParent parent = getParent();
        if (parent instanceof ViewGroup) {
            ((ViewGroup) parent).addOnLayoutChangeListener(parentLayoutListener);
            ViewGroup group = (ViewGroup) parent;
            lastParentWidth = group.getWidth();
            lastParentHeight = group.getHeight();
        }
        post(new Runnable() {
            @Override
            public void run() {
                if (active) {
                    if (shouldShow()) {
                        updateVisibility(true);
                    } else {
                        updateVisibility(false);
                    }
                }
            }
        });
    }

    @Override
    protected void onDetachedFromWindow() {
        removeCallbacks(longPressRunnable);
        animate().cancel();
        ViewParent parent = getParent();
        if (parent instanceof ViewGroup) {
            ((ViewGroup) parent).removeOnLayoutChangeListener(parentLayoutListener);
        }
        super.onDetachedFromWindow();
    }

    // ---------------------------------------------------------------------
    // 公开状态控制
    // ---------------------------------------------------------------------

    public void setOnLongPressListener(OnLongPressListener listener) {
        longPressListener = listener;
    }

    public void setActive(boolean active) {
        if (this.active == active) {
            return;
        }
        this.active = active;
        if (!active) {
            hiddenByScroll = false;
            placementPending = false;
            animate().cancel();
            currentlyShown = false;
            setVisibility(GONE);
        } else {
            hiddenByScroll = startsHidden();
            updateVisibility(true);
        }
    }

    public void setMenuOpen(boolean open, boolean immediate) {
        if (this.menuOpen == open && (!immediate || !currentlyShown)) {
            return;
        }
        this.menuOpen = open;
        if (immediate) {
            animate().cancel();
            currentlyShown = false;
            placementPending = false;
            setVisibility(INVISIBLE);
            if (!open) {
                hiddenByScroll = false;
                if (active) {
                    updateVisibility(true);
                }
            }
        } else {
            if (!open) {
                hiddenByScroll = false;
            }
            updateVisibility(true);
        }
    }

    public void setMenuOpen(boolean open) {
        setMenuOpen(open, false);
    }

    public void setVisibilityMode(int mode) {
        if (mode != AppSettings.BALL_VISIBILITY_SHOW
                && mode != AppSettings.BALL_VISIBILITY_HIDE
                && mode != AppSettings.BALL_VISIBILITY_ALWAYS) {
            mode = AppSettings.DEFAULT_BALL_VISIBILITY;
        }
        if (visibilityMode == mode) {
            return;
        }
        visibilityMode = mode;
        hiddenByScroll = startsHidden();
        if (active) {
            updateVisibility(true);
        }
    }

    public void notifyScrollDown() {
        if (!active || menuOpen || dragging
                || visibilityMode == AppSettings.BALL_VISIBILITY_ALWAYS
                || hiddenByScroll) {
            return;
        }
        hiddenByScroll = true;
        updateVisibility(true);
    }

    public void notifyScrollUp() {
        if (visibilityMode == AppSettings.BALL_VISIBILITY_ALWAYS || !hiddenByScroll) {
            return;
        }
        hiddenByScroll = false;
        if (active) {
            updateVisibility(true);
        }
    }

    /**
     * 在新页面开始加载时调用：将滚动状态重置为该模式的初始状态
     * （SHOW/ALWAYS 为显示，HIDE 为隐藏）。
     */
    public void resetScrollHidden() {
        boolean target = startsHidden();
        if (hiddenByScroll != target) {
            hiddenByScroll = target;
            if (active) {
                updateVisibility(true);
            }
        }
    }

    /**
     * Activity 采用边到边绘制；让按钮避开每一侧的状态栏、显示挖孔以及
     * 导航栏/手势区域，确保它始终便于点击。
     */
    public void setSafeInsets(int left, int top, int right, int bottom) {
        left = Math.max(0, left);
        top = Math.max(0, top);
        right = Math.max(0, right);
        bottom = Math.max(0, bottom);
        if (safeInsetLeft == left && safeInsetTop == top
                && safeInsetRight == right && safeInsetBottom == bottom) {
            return;
        }
        safeInsetLeft = left;
        safeInsetTop = top;
        safeInsetRight = right;
        safeInsetBottom = bottom;
        if (active && currentlyShown && !dragging && hasMetrics()) {
            animate().cancel();
            setX(computeX());
            setY(computeY());
            setAlpha(1f);
        }
    }

    public boolean isHiddenByScroll() {
        return hiddenByScroll;
    }

    // ---------------------------------------------------------------------
    // 显示与位置
    // ---------------------------------------------------------------------

    private boolean isDocked() {
        return dockEdge == AppSettings.BALL_EDGE_LEFT
                || dockEdge == AppSettings.BALL_EDGE_RIGHT;
    }

    private boolean startsHidden() {
        return visibilityMode == AppSettings.BALL_VISIBILITY_HIDE;
    }

    private boolean shouldShow() {
        if (!active || menuOpen) {
            return false;
        }
        if (visibilityMode == AppSettings.BALL_VISIBILITY_ALWAYS) {
            return true;
        }
        return !hiddenByScroll;
    }

    @Override
    protected void onLayout(boolean changed, int left, int top, int right, int bottom) {
        super.onLayout(changed, left, top, right, bottom);
        // 按钮初始为 GONE，因此在首次变为可见并完成布局之前没有测量尺寸。
        // 在这里定位并播放动画，而不是在尺寸尚未就绪时丢弃这次显示。
        if (placementPending && currentlyShown && shouldShow() && hasMetrics()) {
            placementPending = false;
            placeAndAnimate(true);
        }
    }

    private void placeAndAnimate(boolean animated) {
        float targetX = computeX();
        float targetY = computeY();
        if (animated) {
            if (isDocked()) {
                setX(computeOffscreenX());
                setY(targetY);
                setAlpha(0f);
                animate()
                        .x(targetX)
                        .y(targetY)
                        .alpha(1f)
                        .setDuration(220L)
                        .setInterpolator(new DecelerateInterpolator(1.6f))
                        .start();
            } else {
                setX(targetX);
                setY(targetY);
                setAlpha(0f);
                animate()
                        .alpha(1f)
                        .setDuration(150L)
                        .setInterpolator(new DecelerateInterpolator(1.4f))
                        .start();
            }
        } else {
            setX(targetX);
            setY(targetY);
            setAlpha(1f);
        }
    }

    private void updateVisibility(boolean animated) {
        boolean should = shouldShow();
        if (should) {
            if (!currentlyShown) {
                currentlyShown = true;
                animate().cancel();
                setVisibility(VISIBLE);
                if (!hasMetrics()) {
                    // 让即将到来的布局过程为按钮定位。
                    placementPending = true;
                    setAlpha(0f);
                    return;
                }
                placeAndAnimate(animated);
            }
            return;
        }

        if (currentlyShown) {
            currentlyShown = false;
            placementPending = false;
            animate().cancel();
            if (!animated || !hasMetrics()) {
                setAlpha(0f);
                setVisibility(INVISIBLE);
            } else if (isDocked()) {
                animate()
                        .x(computeOffscreenX())
                        .alpha(0f)
                        .setDuration(165L)
                        .setInterpolator(new AccelerateInterpolator(1.2f))
                        .withEndAction(new Runnable() {
                            @Override
                            public void run() {
                                if (!currentlyShown) {
                                    setVisibility(INVISIBLE);
                                }
                            }
                        })
                        .start();
            } else {
                animate()
                        .alpha(0f)
                        .setDuration(135L)
                        .setInterpolator(new AccelerateInterpolator(1.2f))
                        .withEndAction(new Runnable() {
                            @Override
                            public void run() {
                                if (!currentlyShown) {
                                    setVisibility(INVISIBLE);
                                }
                            }
                        })
                        .start();
            }
        } else if (getVisibility() != INVISIBLE) {
            setVisibility(INVISIBLE);
        }
    }

    private boolean hasMetrics() {
        ViewParent parent = getParent();
        if (!(parent instanceof View)) {
            return false;
        }
        View parentView = (View) parent;
        return parentView.getWidth() > 0 && parentView.getHeight() > 0
                && getWidth() > 0 && getHeight() > 0;
    }

    private int parentWidth() {
        ViewParent parent = getParent();
        return parent instanceof View ? ((View) parent).getWidth() : 0;
    }

    private int parentHeight() {
        ViewParent parent = getParent();
        return parent instanceof View ? ((View) parent).getHeight() : 0;
    }

    private float minX() {
        return edgeMargin + safeInsetLeft;
    }

    private float maxX() {
        return Math.max(minX(), parentWidth() - getWidth() - edgeMargin - safeInsetRight);
    }

    private float minY() {
        return edgeMargin + safeInsetTop;
    }

    private float maxY() {
        return Math.max(minY(), parentHeight() - getHeight() - edgeMargin - safeInsetBottom);
    }

    private float computeX() {
        if (dockEdge == AppSettings.BALL_EDGE_LEFT) {
            return minX();
        }
        if (dockEdge == AppSettings.BALL_EDGE_RIGHT) {
            return maxX();
        }
        return minX() + xFraction * (maxX() - minX());
    }

    private float computeY() {
        return minY() + yFraction * (maxY() - minY());
    }

    private float computeOffscreenX() {
        if (dockEdge == AppSettings.BALL_EDGE_LEFT) {
            return -getWidth() - edgeMargin;
        }
        return parentWidth() + edgeMargin;
    }

    private void snapToNearestEdge() {
        if (!hasMetrics()) {
            return;
        }
        float leftGap = getX() - safeInsetLeft;
        float rightGap = parentWidth() - safeInsetRight - getX() - getWidth();
        float snapZone = dp(30f);
        if (leftGap <= snapZone) {
            dockEdge = AppSettings.BALL_EDGE_LEFT;
        } else if (rightGap <= snapZone) {
            dockEdge = AppSettings.BALL_EDGE_RIGHT;
        } else {
            dockEdge = AppSettings.BALL_EDGE_FREE;
        }

        float minX = minX();
        float maxX = maxX();
        float rangeX = maxX - minX;
        float x = clamp(getX(), minX, maxX);
        xFraction = rangeX > 0f ? (x - minX) / rangeX : 0f;

        float minY = minY();
        float maxY = maxY();
        float rangeY = maxY - minY;
        float y = clamp(getY(), minY, maxY);
        yFraction = rangeY > 0f ? (y - minY) / rangeY : 0f;

        Context context = getContext();
        AppSettings.setBallEdge(context, dockEdge);
        AppSettings.setBallXFraction(context, xFraction);
        AppSettings.setBallYFraction(context, yFraction);
        Haptics.play(context, Haptics.SNAP);

        float targetX = computeX();
        float targetY = computeY();
        animate().cancel();
        animate()
                .x(targetX)
                .y(targetY)
                .alpha(1f)
                .setDuration(210L)
                .setInterpolator(new DecelerateInterpolator(1.6f))
                .start();
    }

    // ---------------------------------------------------------------------
    // 触摸处理
    // ---------------------------------------------------------------------

    @Override
    public boolean onTouchEvent(MotionEvent event) {
        int action = event.getActionMasked();
        switch (action) {
            case MotionEvent.ACTION_DOWN:
                downRawX = event.getRawX();
                downRawY = event.getRawY();
                startX = getX();
                startY = getY();
                moved = false;
                dragging = false;
                longPressed = false;
                removeCallbacks(longPressRunnable);
                postDelayed(longPressRunnable,
                        AppSettings.getFavoriteLongPressMs(getContext()));
                hiddenByScroll = false;
                currentlyShown = true;
                animate().cancel();
                setAlpha(1f);
                setPressed(true);
                return true;

            case MotionEvent.ACTION_MOVE: {
                if (longPressed) {
                    return true;
                }
                float dx = event.getRawX() - downRawX;
                float dy = event.getRawY() - downRawY;
                if (!moved && Math.hypot(dx, dy) > touchSlop) {
                    removeCallbacks(longPressRunnable);
                    moved = true;
                    dragging = true;
                    hiddenByScroll = false;
                    setPressed(false);
                    setAlpha(1f);
                    Haptics.play(getContext(), Haptics.DRAG_START);
                }
                if (dragging) {
                    float nx = clamp(startX + dx, minX(), maxX());
                    float ny = clamp(startY + dy, minY(), maxY());
                    setX(nx);
                    setY(ny);
                }
                return true;
            }

            case MotionEvent.ACTION_UP:
                removeCallbacks(longPressRunnable);
                setPressed(false);
                if (longPressed) {
                    longPressed = false;
                    moved = false;
                    return true;
                }
                if (dragging) {
                    dragging = false;
                    snapToNearestEdge();
                } else if (!moved) {
                    performClick();
                }
                moved = false;
                return true;

            case MotionEvent.ACTION_CANCEL:
                removeCallbacks(longPressRunnable);
                setPressed(false);
                if (longPressed) {
                    longPressed = false;
                    moved = false;
                    return true;
                }
                if (dragging) {
                    dragging = false;
                    snapToNearestEdge();
                }
                moved = false;
                return true;

            default:
                return super.onTouchEvent(event);
        }
    }

    @Override
    public boolean performClick() {
        return super.performClick();
    }

    private float dp(float value) {
        return value * getResources().getDisplayMetrics().density;
    }

    private static float clamp(float value, float min, float max) {
        return Math.max(min, Math.min(max, value));
    }
}
