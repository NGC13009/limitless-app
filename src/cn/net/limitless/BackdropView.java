package cn.net.limitless;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.util.AttributeSet;
import android.view.View;

/**
 * 用于 Android 8-11 回退方案的固定全屏层：显示抽屉后方页面的模糊快照。
 * 当抽屉面板（着色层、logo 和菜单行）在其上方滑动时，此视图保持不动，
 * 因此磨砂背景不会随抽屉一起移动。
 */
public class BackdropView extends View {

    private final Paint paint = new Paint(Paint.FILTER_BITMAP_FLAG | Paint.DITHER_FLAG);
    private final RectF destination = new RectF();
    private Bitmap bitmap;
    private int targetWidth;
    private int targetHeight;

    public BackdropView(Context context) {
        this(context, null);
    }

    public BackdropView(Context context, AttributeSet attrs) {
        this(context, attrs, 0);
    }

    public BackdropView(Context context, AttributeSet attrs, int defStyleAttr) {
        super(context, attrs, defStyleAttr);
        setWillNotDraw(false);
    }

    public void setSnapshot(Bitmap bitmap, int targetWidth, int targetHeight) {
        this.bitmap = bitmap;
        this.targetWidth = Math.max(1, targetWidth);
        this.targetHeight = Math.max(1, targetHeight);
        invalidate();
    }

    public void clearSnapshot() {
        bitmap = null;
        invalidate();
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        if (bitmap == null || bitmap.isRecycled()) {
            return;
        }
        destination.set(0f, 0f, targetWidth, targetHeight);
        canvas.drawBitmap(bitmap, null, destination, paint);
    }
}
