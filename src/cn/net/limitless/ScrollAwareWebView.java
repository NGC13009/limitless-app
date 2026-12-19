package cn.net.limitless;

import android.content.Context;
import android.util.AttributeSet;
import android.view.MotionEvent;
import android.webkit.WebView;

/**
 * 报告文档滚动方向的 WebView。Activity 用它来在用户向下滚动时隐藏悬浮菜单按钮，
 * 并在向上滚动时将其恢复。
 *
 * 它还会在页面消费触摸事件之前识别明确的横滑手势。滑动是导航页面历史还是
 * 打开抽屉由监听器决定，因此手势冲突只在一处解决（用户的设置）；
 * 未被处理的横向手势仍归页面所有。
 */
public class ScrollAwareWebView extends WebView {

    public interface OnVerticalScrollListener {
        void onVerticalScroll(int deltaY, int scrollY);
    }

    public interface OnHorizontalSwipeListener {
        /**
         * 提交前的实时进度，供 Activity 绘制跟随拖动的触摸指示器。
         * {@code progress} 范围为 0..1。
         *
         * @param direction {@code 1} 表示从左到右，{@code -1} 表示从右到左
         * @return 该方向有可用动作时返回 true；返回 false 则把手势留给页面
         */
        boolean onHorizontalSwipeProgress(int direction, float progress);

        /**
         * 在达到滑动距离后手指抬起时调用。这里是唯一可以执行动作的地方。
         *
         * @return 动作已处理时返回 true
         */
        boolean onHorizontalSwipe(int direction);

        /** 手指未完成滑动即抬起；短暂保留提示。 */
        void onHorizontalSwipeReleased();

        /** 拖动在松手前中止（转为纵向、多指触摸、取消）。 */
        void onHorizontalSwipeCancel();
    }

    private static final float SWIPE_PREVIEW_DP = 16f;
    private static final float SWIPE_DISTANCE_DP = 56f;
    private static final float SWIPE_DIRECTION_RATIO = 1.5f;

    private OnVerticalScrollListener scrollListener;
    private OnHorizontalSwipeListener horizontalSwipeListener;
    private int swipePreviewPx;
    private int swipeDistancePx;
    private float swipeDownX;
    private float swipeDownY;
    private boolean swipeTracking;
    private boolean swipeArmed;
    private boolean swipeRejected;
    private boolean swipePreviewing;

    public ScrollAwareWebView(Context context) {
        this(context, null);
    }

    public ScrollAwareWebView(Context context, AttributeSet attrs) {
        this(context, attrs, 0);
    }

    public ScrollAwareWebView(Context context, AttributeSet attrs, int defStyleAttr) {
        super(context, attrs, defStyleAttr);
        float density = getResources().getDisplayMetrics().density;
        swipeDistancePx = Math.max(1, Math.round(SWIPE_DISTANCE_DP * density));
        swipePreviewPx = Math.max(1, Math.min(
                Math.round(SWIPE_PREVIEW_DP * density), swipeDistancePx - 1));
    }

    public void setOnVerticalScrollListener(OnVerticalScrollListener listener) {
        this.scrollListener = listener;
    }

    public void setOnHorizontalSwipeListener(OnHorizontalSwipeListener listener) {
        this.horizontalSwipeListener = listener;
    }

    @Override
    protected void onScrollChanged(int l, int t, int oldl, int oldt) {
        super.onScrollChanged(l, t, oldl, oldt);
        if (scrollListener != null && t != oldt) {
            scrollListener.onVerticalScroll(t - oldt, t);
        }
    }

