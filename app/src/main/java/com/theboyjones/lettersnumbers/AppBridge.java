package com.theboyjones.lettersnumbers;

import android.app.Activity;
import android.content.Intent;
import android.os.CancellationSignal;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;

import androidx.credentials.Credential;
import androidx.credentials.CredentialManager;
import androidx.credentials.CredentialManagerCallback;
import androidx.credentials.CustomCredential;
import androidx.credentials.GetCredentialRequest;
import androidx.credentials.GetCredentialResponse;
import androidx.credentials.exceptions.GetCredentialCancellationException;
import androidx.credentials.exceptions.GetCredentialException;

import com.google.android.libraries.identity.googleid.GetSignInWithGoogleOption;
import com.google.android.libraries.identity.googleid.GoogleIdTokenCredential;

import org.json.JSONObject;

import java.util.concurrent.Executor;
import java.util.concurrent.Executors;

/** Google sign-in (Android Credential Manager) and the share sheet, for the game's online play. */
public class AppBridge {
    private final Activity activity;
    private final WebView web;
    private final Executor bg = Executors.newSingleThreadExecutor();

    AppBridge(Activity activity, WebView web) {
        this.activity = activity;
        this.web = web;
    }

    private void reply(String token, String error) {
        String js = "window.__googleResult&&window.__googleResult(" + (token == null ? "null" : JSONObject.quote(token)) + ","
                + (error == null ? "null" : JSONObject.quote(error)) + ")";
        web.post(() -> web.evaluateJavascript(js, null));
    }

    @JavascriptInterface
    public void signIn(final String webClientId, final String hashedNonce) {
        activity.runOnUiThread(() -> {
            try {
                GetSignInWithGoogleOption option = new GetSignInWithGoogleOption.Builder(webClientId).setNonce(hashedNonce).build();
                GetCredentialRequest request = new GetCredentialRequest.Builder().addCredentialOption(option).build();
                CredentialManager.create(activity).getCredentialAsync(activity, request, new CancellationSignal(), bg,
                        new CredentialManagerCallback<GetCredentialResponse, GetCredentialException>() {
                            @Override
                            public void onResult(GetCredentialResponse response) {
                                Credential c = response.getCredential();
                                if (c instanceof CustomCredential && GoogleIdTokenCredential.TYPE_GOOGLE_ID_TOKEN_CREDENTIAL.equals(c.getType())) {
                                    try {
                                        reply(GoogleIdTokenCredential.createFrom(((CustomCredential) c).getData()).getIdToken(), null);
                                    } catch (Throwable e) {
                                        reply(null, "Couldn't read the Google sign-in: " + e);
                                    }
                                } else {
                                    reply(null, "Unexpected sign-in type");
                                }
                            }

                            @Override
                            public void onError(GetCredentialException e) {
                                reply(null, e instanceof GetCredentialCancellationException ? "cancelled" : e.getClass().getSimpleName() + ": " + e.getMessage());
                            }
                        });
            } catch (Throwable e) {
                reply(null, "Sign-in error: " + e);
            }
        });
    }

    /** Colours of the strips behind the status bar and navigation bar, to match the game's skin. */
    @JavascriptInterface
    public void setBars(final String status, final String nav, final boolean lightIcons) {
        activity.runOnUiThread(() -> {
            try {
                if (MainActivity.topBar != null) MainActivity.topBar.setBackgroundColor(android.graphics.Color.parseColor(status));
                if (MainActivity.bottomBar != null) MainActivity.bottomBar.setBackgroundColor(android.graphics.Color.parseColor(nav));
                androidx.core.view.WindowInsetsControllerCompat c = androidx.core.view.WindowCompat.getInsetsController(activity.getWindow(), activity.getWindow().getDecorView());
                c.setAppearanceLightStatusBars(lightIcons);
                c.setAppearanceLightNavigationBars(lightIcons);
                web.setBackgroundColor(android.graphics.Color.parseColor(nav));
            } catch (Throwable ignored) { }
        });
    }

    /** A short buzz for taps, the clock and wins. */
    @JavascriptInterface
    public void vibrate(final String patternCsv) {
        try {
            String[] parts = patternCsv.split(",");
            long[] pattern = new long[parts.length + 1];
            for (int i = 0; i < parts.length; i++) pattern[i + 1] = Math.max(1, Math.min(1000, Long.parseLong(parts[i].trim())));
            android.os.Vibrator v;
            if (android.os.Build.VERSION.SDK_INT >= 31) {
                v = ((android.os.VibratorManager) activity.getSystemService(android.content.Context.VIBRATOR_MANAGER_SERVICE)).getDefaultVibrator();
            } else {
                v = (android.os.Vibrator) activity.getSystemService(android.content.Context.VIBRATOR_SERVICE);
            }
            if (v == null || !v.hasVibrator()) return;
            if (pattern.length == 2) v.vibrate(android.os.VibrationEffect.createOneShot(pattern[1], android.os.VibrationEffect.DEFAULT_AMPLITUDE));
            else v.vibrate(android.os.VibrationEffect.createWaveform(pattern, -1));
        } catch (Throwable ignored) { }
    }

    /** Turns on (or, with an empty user, off) the background check for friends' challenges. */
    @JavascriptInterface
    public void setNotify(final String user, final String key, final String url, final String apikey) {
        NotifyWorker.configure(activity, user, key, url, apikey);
        if (user != null && !user.isEmpty() && android.os.Build.VERSION.SDK_INT >= 33
                && activity.checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED
                && !activity.getSharedPreferences("notify", 0).getBoolean("asked", false)) {
            activity.getSharedPreferences("notify", 0).edit().putBoolean("asked", true).apply();
            activity.runOnUiThread(() -> activity.requestPermissions(new String[]{android.Manifest.permission.POST_NOTIFICATIONS}, 7));
        }
    }

    /** Error saved by the crash catcher in MainActivity, if the app crashed last time. Cleared once read. */
    @JavascriptInterface
    public String lastCrash() {
        android.content.SharedPreferences p = activity.getSharedPreferences("crash", 0);
        String c = p.getString("last", "");
        p.edit().remove("last").apply();
        return c;
    }

    @JavascriptInterface
    public void share(final String text) {
        activity.runOnUiThread(() -> {
            Intent send = new Intent(Intent.ACTION_SEND);
            send.setType("text/plain");
            send.putExtra(Intent.EXTRA_TEXT, text);
            activity.startActivity(Intent.createChooser(send, "Invite a friend"));
        });
    }
}
