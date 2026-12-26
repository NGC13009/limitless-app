package cn.net.limitless;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.graphics.Typeface;
import android.net.Uri;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.TextPaint;
import android.text.style.ClickableSpan;
import android.text.style.StyleSpan;
import android.view.View;
import android.widget.Toast;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;

/**
 * 关于对话框。文本来自资源，因此页脚、网站 URL 和版权行只有一个来源；
 * 版本号从打包的清单文件读取。可点击的标签会打开内置的 GPLv3 文本、
 * 组件列表与系统浏览器中的官网链接，以及复制网站 URL。
 */
final class AboutDialog {

    private AboutDialog() {
    }

    static void show(final Activity activity) {
        final int linkColor = activity.getColor(R.color.ink);
        SpannableStringBuilder content = new SpannableStringBuilder();
        content.append(activity.getString(R.string.about_version,
                        AppInfo.versionName(activity)))
                .append("\n\n")
                .append(activity.getString(R.string.about_intro)).append("\n")
                .append(activity.getString(R.string.about_developed)).append("\n")
                .append(activity.getString(R.string.about_freedom)).append("\n")
                .append(activity.getString(R.string.about_license_prefix));
        appendLink(content, activity.getString(R.string.license_gpl3_title),
                linkColor, new Runnable() {
                    @Override
                    public void run() {
                        Haptics.play(activity, Haptics.LINK);
                        showGpl3(activity);
                    }
                });
        content.append("\n")
                .append(activity.getString(R.string.about_components_prefix));
        appendLink(content, activity.getString(R.string.about_components_title),
                linkColor, new Runnable() {
                    @Override
                    public void run() {
                        Haptics.play(activity, Haptics.LINK);
                        showComponents(activity);
                    }
                });
        content.append("\n\n")
                .append(activity.getString(R.string.app_copyright)).append("\n")
                .append(activity.getString(R.string.about_official_prefix));
        appendLink(content, activity.getString(R.string.about_official_url), linkColor,
                new Runnable() {
                    @Override
                    public void run() {
                        Haptics.play(activity, Haptics.LINK);
                        openExternal(activity,
                                activity.getString(R.string.about_official_url));
                    }
                });
        content.append("\n");
        appendLink(content, activity.getString(R.string.app_url), linkColor,
                new Runnable() {
                    @Override
                    public void run() {
                        copyWebsiteUrl(activity);
                    }
                });

        new LimitlessDialog.Builder(activity)
                .setTitle(R.string.about_title)
                .setMessage(content)
                .setPositiveButton(R.string.about_close, (d, which) ->
                        Haptics.play(activity, Haptics.TAP))
                .show();
    }

    private static void appendLink(SpannableStringBuilder builder, String label,
                                   int color, final Runnable action) {
        int start = builder.length();
        builder.append(label);
        builder.setSpan(new StyleSpan(Typeface.BOLD), start, builder.length(),
                Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        builder.setSpan(new ClickableSpan() {
            @Override
            public void onClick(View widget) {
                action.run();
            }

            @Override
            public void updateDrawState(TextPaint ds) {
                ds.setColor(color);
                ds.setUnderlineText(false);
            }
        }, start, builder.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
    }

    private static void showGpl3(Activity activity) {
        String text;
        try {
            text = readRawText(activity, R.raw.gpl3);
        } catch (Exception e) {
            text = "";
        }
        new LimitlessDialog.Builder(activity)
                .setTitle(R.string.license_gpl3_title)
                .setMessage(text)
                .setPositiveButton(R.string.about_close, (d, which) ->
                        Haptics.play(activity, Haptics.TAP))
                .show();
    }

    private static String readRawText(Activity activity, int resId) throws Exception {
        StringBuilder builder = new StringBuilder();
        try (InputStream in = activity.getResources().openRawResource(resId);
             BufferedReader reader = new BufferedReader(
                     new InputStreamReader(in, StandardCharsets.UTF_8))) {
            String line;
            while ((line = reader.readLine()) != null) {
                builder.append(line).append('\n');
            }
        }
        return builder.toString();
    }

    private static void showComponents(Activity activity) {
        new LimitlessDialog.Builder(activity)
                .setTitle(R.string.about_components_title)
                .setMessage(R.string.about_components_empty)
                .setPositiveButton(R.string.about_close, (d, which) ->
                        Haptics.play(activity, Haptics.TAP))
                .show();
    }

    private static void openExternal(Activity activity, String url) {
        try {
            activity.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
        } catch (Exception e) {
            Toast.makeText(activity, R.string.no_app_for_link, Toast.LENGTH_SHORT).show();
        }
    }

    private static void copyWebsiteUrl(Activity activity) {
        ClipboardManager clipboard = (ClipboardManager) activity
                .getSystemService(Context.CLIPBOARD_SERVICE);
        if (clipboard == null) {
            return;
        }
        clipboard.setPrimaryClip(ClipData.newPlainText(
                activity.getString(R.string.app_name),
                activity.getString(R.string.app_url)));
        Haptics.play(activity, Haptics.SUCCESS);
        Toast.makeText(activity, R.string.about_url_copied, Toast.LENGTH_SHORT).show();
    }
}
