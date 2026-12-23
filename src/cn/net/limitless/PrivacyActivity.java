package cn.net.limitless;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.TextPaint;
import android.text.method.LinkMovementMethod;
import android.text.style.ClickableSpan;
import android.text.style.ForegroundColorSpan;
import android.text.style.LeadingMarginSpan;
import android.text.style.RelativeSizeSpan;
import android.text.style.StyleSpan;
import android.text.style.TypefaceSpan;
import android.view.View;
import android.view.Window;
import android.widget.TextView;
import android.widget.Toast;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Locale;

/**
 * 应用内协议阅读页：完全使用原生 TextView 渲染打包在 res/raw/ 下的
 * Markdown 协议正文（与「关于」页的 GPLv3 文本一样通过 openRawResource
 * 读取，不创建 WebView、不依赖网络与 WebView 文件策略），标题、引用、
 * 列表、表格与行内样式由 LegalMarkdown 解析后映射为 Spannable；
 * 协议中的链接点击后交给系统浏览器打开。
 */
public class PrivacyActivity extends Activity {

    static final String EXTRA_DOCUMENT = "legal_document";
    static final String DOCUMENT_PRIVACY = "privacy";
    static final String DOCUMENT_USER_AGREEMENT = "user_agreement";

    private TextView contentView;

    static void start(Activity activity, String document) {
        Intent intent = new Intent(activity, PrivacyActivity.class);
        intent.putExtra(EXTRA_DOCUMENT, document);
        activity.startActivity(intent);
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_privacy);
        applySystemBars();

        Intent intent = getIntent();
        String document = intent != null ? intent.getStringExtra(EXTRA_DOCUMENT) : null;
        boolean userAgreement = DOCUMENT_USER_AGREEMENT.equals(document);
        int documentRes = userAgreement
                ? R.raw.legal_user_agreement : R.raw.legal_privacy;
        int titleRes = userAgreement
                ? R.string.user_agreement_title : R.string.privacy_title;
        setTitle(titleRes);
        TextView pageTitle = findViewById(R.id.privacy_page_title);
        pageTitle.setText(titleRes);

