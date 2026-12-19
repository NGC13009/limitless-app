package cn.net.limitless;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.util.AttributeSet;
import android.view.View;

/**
 * 磨砂侧边菜单的半透明颜色层。抽屉后方的页面在各自固定的图层上模糊；
 * 此视图只在其上方应用选定的颜色和不透明度。
 */
public class MenuTintView extends View {

    private final Paint colorPaint = new Paint(Paint.ANTI_ALIAS_FLAG);

    private int color = AppSettings.DEFAULT_MENU_COLOR;
    private float opacity = AppSettings.DEFAULT_MENU_OPACITY / 100f;

    public MenuTintView(Context context) {
        this(context, null);
    }

    public MenuTintView(Context context, AttributeSet attrs) {
        this(context, attrs, 0);
    }

    public MenuTintView(Context context, AttributeSet attrs, int defStyleAttr) {
        super(context, attrs, defStyleAttr);
        setWillNotDraw(false);
        colorPaint.setStyle(Paint.Style.FILL);
    }

    public void setColor(int color) {
        this.color = color | 0xFF000000;
        invalidate();
    }

    public void setOpacity(float opacity) {
        this.opacity = Math.max(0f, Math.min(1f, opacity));
        invalidate();
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        int width = getWidth();
        int height = getHeight();
        if (width <= 0 || height <= 0) {
            return;
        }
        colorPaint.setColor(color);
        colorPaint.setAlpha(Math.round(opacity * 255f));
        canvas.drawRect(0f, 0f, width, height, colorPaint);
    }
}
