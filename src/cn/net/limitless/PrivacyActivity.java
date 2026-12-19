package cn.net.limitless;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Color;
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
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

import java.util.Locale;

/**
 * 应用内隐私政策阅读页。打开此页面不会触碰主 WebView，因此首次运行时的
 * 同意对话框可以继续留在其后方，用户可以直接返回选择同意或拒绝。
 */
public class PrivacyActivity extends Activity {

    static final String PAGE_URL = "https://limitless.net.cn/?p=37";

    private WebView webView;
    private ProgressBar progressBar;
    private View errorView;
    private TextView errorMessageView;
    private String failedUrl = PAGE_URL;
    private boolean loadFailed;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_privacy);
        applySystemBars();

        webView = findViewById(R.id.privacy_webview);
        progressBar = findViewById(R.id.privacy_progress);
        errorView = findViewById(R.id.privacy_error);
        errorMessageView = findViewById(R.id.privacy_error_message);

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
        webView.loadUrl(PAGE_URL);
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

        webView.setBackgroundColor(Color.WHITE);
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
        String target = failedUrl != null && !failedUrl.isEmpty() ? failedUrl : PAGE_URL;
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
            if (isSiteHost(uri.getHost())) {
                if ("http".equals(scheme)) {
                    view.loadUrl(uri.buildUpon().scheme("https").build().toString());
                    return true;
                }
                return false;
            }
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
