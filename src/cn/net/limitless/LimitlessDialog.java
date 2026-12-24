package cn.net.limitless;

import android.app.Activity;
import android.app.Dialog;
import android.content.Context;
import android.content.DialogInterface;
import android.graphics.Color;
import android.graphics.drawable.ColorDrawable;
import android.text.Spanned;
import android.text.method.LinkMovementMethod;
import android.util.DisplayMetrics;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

/**
 * Limitless 卡片风格弹窗：白底、14dp 圆角、1dp 近黑描边，标题在左上、正文可滚动、
 * 底部为深色实心圆角按钮（#1E1E1E 底、#EFEFEF 字）。应用内弹窗统一走这个实现，
 * 避免退回原生 AlertDialog 外观。
 */
final class LimitlessDialog {

    static final int BUTTON_POSITIVE = DialogInterface.BUTTON_POSITIVE;
    static final int BUTTON_NEGATIVE = DialogInterface.BUTTON_NEGATIVE;
    static final int BUTTON_NEUTRAL = DialogInterface.BUTTON_NEUTRAL;

    private static final float WINDOW_WIDTH_RATIO = 0.92f;
    private static final int MAX_WIDTH_DP = 560;
    private static final float DIM_AMOUNT = 0.42f;
    private static final float MAX_BODY_HEIGHT_RATIO = 0.62f;
    private static final int TITLE_BODY_GAP_DP = 12;
    private static final int BUTTON_GAP_DP = 10;

    private final Dialog dialog;
    private final TextView positiveButton;
    private final TextView negativeButton;
    private final TextView neutralButton;

    static final class Builder {
        private final Activity activity;
        private CharSequence title;
        private CharSequence message;
        private View content;
        private CharSequence positiveText;
        private CharSequence negativeText;
        private CharSequence neutralText;
        private DialogInterface.OnClickListener positiveListener;
        private DialogInterface.OnClickListener negativeListener;
        private DialogInterface.OnClickListener neutralListener;
        private DialogInterface.OnCancelListener cancelListener;
        private boolean cancelable = true;
        private boolean canceledOnTouchOutside = true;

        Builder(Activity activity) {
            this.activity = activity;
        }

        Builder setTitle(int titleRes) {
            return setTitle(activity.getText(titleRes));
        }

        Builder setTitle(CharSequence title) {
            this.title = title;
            return this;
        }

        Builder setMessage(int messageRes) {
            return setMessage(activity.getText(messageRes));
        }

        Builder setMessage(CharSequence message) {
            this.message = message;
            return this;
        }

        Builder setView(View view) {
            this.content = view;
            return this;
        }

        Builder setPositiveButton(int textRes, DialogInterface.OnClickListener listener) {
            this.positiveText = activity.getText(textRes);
            this.positiveListener = listener;
            return this;
        }

        Builder setNegativeButton(int textRes, DialogInterface.OnClickListener listener) {
            this.negativeText = activity.getText(textRes);
            this.negativeListener = listener;
            return this;
        }

        Builder setNeutralButton(int textRes, DialogInterface.OnClickListener listener) {
            this.neutralText = activity.getText(textRes);
            this.neutralListener = listener;
            return this;
        }

        Builder setCancelable(boolean cancelable) {
            this.cancelable = cancelable;
            return this;
        }

        Builder setCanceledOnTouchOutside(boolean canceledOnTouchOutside) {
            this.canceledOnTouchOutside = canceledOnTouchOutside;
            return this;
        }

        Builder setOnCancelListener(DialogInterface.OnCancelListener listener) {
            this.cancelListener = listener;
            return this;
        }

        LimitlessDialog create() {
            return new LimitlessDialog(this);
        }

        LimitlessDialog show() {
            LimitlessDialog result = create();
            result.show();
            return result;
        }
    }

    private LimitlessDialog(final Builder builder) {
        Activity activity = builder.activity;
        dialog = new Dialog(activity);
        dialog.requestWindowFeature(Window.FEATURE_NO_TITLE);
        View root = LayoutInflater.from(activity).inflate(R.layout.dialog_card, null);
        dialog.setContentView(root);

        TextView titleView = root.findViewById(R.id.dialog_card_title);
        MaxHeightScrollView scrollView = root.findViewById(R.id.dialog_card_scroll);
        TextView messageView = root.findViewById(R.id.dialog_card_message);
        FrameLayout contentContainer = root.findViewById(R.id.dialog_card_content);
        LinearLayout buttonRow = root.findViewById(R.id.dialog_card_buttons);
        positiveButton = root.findViewById(R.id.dialog_card_positive);
        negativeButton = root.findViewById(R.id.dialog_card_negative);
        neutralButton = root.findViewById(R.id.dialog_card_neutral);

        DisplayMetrics metrics = activity.getResources().getDisplayMetrics();
        scrollView.setMaxHeight(Math.round(metrics.heightPixels * MAX_BODY_HEIGHT_RATIO));

        boolean hasTitle = !isEmpty(builder.title);
        if (hasTitle) {
            titleView.setText(builder.title);
            titleView.setVisibility(View.VISIBLE);
        }
        boolean hasMessage = !isEmpty(builder.message);
        if (hasMessage) {
            messageView.setText(builder.message);
            if (builder.message instanceof Spanned) {
                // 关于/备案等富文本内的 ClickableSpan 需要 LinkMovementMethod 才能点击。
                messageView.setMovementMethod(LinkMovementMethod.getInstance());
                messageView.setHighlightColor(Color.TRANSPARENT);
            }
            messageView.setVisibility(View.VISIBLE);
        }
        if (builder.content != null) {
            contentContainer.addView(builder.content, new FrameLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT));
            contentContainer.setVisibility(View.VISIBLE);
        }
        if (hasMessage || builder.content != null) {
            if (hasTitle) {
                LinearLayout.LayoutParams params =
                        (LinearLayout.LayoutParams) scrollView.getLayoutParams();
                params.topMargin = dp(activity, TITLE_BODY_GAP_DP);
                scrollView.setLayoutParams(params);
            }
        } else {
            scrollView.setVisibility(View.GONE);
        }

