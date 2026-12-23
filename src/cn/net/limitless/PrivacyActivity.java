package cn.net.limitless;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Bitmap;
import android.net.Uri;
import android.net.http.SslError;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.Window;
import android.webkit.CookieManager;
import android.webkit.SslErrorHandler;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

import java.io.IOException;
import java.io.InputStream;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/**
 * 应用内协议阅读页：通过合成 HTTPS 地址加载打包在 assets/legal/ 下的离线
 * 静态页面（由 WebViewClient 拦截请求直接读取 assets，不访问网络，避免
 * 依赖 WebView 对 file:// 的访问策略），也不触碰主 WebView。首次运行时的
 * 同意对话框可以继续留在其后方，用户可以直接返回选择同意或拒绝。
 */
public class PrivacyActivity extends Activity {

    static final String EXTRA_DOCUMENT = "legal_document";
    static final String DOCUMENT_PRIVACY = "privacy";
    static final String DOCUMENT_USER_AGREEMENT = "user_agreement";

    private static final String LEGAL_HOST = "legal.limitless.local";
    private static final String PRIVACY_PAGE_URL =
            "https://legal.limitless.local/privacy.html";
    private static final String USER_AGREEMENT_PAGE_URL =
            "https://legal.limitless.local/user-agreement.html";

    private WebView webView;
    private ProgressBar progressBar;
    private View errorView;
    private TextView errorMessageView;
    private String pageUrl = PRIVACY_PAGE_URL;
    private String failedUrl = PRIVACY_PAGE_URL;
    private boolean loadFailed;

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
        pageUrl = userAgreement ? USER_AGREEMENT_PAGE_URL : PRIVACY_PAGE_URL;
        failedUrl = pageUrl;
        int titleRes = userAgreement
                ? R.string.user_agreement_title : R.string.privacy_title;
        setTitle(titleRes);

        webView = findViewById(R.id.privacy_webview);
        progressBar = findViewById(R.id.privacy_progress);
        errorView = findViewById(R.id.privacy_error);
        errorMessageView = findViewById(R.id.privacy_error_message);
        TextView pageTitle = findViewById(R.id.privacy_page_title);
        pageTitle.setText(titleRes);

