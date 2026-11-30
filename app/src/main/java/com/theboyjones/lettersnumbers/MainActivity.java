package com.theboyjones.lettersnumbers;

import android.app.Activity;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.WindowManager;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.content.Intent;
import android.view.View;
import android.widget.LinearLayout;

import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.webkit.WebViewAssetLoader;

public class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private WebView web;
    private PresenterVoice voice;
    static View topBar, bottomBar;
    private boolean loaded;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        final Thread.UncaughtExceptionHandler previous = Thread.getDefaultUncaughtExceptionHandler();
        Thread.setDefaultUncaughtExceptionHandler((thread, error) -> {
            try {
                java.io.StringWriter sw = new java.io.StringWriter();
                error.printStackTrace(new java.io.PrintWriter(sw));
                String info = "Letters & Numbers " + BuildConfig.VERSION_NAME + " on " + android.os.Build.MANUFACTURER + " " + android.os.Build.MODEL
                        + ", Android " + android.os.Build.VERSION.RELEASE + "\n" + sw;
                getSharedPreferences("crash", 0).edit().putString("last", info.length() > 6000 ? info.substring(0, 6000) : info).commit();
            } catch (Throwable ignored) { }
            if (previous != null) previous.uncaughtException(thread, error);
        });
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        // edge to edge (required from Android 15): the page sits between two coloured strips sized to the system bars / keyboard
        WindowCompat.setDecorFitsSystemWindows(getWindow(), false);
        getWindow().setStatusBarColor(Color.TRANSPARENT);
        getWindow().setNavigationBarColor(Color.TRANSPARENT);
        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#021A2B"));
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        topBar = new View(this);
        bottomBar = new View(this);
        topBar.setBackgroundColor(Color.parseColor("#0E6B86"));
        bottomBar.setBackgroundColor(Color.parseColor("#021A2B"));
        root.addView(topBar, new LinearLayout.LayoutParams(-1, 0));
        root.addView(web, new LinearLayout.LayoutParams(-1, 0, 1f));
        root.addView(bottomBar, new LinearLayout.LayoutParams(-1, 0));
        setContentView(root);
        ViewCompat.setOnApplyWindowInsetsListener(root, (v, insets) -> {
            Insets bars = insets.getInsets(WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout());
            Insets ime = insets.getInsets(WindowInsetsCompat.Type.ime());
            topBar.getLayoutParams().height = bars.top;
            bottomBar.getLayoutParams().height = Math.max(bars.bottom, ime.bottom);
            root.setPadding(bars.left, 0, bars.right, 0);
            topBar.requestLayout();
            bottomBar.requestLayout();
            return WindowInsetsCompat.CONSUMED;
        });

        final WebViewAssetLoader loader = new WebViewAssetLoader.Builder()
                .setDomain(HOST)
                .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
                .addPathHandler("/phonevoice/", new WebViewAssetLoader.InternalStoragePathHandler(this, RexVoice.dir(this)))
                .build();

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setTextZoom(100);

        voice = new PresenterVoice(this, web);
        web.addJavascriptInterface(voice, "AndroidTTS");
        web.addJavascriptInterface(new AppBridge(this, web), "AndroidApp");
        web.addJavascriptInterface(new RexVoice(this, web), "AndroidRex");

        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                return loader.shouldInterceptRequest(request.getUrl());
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                loaded = true;
                openFromNotification();
                // Test hook for the emulator check on GitHub: start Google sign-in automatically
                if ("install".equals(getIntent().getStringExtra("autotest"))) {
                    view.postDelayed(() -> view.evaluateJavascript("window.AndroidRex&&AndroidRex.installVoices()", null), 3000);
                }
                String at = getIntent().getStringExtra("autotest");
                if ("voices".equals(at) || "voices-resume".equals(at)) {
                    final String fresh = "voices".equals(at) ? "true" : "false";
                    view.postDelayed(() -> view.evaluateJavascript("window.__testVoices&&window.__testVoices(" + fresh + ")", null), 3000);
                }
                if ("fitlog".equals(getIntent().getStringExtra("autotest"))) {
                    view.postDelayed(() -> view.evaluateJavascript("window.__fitLog&&window.__fitLog()", null), 6000);
                }
                if ("signin".equals(getIntent().getStringExtra("autotest"))) {
                    view.postDelayed(() -> view.evaluateJavascript("window.__autoSignIn&&window.__autoSignIn()", null), 4000);
                }
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri u = request.getUrl();
                return !HOST.equals(u.getHost());
            }
        });

        if (state != null) {
            web.restoreState(state);
        } else {
            web.loadUrl("https://" + HOST + "/assets/index.html");
        }
    }

    /** Opened by tapping a challenge notification: go to the online screen. */
    private void openFromNotification() {
        if (loaded && "online".equals(getIntent().getStringExtra("open"))) {
            getIntent().removeExtra("open");
            web.postDelayed(() -> web.evaluateJavascript("window.__openOnline&&window.__openOnline()", null), 800);
        }
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        openFromNotification();
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        web.evaluateJavascript("(window.appBack&&window.appBack())?'yes':'no'", value -> {
            if (!"\"yes\"".equals(value)) {
                MainActivity.super.onBackPressed();
            }
        });
    }

    @Override
    protected void onPause() {
        super.onPause();
        web.evaluateJavascript("window.__appPause&&window.__appPause()", null);
        web.onPause();
    }

    @Override
    protected void onDestroy() {
        if (voice != null) voice.shutdown();
        web.destroy();
        super.onDestroy();
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
    }
}