        configureButton(positiveButton, builder.positiveText,
                builder.positiveListener, BUTTON_POSITIVE);
        configureButton(negativeButton, builder.negativeText,
                builder.negativeListener, BUTTON_NEGATIVE);
        configureButton(neutralButton, builder.neutralText,
                builder.neutralListener, BUTTON_NEUTRAL);
        arrangeButtons(buttonRow);
        boolean hasButtons = positiveButton.getVisibility() == View.VISIBLE
                || negativeButton.getVisibility() == View.VISIBLE
                || neutralButton.getVisibility() == View.VISIBLE;
        buttonRow.setVisibility(hasButtons ? View.VISIBLE : View.GONE);

        dialog.setCancelable(builder.cancelable);
        dialog.setCanceledOnTouchOutside(
                builder.cancelable && builder.canceledOnTouchOutside);
        if (builder.cancelListener != null) {
            dialog.setOnCancelListener(builder.cancelListener);
        }
        Window window = dialog.getWindow();
        if (window != null) {
            window.setBackgroundDrawable(new ColorDrawable(Color.TRANSPARENT));
            window.addFlags(WindowManager.LayoutParams.FLAG_DIM_BEHIND);
            window.setDimAmount(DIM_AMOUNT);
        }
    }

    private static boolean isEmpty(CharSequence text) {
        return text == null || text.length() == 0;
    }

    private static int dp(Context context, float value) {
        return Math.round(value * context.getResources().getDisplayMetrics().density);
    }

    private void configureButton(TextView button, CharSequence text,
                                 final DialogInterface.OnClickListener listener,
                                 final int which) {
        if (isEmpty(text)) {
            button.setVisibility(View.GONE);
            return;
        }
        button.setText(text);
        button.setVisibility(View.VISIBLE);
        button.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                if (listener != null) {
                    listener.onClick(dialog, which);
                }
                if (dialog.isShowing()) {
                    dialog.dismiss();
                }
            }
        });
    }

    /**
     * 1–2 个按钮横向等宽排列；3 个按钮（更新弹窗的忽略/关闭/更新）在三等分宽度下
     * 无法容纳“忽略这次更新”，改为纵向整行排列。可见按钮之间保留 10dp 间距。
     */
    private void arrangeButtons(LinearLayout buttonRow) {
        TextView[] buttons = {neutralButton, negativeButton, positiveButton};
        int visibleCount = 0;
        for (TextView button : buttons) {
            if (button.getVisibility() == View.VISIBLE) {
                visibleCount++;
            }
        }
        boolean stacked = visibleCount > 2;
        buttonRow.setOrientation(stacked ? LinearLayout.VERTICAL : LinearLayout.HORIZONTAL);
        int gap = dp(buttonRow.getContext(), BUTTON_GAP_DP);
        boolean first = true;
        for (TextView button : buttons) {
            if (button.getVisibility() != View.VISIBLE) {
                continue;
            }
            LinearLayout.LayoutParams params =
                    (LinearLayout.LayoutParams) button.getLayoutParams();
            params.height = ViewGroup.LayoutParams.WRAP_CONTENT;
            if (stacked) {
                params.width = ViewGroup.LayoutParams.MATCH_PARENT;
                params.weight = 0f;
                params.setMarginStart(0);
                params.topMargin = first ? 0 : gap;
            } else {
                params.width = 0;
                params.weight = 1f;
                params.setMarginStart(first ? 0 : gap);
                params.topMargin = 0;
            }
            button.setLayoutParams(params);
            first = false;
        }
    }

    void show() {
        dialog.show();
        Window window = dialog.getWindow();
        if (window != null) {
            DisplayMetrics metrics = dialog.getContext().getResources().getDisplayMetrics();
            int width = Math.min(Math.round(metrics.widthPixels * WINDOW_WIDTH_RATIO),
                    dp(dialog.getContext(), MAX_WIDTH_DP));
            window.setLayout(width, ViewGroup.LayoutParams.WRAP_CONTENT);
        }
    }

    void dismiss() {
        dialog.dismiss();
    }

    boolean isShowing() {
        return dialog.isShowing();
    }

    TextView getButton(int which) {
        if (which == BUTTON_POSITIVE) {
            return positiveButton;
        }
        if (which == BUTTON_NEGATIVE) {
            return negativeButton;
        }
        if (which == BUTTON_NEUTRAL) {
            return neutralButton;
        }
        return null;
    }

    void setCanceledOnTouchOutside(boolean canceledOnTouchOutside) {
        dialog.setCanceledOnTouchOutside(canceledOnTouchOutside);
    }

    void setCancelable(boolean cancelable) {
        dialog.setCancelable(cancelable);
    }

    void setOnCancelListener(DialogInterface.OnCancelListener listener) {
        dialog.setOnCancelListener(listener);
    }

    Window getWindow() {
        return dialog.getWindow();
    }
}