        findViewById(R.id.privacy_back).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                goBack();
            }
        });

        contentView = findViewById(R.id.privacy_content);
        contentView.setMovementMethod(LinkMovementMethod.getInstance());
        contentView.setHighlightColor(Color.TRANSPARENT);
        contentView.setLinksClickable(true);

        String markdown;
        try {
            markdown = readDocument(documentRes);
        } catch (IOException e) {
            markdown = null;
        }
        if (markdown == null) {
            contentView.setText(R.string.legal_content_unavailable);
        } else {
            contentView.setText(renderDocument(markdown));
        }
    }

    private String readDocument(int resId) throws IOException {
        try (InputStream stream = getResources().openRawResource(resId)) {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buffer = new byte[4096];
            int read;
            while ((read = stream.read(buffer)) != -1) {
                out.write(buffer, 0, read);
            }
            return new String(out.toByteArray(), StandardCharsets.UTF_8);
        }
    }

    private CharSequence renderDocument(String markdown) {
        SpannableStringBuilder out = new SpannableStringBuilder();
        List<LegalMarkdown.Block> blocks = LegalMarkdown.parse(markdown);
        int ink = getColor(R.color.ink);
        int soft = getColor(R.color.ink_soft);
        List<List<LegalMarkdown.Inline>> tableHeader = null;
        LegalMarkdown.BlockType previousType = null;

        for (LegalMarkdown.Block block : blocks) {
            if (block.type == LegalMarkdown.BlockType.TABLE_ROW
                    && block.tableHeader) {
                tableHeader = block.cells;
                previousType = block.type;
                continue;
            }
            if (block.type != LegalMarkdown.BlockType.TABLE_ROW) {
                tableHeader = null;
            }
            if (out.length() > 0) {
                boolean tight = previousType == LegalMarkdown.BlockType.LIST_ITEM
                        && block.type == LegalMarkdown.BlockType.LIST_ITEM;
                out.append(tight ? "\n" : "\n\n");
            }

            switch (block.type) {
                case HEADING: {
                    int start = out.length();
                    appendInlines(out, block.inlines, ink, false);
                    int end = out.length();
                    if (end > start) {
                        float scale = block.headingLevel <= 1 ? 1.5f
                                : (block.headingLevel == 2 ? 1.22f : 1.06f);
                        out.setSpan(new RelativeSizeSpan(scale), start, end,
                                Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                        out.setSpan(new StyleSpan(Typeface.BOLD), start, end,
                                Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    }
                    break;
                }
                case PARAGRAPH:
                    appendInlines(out, block.inlines, ink, false);
                    break;
                case QUOTE: {
                    int start = out.length();
                    appendInlines(out, block.inlines, soft, false);
                    int end = out.length();
                    if (end > start) {
                        out.setSpan(new RelativeSizeSpan(0.92f), start, end,
                                Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    }
                    break;
                }
                case LIST_ITEM: {
                    int start = out.length();
                    out.append(block.listMarker).append(' ');
                    out.setSpan(new ForegroundColorSpan(soft), start, out.length(),
                            Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    appendInlines(out, block.inlines, ink, false);
                    int first = dp(18f) * block.indentLevel;
                    int rest = first + dp(18f);
                    out.setSpan(new LeadingMarginSpan.Standard(first, rest),
                            start, out.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    break;
                }
                case TABLE_ROW:
                    appendTableRow(out, block, tableHeader, ink, soft);
                    break;
                default:
                    break;
            }
            previousType = block.type;
        }
        return out;
    }

    private void appendTableRow(SpannableStringBuilder out,
                                LegalMarkdown.Block block,
                                List<List<LegalMarkdown.Inline>> header,
                                int ink, int soft) {
        if (header == null || header.isEmpty()) {
            for (int col = 0; col < block.cells.size(); col++) {
                if (col > 0) {
                    out.append("  |  ");
                }
                appendInlines(out, block.cells.get(col), ink, false);
            }
            return;
        }
        for (int col = 0; col < block.cells.size(); col++) {
            if (col > 0) {
                out.append('\n');
            }
            if (col < header.size()) {
                String label = inlinePlain(header.get(col));
                if (!label.isEmpty()) {
                    int start = out.length();
                    out.append(label).append('：');
                    out.setSpan(new StyleSpan(Typeface.BOLD), start, out.length(),
                            Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    out.setSpan(new ForegroundColorSpan(soft), start, out.length(),
                            Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                }
            }
            appendInlines(out, block.cells.get(col), ink, false);
        }
    }

    private void appendInlines(SpannableStringBuilder out,
                               List<LegalMarkdown.Inline> inlines,
                               int color, boolean forceBold) {
        for (LegalMarkdown.Inline inline : inlines) {
            int start = out.length();
            out.append(inline.text);
            int end = out.length();
            if (end == start) {
                continue;
            }
            out.setSpan(new ForegroundColorSpan(color), start, end,
                    Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            if (inline.bold || forceBold) {
                out.setSpan(new StyleSpan(Typeface.BOLD), start, end,
                        Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            }
            if (inline.code) {
                out.setSpan(new TypefaceSpan("monospace"), start, end,
                        Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                out.setSpan(new RelativeSizeSpan(0.92f), start, end,
                        Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            }
            if (inline.linkUrl != null) {
                out.setSpan(new StyleSpan(Typeface.BOLD), start, end,
                        Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                out.setSpan(new LinkSpan(inline.linkUrl), start, end,
                        Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            }
        }
    }

    private static String inlinePlain(List<LegalMarkdown.Inline> inlines) {
        StringBuilder builder = new StringBuilder();
        for (LegalMarkdown.Inline inline : inlines) {
            builder.append(inline.text);
        }
        return builder.toString();
    }

    private final class LinkSpan extends ClickableSpan {
        private final String url;

        LinkSpan(String url) {
            this.url = url;
        }

        @Override
        public void onClick(View widget) {
            Haptics.play(PrivacyActivity.this, Haptics.LINK);
            openLink(url);
        }

        @Override
        public void updateDrawState(TextPaint ds) {
            ds.setUnderlineText(false);
        }
    }

    private void openLink(String url) {
        String siteUrl = MainActivity.normalizeSiteUrl(url);
        if (siteUrl != null) {
            MainActivity.openUrlInApp(this, siteUrl);
            overridePendingTransition(android.R.anim.fade_in, android.R.anim.fade_out);
            return;
        }
        openExternal(url);
    }

    private void openExternal(String url) {
        if (url == null || url.isEmpty()) {
            return;
        }
        Uri uri = Uri.parse(url);
        String scheme = uri.getScheme();
        if (scheme == null) {
            return;
        }
        scheme = scheme.toLowerCase(Locale.ROOT);
        if (!"http".equals(scheme) && !"https".equals(scheme)
                && !"mailto".equals(scheme)) {
            return;
        }
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, uri));
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, R.string.no_app_for_link, Toast.LENGTH_SHORT).show();
        } catch (RuntimeException e) {
            Toast.makeText(this, R.string.no_app_for_link, Toast.LENGTH_SHORT).show();
        }
    }

    private void goBack() {
        Haptics.play(this, Haptics.NAV_BACK);
        finish();
    }

    private int dp(float value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private void applySystemBars() {
        Window window = getWindow();
        int color = getColor(R.color.splash_bg);
        window.setStatusBarColor(color);
        window.setNavigationBarColor(color);
        int flags = window.getDecorView().getSystemUiVisibility();
        flags |= View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
        flags |= View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
        window.getDecorView().setSystemUiVisibility(flags);
    }

    @Override
    public void onBackPressed() {
        goBack();
    }

    @Override
    protected void onResume() {
        super.onResume();
        Haptics.setAnchor(getWindow().getDecorView());
    }
}
