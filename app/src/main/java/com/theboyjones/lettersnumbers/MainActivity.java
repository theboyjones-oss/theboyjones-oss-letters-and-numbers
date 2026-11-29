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

import androidx.webkit.WebViewAssetLoader;

public class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private WebView web;
    private PresenterVoice voice;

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

        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#0F2780"));
        setContentView(web);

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
                // Test hook for the emulator check on GitHub: start Google sign-in automatically
                if ("install".equals(getIntent().getStringExtra("autotest"))) {
                    view.postDelayed(() -> view.evaluateJavascript("window.AndroidRex&&AndroidRex.installVoices()", null), 3000);
                }
                String at = getIntent().getStringExtra("autotest");
                if ("voices".equals(at) || "voices-resume".equals(at)) {
                    final String fresh = "voices".equals(at) ? "true" : "false";
                    view.postDelayed(() -> view.evaluateJavascript("window.__testVoices&&window.__testVoices(" + fresh + ")", null), 3000);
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
