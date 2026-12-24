package cn.net.limitless;

import android.content.Context;
import android.util.AttributeSet;
import android.widget.ScrollView;

/**
 * 限制最大高度的滚动容器，供卡片弹窗承载长正文（例如 GPLv3 全文）。
 * 内容较短时仍按 wrap_content 收缩，不占满高度。
 */
public final class MaxHeightScrollView extends ScrollView {

    private int maxHeight;

    public MaxHeightScrollView(Context context, AttributeSet attrs) {
        super(context, attrs);
    }

    public void setMaxHeight(int maxHeight) {
        if (this.maxHeight != maxHeight) {
            this.maxHeight = maxHeight;
            requestLayout();
        }
    }

    @Override
    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        if (maxHeight > 0) {
            heightMeasureSpec = MeasureSpec.makeMeasureSpec(
                    maxHeight, MeasureSpec.AT_MOST);
        }
        super.onMeasure(widthMeasureSpec, heightMeasureSpec);
    }
}