    @Override
    public boolean dispatchTouchEvent(MotionEvent event) {
        int action = event.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            swipeTracking = horizontalSwipeListener != null;
            swipeArmed = false;
            swipeRejected = false;
            swipePreviewing = false;
            swipeDownX = event.getX();
            swipeDownY = event.getY();
            return super.dispatchTouchEvent(event);
        }
        if (!swipeTracking) {
            return super.dispatchTouchEvent(event);
        }
        if (swipeArmed) {
            if (action == MotionEvent.ACTION_MOVE) {
                notifySwipePreview(event);
                return true;
            }
            if (action == MotionEvent.ACTION_UP) {
                float dx = event.getX() - swipeDownX;
                float dy = event.getY() - swipeDownY;
                float absX = Math.abs(dx);
                float absY = Math.abs(dy);
                if (absX >= swipeDistancePx && absX > absY * SWIPE_DIRECTION_RATIO) {
                    int direction = dx > 0f ? 1 : -1;
                    if (horizontalSwipeListener.onHorizontalSwipeProgress(direction, 1f)) {
                        horizontalSwipeListener.onHorizontalSwipe(direction);
                    }
                }
                horizontalSwipeListener.onHorizontalSwipeReleased();
                swipeTracking = false;
                swipeArmed = false;
                swipePreviewing = false;
                return true;
            }
            if (action == MotionEvent.ACTION_CANCEL) {
                horizontalSwipeListener.onHorizontalSwipeCancel();
                swipeTracking = false;
                swipeArmed = false;
                swipePreviewing = false;
                return true;
            }
            // 页面不再接收已捕获手势的后续事件。
            return true;
        }
        if (action == MotionEvent.ACTION_POINTER_DOWN) {
            // 多指触摸（双指缩放/双指手势）永远不算页面滑动。
            cancelSwipePreview();
            swipeRejected = true;
            return super.dispatchTouchEvent(event);
        }
        if (action == MotionEvent.ACTION_MOVE && !swipeRejected) {
            float dx = event.getX() - swipeDownX;
            float dy = event.getY() - swipeDownY;
            float absX = Math.abs(dx);
            float absY = Math.abs(dy);
            if (absX >= swipePreviewPx && absX > absY * SWIPE_DIRECTION_RATIO) {
                int direction = dx > 0f ? 1 : -1;
                boolean available = horizontalSwipeListener.onHorizontalSwipeProgress(
                        direction, swipeProgress(absX));
                swipePreviewing = available;
                if (available && absX >= swipeDistancePx) {
                    // 捕获手势，但等到 ACTION_UP 再做任何事。现在就取消页面的
                    // 触摸状态，这样在用户决定期间拖动不会滚动/选择/点击页面。
                    swipeArmed = true;
                    MotionEvent cancel = MotionEvent.obtain(event);
                    cancel.setAction(MotionEvent.ACTION_CANCEL);
                    super.dispatchTouchEvent(cancel);
                    cancel.recycle();
                    return true;
                }
            } else if (absY >= swipePreviewPx && absY > absX * SWIPE_DIRECTION_RATIO) {
                // 已确定为纵向手势；其余由页面接管。
                cancelSwipePreview();
                swipeRejected = true;
            }
        } else if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
            if (swipePreviewing) {
                if (action == MotionEvent.ACTION_UP) {
                    horizontalSwipeListener.onHorizontalSwipeReleased();
                } else {
                    horizontalSwipeListener.onHorizontalSwipeCancel();
                }
            }
            swipeTracking = false;
            swipePreviewing = false;
        }
        boolean result = super.dispatchTouchEvent(event);
        return result;
    }

    private float swipeProgress(float absX) {
        float range = Math.max(1f, swipeDistancePx - swipePreviewPx);
        return Math.max(0f, Math.min(1f, (absX - swipePreviewPx) / range));
    }

    private void notifySwipePreview(MotionEvent event) {
        float dx = event.getX() - swipeDownX;
        int direction = dx >= 0f ? 1 : -1;
        horizontalSwipeListener.onHorizontalSwipeProgress(
                direction, swipeProgress(Math.abs(dx)));
    }

    private void cancelSwipePreview() {
        if (swipePreviewing) {
            swipePreviewing = false;
            horizontalSwipeListener.onHorizontalSwipeCancel();
        }
    }
}