        findViewById(R.id.privacy_back).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                goBack();
            }
        });
        findViewById(R.id.privacy_retry).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(PrivacyActivity.this, Haptics.TAP);
                retryLoad();
            }
        });

        configureWebView();
        webView.loadUrl(pageUrl);
    }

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
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        settings.setSupportMultipleWindows(false);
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
        WebHaptics.attach(webView, this);

        webView.setBackgroundColor(getColor(R.color.splash_bg));
        webView.setOverScrollMode(View.OVER_SCROLL_NEVER);
        webView.setSaveEnabled(false);
        webView.setWebViewClient(new PrivacyClient());
        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onProgressChanged(WebView view, int newProgress) {
                progressBar.setProgress(Math.max(0, Math.min(100, newProgress)));
            }
        });
    }

    private void goBack() {
        Haptics.play(this, Haptics.NAV_BACK);
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            finish();
        }
    }

    private void showError(String message) {
        Haptics.play(this, Haptics.ERROR);
        progressBar.setVisibility(View.GONE);
        errorMessageView.setText(message);
        errorView.setVisibility(View.VISIBLE);
    }

    private void retryLoad() {
        String target = failedUrl != null && !failedUrl.isEmpty() ? failedUrl : pageUrl;
        errorView.setVisibility(View.GONE);
        loadFailed = false;
        progressBar.setProgress(0);
        progressBar.setVisibility(View.VISIBLE);
        webView.loadUrl(target);
    }

    private boolean handleUrl(WebView view, String url, boolean hasGesture) {
        if (url == null || url.isEmpty()) {
            return false;
        }
        Uri uri = Uri.parse(url);
        String scheme = uri.getScheme();
        if (scheme == null) {
            return false;
        }
        scheme = scheme.toLowerCase(Locale.ROOT);

        if ("http".equals(scheme) || "https".equals(scheme)) {
            if (assetPathForUrl(uri) != null) {
                // 内置协议页的合成 HTTPS 地址始终交给 WebView（由 shouldInterceptRequest 提供内容）。
                return false;
            }
            if (isSiteHost(uri.getHost())) {
                // 在线版本链接留在本页 WebView 内查看，保持应用内浏览与返回栈。
                String target = "http".equals(scheme)
                        ? uri.buildUpon().scheme("https").build().toString()
                        : url;
                if (view != null) {
                    view.loadUrl(target);
                }
                return true;
            }
            openExternal(url);
            return true;
        }
        if ("mailto".equals(scheme)) {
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

    private void openExternal(String url) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
        } catch (Exception e) {
            Toast.makeText(this, R.string.no_app_for_link, Toast.LENGTH_SHORT).show();
        }
    }

    private static boolean isSiteHost(String host) {
        if (host == null) {
            return false;
        }
        host = host.toLowerCase(Locale.ROOT);
        return host.equals("limitless.net.cn") || host.endsWith(".limitless.net.cn");
    }

    private static String assetPathForUrl(Uri uri) {
        if (uri == null || !"https".equalsIgnoreCase(uri.getScheme())
                || !LEGAL_HOST.equalsIgnoreCase(uri.getHost())) {
            return null;
        }
        String path = uri.getPath();
        if ("/privacy.html".equals(path)) {
            return "legal/privacy.html";
        }
        if ("/user-agreement.html".equals(path)) {
            return "legal/user-agreement.html";
        }
        return null;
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
        if (webView != null) {
            webView.onResume();
        }
    }

    @Override
    protected void onPause() {
        if (webView != null) {
            webView.onPause();
        }
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        if (webView != null) {
            webView.stopLoading();
            webView.setWebChromeClient(null);
            webView.setWebViewClient(new WebViewClient());
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }

    private class PrivacyClient extends WebViewClient {

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            if (request == null || request.getUrl() == null) {
                return null;
            }
            String assetPath = assetPathForUrl(request.getUrl());
            if (assetPath == null) {
                return null;
            }
            try {
                InputStream stream = PrivacyActivity.this.getAssets().open(assetPath);
                Map<String, String> headers = new HashMap<>();
                headers.put("Cache-Control", "no-store");
                headers.put("Content-Type", "text/html; charset=utf-8");
                return new WebResourceResponse("text/html", "utf-8", 200, "OK",
                        headers, stream);
            } catch (IOException e) {
                return null;
            }
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            if (request == null || request.getUrl() == null || !request.isForMainFrame()) {
                return false;
            }
            return handleUrl(view, request.getUrl().toString(), request.hasGesture());
        }

        @Override
        public void onPageStarted(WebView view, String url, Bitmap favicon) {
            failedUrl = url;
            loadFailed = false;
            errorView.setVisibility(View.GONE);
            progressBar.setVisibility(View.VISIBLE);
        }

        @Override
        public void onPageFinished(WebView view, String url) {
            if (url != null) {
                failedUrl = url;
            }
            WebHaptics.install(view);
            if (!loadFailed) {
                progressBar.setVisibility(View.GONE);
            }
        }

        @Override
        public void onPageCommitVisible(WebView view, String url) {
            WebHaptics.install(view);
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
            if (request != null && !request.isForMainFrame()) {
                return;
            }
            loadFailed = true;
            failedUrl = request != null && request.getUrl() != null
                    ? request.getUrl().toString() : failedUrl;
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
            showError(getString(messageRes));
        }

        @Override
        public void onReceivedSslError(WebView view, SslErrorHandler handler, SslError error) {
            handler.cancel();
            loadFailed = true;
            if (error != null && error.getUrl() != null) {
                failedUrl = error.getUrl();
            }
            showError(getString(R.string.error_ssl));
        }
    }
}
