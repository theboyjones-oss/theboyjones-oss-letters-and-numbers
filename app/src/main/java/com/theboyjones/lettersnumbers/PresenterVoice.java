package com.theboyjones.lettersnumbers;

import android.content.Context;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/** Fallback voices for any line that has no pre-made clip: the phone's own British English voices. */
public class PresenterVoice implements TextToSpeech.OnInitListener {
    private final WebView web;
    private final TextToSpeech tts;
    private boolean ready = false;
    private Voice rex, nina;

    PresenterVoice(Context ctx, WebView web) {
        this.web = web;
        this.tts = new TextToSpeech(ctx, this);
    }

    @Override
    public void onInit(int status) {
        if (status != TextToSpeech.SUCCESS) return;
        tts.setLanguage(Locale.UK);
        List<Voice> gb = new ArrayList<>();
        try {
            for (Voice v : tts.getVoices()) {
                Locale l = v.getLocale();
                if ("en".equals(l.getLanguage()) && "GB".equals(l.getCountry()) && !v.isNetworkConnectionRequired()) gb.add(v);
            }
        } catch (Exception ignored) { }
        gb.sort((a, b) -> a.getName().compareTo(b.getName()));
        rex = find(gb, new String[]{"rjs", "gbd", "gbb", "male"});
        nina = find(gb, new String[]{"gba", "gbc", "gbg", "fis", "female"});
        if (rex == null && !gb.isEmpty()) rex = gb.get(0);
        if (nina == null && !gb.isEmpty()) nina = gb.get(Math.min(1, gb.size() - 1));
        tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
            @Override public void onStart(String id) { }
            @Override public void onDone(String id) { done(); }
            @Override public void onError(String id) { done(); }
            @Override public void onStop(String id, boolean interrupted) { done(); }
        });
        ready = true;
    }

    private static Voice find(List<Voice> list, String[] keys) {
        for (String k : keys)
            for (Voice v : list)
                if (v.getName().toLowerCase(Locale.ROOT).contains(k)
                        && !(k.equals("male") && v.getName().toLowerCase(Locale.ROOT).contains("female"))) return v;
        return null;
    }

    private void done() {
        web.post(() -> web.evaluateJavascript("window.__ttsDone&&window.__ttsDone()", null));
    }

    @JavascriptInterface
    public void speak(String text, String who) {
        if (!ready) { done(); return; }
        boolean isRex = "rex".equals(who);
        Voice v = isRex ? rex : nina;
        if (v != null) tts.setVoice(v);
        tts.setPitch(isRex ? 0.9f : 1.1f);
        tts.setSpeechRate(1.0f);
        tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "line");
    }

    @JavascriptInterface
    public void stop() {
        if (ready) tts.stop();
    }

    void shutdown() {
        tts.shutdown();
    }
}
