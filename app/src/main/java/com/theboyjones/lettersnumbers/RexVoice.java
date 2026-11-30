package com.theboyjones.lettersnumbers;

import android.content.Context;
import android.os.Bundle;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.util.Locale;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * Rex and Nina in BookTalk voices built on the phone's own British voices, pitched and paced as
 * BookTalk's Voice Tuner does it, with the same warmth (low-shelf) filter from BookTalk's sound studio.
 * Each line is recorded once on the phone into files/phonevoice/<id>.wav and then played like the
 * other clips. A presenter whose voice isn't on this phone keeps their built-in clips.
 */
public class RexVoice {
    private final Context ctx;
    private final WebView web;
    private volatile boolean busy = false;

    RexVoice(Context ctx, WebView web) {
        this.ctx = ctx;
        this.web = web;
    }

    static File dir(Context c) {
        File d = new File(c.getFilesDir(), "phonevoice");
        d.mkdirs();
        return d;
    }

    private void send(JSONObject o) {
        final String js = "window.__rexVoice&&window.__rexVoice(" + o + ")";
        web.post(() -> web.evaluateJavascript(js, null));
    }

    /** lines: [{id,who,text}], settings: {rex:{voice,pitch,rate,warmth}, nina:{...}}. Replies through window.__rexVoice(...). */
    @JavascriptInterface
    public void prepare(final String linesJson, final String settingsJson) {
        if (busy) return;
        busy = true;
        new Thread(() -> {
            TextToSpeech tts = null;
            try {
                JSONArray lines = new JSONArray(linesJson);
                JSONObject set = new JSONObject(settingsJson);
                File out = dir(ctx);
                String stamp = Integer.toHexString((linesJson + settingsJson).hashCode());
                File done = new File(out, "ready-" + stamp);
                if (done.exists()) { reply(true, lines, null); return; }

                final CountDownLatch init = new CountDownLatch(1);
                final int[] status = {TextToSpeech.ERROR};
                boolean google = false;
                try { ctx.getPackageManager().getPackageInfo("com.google.android.tts", 0); google = true; } catch (Exception ignored) { }
                // always use Google's engine when it's installed (the voices live there), whatever the phone's default is
                tts = google ? new TextToSpeech(ctx, s -> { status[0] = s; init.countDown(); }, "com.google.android.tts")
                             : new TextToSpeech(ctx, s -> { status[0] = s; init.countDown(); });
                if (!init.await(20, TimeUnit.SECONDS) || status[0] != TextToSpeech.SUCCESS) { reply(false, null, "no-tts"); return; }
                java.util.HashMap<String, Voice> voices = new java.util.HashMap<>();
                java.util.Iterator<String> who = set.keys();
                while (who.hasNext()) {
                    String w = who.next(), name = set.getJSONObject(w).getString("voice");
                    Voice found = null;
                    try {
                        for (Voice v : tts.getVoices()) {
                            boolean installed = v.getFeatures() == null || !v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED);
                            // "*" (used by the emulator test) = any installed English voice on the phone
                            if (v.getName().equalsIgnoreCase(name) || ("*".equals(name) && installed && !v.isNetworkConnectionRequired() && "en".equals(v.getLocale().getLanguage()))) { found = v; break; }
                        }
                    } catch (Exception ignored) { }
                    if (found != null && !(found.getFeatures() != null && found.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED))) voices.put(w, found);
                }
                if (voices.isEmpty()) { reply(false, null, "voice-missing"); return; }
                final java.util.concurrent.ConcurrentHashMap<String, CountDownLatch> waits = new java.util.concurrent.ConcurrentHashMap<>();
                tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                    @Override public void onStart(String id) { }
                    @Override public void onDone(String id) { CountDownLatch l = waits.get(id); if (l != null) l.countDown(); }
                    @Override public void onError(String id) { CountDownLatch l = waits.get(id); if (l != null) l.countDown(); }
                });
                // keep finished recordings (so an interrupted run carries on); start afresh only if the voice settings changed
                File setMark = new File(out, "settings-" + Integer.toHexString(settingsJson.hashCode()));
                if (!setMark.exists()) { for (File f : out.listFiles()) f.delete(); new FileOutputStream(setMark).close(); }
                for (File f : out.listFiles()) if (f.getName().startsWith("ready-")) f.delete();
                int made = 0;
                File tmp = new File(ctx.getCacheDir(), "rex-tmp.wav");
                for (int i = 0; i < lines.length(); i++) {
                    JSONObject l = lines.getJSONObject(i);
                    String id = l.getString("id"), text = l.getString("text"), w = l.optString("who");
                    Voice v = voices.get(w);
                    if (v == null) continue;
                    File target = new File(out, id + ".wav"), said = new File(out, id + ".txt");
                    if (target.exists() && target.length() > 100 && text.equals(readText(said))) { made++; continue; }
                    target.delete();
                    JSONObject cfg = set.getJSONObject(w);
                    double pitch = cfg.optDouble("pitch", 1), rate = cfg.optDouble("rate", 1), warmth = cfg.optDouble("warmth", 0) / 100.0;
                    tts.setVoice(v);
                    // BookTalk's expressive delivery: exclamations lift, questions rise, trailing lines slow
                    String end = text.trim();
                    double p = 1, r = 1;
                    if (end.endsWith("!")) { p = 1.07; r = 1.08; }
                    else if (end.endsWith("?")) p = 1.05;
                    else if (end.endsWith("...") || end.endsWith("…")) { p = 0.95; r = 0.88; }
                    tts.setPitch((float) Math.max(0.5, Math.min(2, pitch * p)));
                    tts.setSpeechRate((float) Math.max(0.4, Math.min(2.5, rate * r)));
                    String uid = "rex" + i;
                    CountDownLatch latch = new CountDownLatch(1);
                    waits.put(uid, latch);
                    tmp.delete();
                    if (tts.synthesizeToFile(text, new Bundle(), tmp, uid) != TextToSpeech.SUCCESS) continue;
                    latch.await(30, TimeUnit.SECONDS);
                    waits.remove(uid);
                    if (!tmp.exists() || tmp.length() < 100) continue;
                    short[][] pcm = new short[1][];
                    int sr = readWav(tmp, pcm);
                    File part = new File(out, id + ".part");
                    writeWav(part, finish(pcm[0], sr, warmth), sr);
                    part.renameTo(target);
                    writeText(said, text);
                    made++;
                    if (made % 10 == 0) {
                        JSONObject pr = new JSONObject();
                        pr.put("progress", made);
                        pr.put("total", lines.length());
                        send(pr);
                    }
                }
                tmp.delete();
                new FileOutputStream(done).close();
                reply(true, lines, null);
            } catch (Throwable e) {
                reply(false, null, "error: " + e);
            } finally {
                if (tts != null) try { tts.shutdown(); } catch (Throwable ignored) { }
                busy = false;
            }
        }, "rex-voice").start();
    }

    /** Upload this phone's recordings to the project's voicepack folder so every build includes them. */
    @JavascriptInterface
    public void uploadPack(final String base, final String apikey, final String token, final String metaJson) {
        if (busy) return;
        busy = true;
        new Thread(() -> {
            try {
                final File[] wavs = dir(ctx).listFiles((d, n) -> n.endsWith(".wav"));
                if (wavs == null || wavs.length == 0) { packReply(false, 0, "No recordings on this phone yet"); return; }
                final java.util.concurrent.atomic.AtomicInteger done = new java.util.concurrent.atomic.AtomicInteger(), failed = new java.util.concurrent.atomic.AtomicInteger();
                java.util.concurrent.ExecutorService pool = java.util.concurrent.Executors.newFixedThreadPool(4);
                JSONArray ids = new JSONArray();
                for (final File f : wavs) {
                    ids.put(f.getName().substring(0, f.getName().length() - 4));
                    pool.submit(() -> {
                        boolean ok;
                        try { ok = put(base, apikey, token, f.getName(), "audio/wav", readAll(f)); } catch (IOException e) { ok = false; }
                        if (!ok) failed.incrementAndGet();
                        int n = done.incrementAndGet();
                        if (n % 25 == 0) try { JSONObject pr = new JSONObject(); pr.put("progress", n); pr.put("total", wavs.length); sendPack(pr); } catch (Exception ignored) { }
                    });
                }
                pool.shutdown();
                pool.awaitTermination(20, TimeUnit.MINUTES);
                if (failed.get() > 0) { packReply(false, wavs.length - failed.get(), failed.get() + " recordings didn't upload. Try again."); return; }
                JSONObject m = new JSONObject(metaJson);
                JSONObject texts = new JSONObject();
                for (int k = 0; k < ids.length(); k++) {
                    String said = readText(new File(dir(ctx), ids.getString(k) + ".txt"));
                    if (said != null) texts.put(ids.getString(k), said);
                }
                m.put("pack", System.currentTimeMillis());
                m.put("ids", ids);
                m.put("texts", texts);
                m.put("textsVerified", true);
                if (!put(base, apikey, token, "manifest.json", "application/json", m.toString().getBytes("UTF-8"))) { packReply(false, wavs.length, "Couldn't finish the upload. Try again."); return; }
                packReply(true, wavs.length, null);
            } catch (Throwable e) {
                packReply(false, 0, "Upload error: " + e.getMessage());
            } finally {
                busy = false;
            }
        }, "voice-upload").start();
    }

    private static String readText(File f) {
        try { return f.exists() ? new String(readAll(f), "UTF-8") : null; } catch (Exception e) { return null; }
    }

    private static void writeText(File f, String t) {
        try (FileOutputStream o = new FileOutputStream(f)) { o.write(t.getBytes("UTF-8")); } catch (Exception ignored) { }
    }

    private static byte[] readAll(File f) throws IOException {
        byte[] b = new byte[(int) f.length()];
        try (FileInputStream in = new FileInputStream(f)) { int off = 0, n; while (off < b.length && (n = in.read(b, off, b.length - off)) > 0) off += n; }
        return b;
    }

    private static boolean put(String base, String apikey, String token, String name, String type, byte[] body) {
        for (int attempt = 0; attempt < 3; attempt++) {
            java.net.HttpURLConnection c = null;
            try {
                c = (java.net.HttpURLConnection) new java.net.URL(base + "/storage/v1/object/voicepack/" + name).openConnection();
                c.setRequestMethod("POST");
                c.setDoOutput(true);
                c.setConnectTimeout(20000);
                c.setReadTimeout(60000);
                c.setRequestProperty("Authorization", "Bearer " + token);
                c.setRequestProperty("apikey", apikey);
                c.setRequestProperty("Content-Type", type);
                c.setRequestProperty("x-upsert", "true");
                c.setFixedLengthStreamingMode(body.length);
                try (java.io.OutputStream o = c.getOutputStream()) { o.write(body); }
                int code = c.getResponseCode();
                if (code >= 200 && code < 300) return true;
            } catch (Exception ignored) {
            } finally {
                if (c != null) c.disconnect();
            }
        }
        return false;
    }

    private void sendPack(JSONObject o) {
        final String js = "window.__packUpload&&window.__packUpload(" + o + ")";
        web.post(() -> web.evaluateJavascript(js, null));
    }

    private void packReply(boolean ok, int count, String why) {
        try { JSONObject o = new JSONObject(); o.put("ok", ok); o.put("count", count); if (why != null) o.put("why", why); sendPack(o); } catch (Exception ignored) { }
    }

    /** Open Google's voice download screen (English UK voices), or its Play Store page if it isn't installed. */
    @JavascriptInterface
    public void installVoices() {
        web.post(() -> {
            try {
                android.content.Intent i = new android.content.Intent(TextToSpeech.Engine.ACTION_INSTALL_TTS_DATA);
                i.setPackage("com.google.android.tts");
                i.addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK);
                ctx.startActivity(i);
            } catch (Throwable e) {
                try {
                    ctx.startActivity(new android.content.Intent(android.content.Intent.ACTION_VIEW,
                            android.net.Uri.parse("market://details?id=com.google.android.tts")).addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK));
                } catch (Throwable e2) {
                    ctx.startActivity(new android.content.Intent(android.content.Intent.ACTION_VIEW,
                            android.net.Uri.parse("https://play.google.com/store/apps/details?id=com.google.android.tts")).addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK));
                }
            }
        });
    }

    /** Forget the recorded lines (so they are made again next time). */
    @JavascriptInterface
    public void reset() {
        for (File f : dir(ctx).listFiles()) f.delete();
    }

    private void reply(boolean ok, JSONArray lines, String why) {
        try {
            JSONObject o = new JSONObject();
            o.put("ok", ok);
            if (why != null) o.put("why", why);
            if (ok && lines != null) {
                JSONArray have = new JSONArray();
                File d = dir(ctx);
                for (int i = 0; i < lines.length(); i++) {
                    String id = lines.getJSONObject(i).getString("id");
                    if (new File(d, id + ".wav").exists()) have.put(id);
                }
                o.put("ids", have);
            }
            send(o);
        } catch (Exception ignored) { }
    }

    /** Trim silence, BookTalk's warmth shelf (220 Hz, 8 dB x warmth), short fades, peak to -1 dBFS. */
    static short[] finish(short[] in, int sr, double warmth) {
        int a = 0, b = in.length - 1, th = 300;
        while (a < b && Math.abs(in[a]) < th) a++;
        while (b > a && Math.abs(in[b]) < th) b--;
        a = Math.max(0, a - sr / 100);
        b = Math.min(in.length - 1, b + sr / 20);
        int n = Math.max(0, b - a + 1);
        float[] x = new float[n];
        for (int i = 0; i < n; i++) x[i] = in[a + i] / 32768f;
        if (Math.abs(warmth) >= 0.01) {
            double db = 8 * warmth, A = Math.pow(10, db / 40), w = 2 * Math.PI * 220 / sr, c = Math.cos(w), s = Math.sin(w), al = s / 2 * Math.sqrt(2), r = 2 * Math.sqrt(A) * al;
            double b0 = A * ((A + 1) - (A - 1) * c + r), b1 = 2 * A * ((A - 1) - (A + 1) * c), b2 = A * ((A + 1) - (A - 1) * c - r);
            double a0 = (A + 1) + (A - 1) * c + r, a1 = -2 * ((A - 1) + (A + 1) * c), a2 = (A + 1) + (A - 1) * c - r;
            b0 /= a0; b1 /= a0; b2 /= a0; a1 /= a0; a2 /= a0;
            double z1 = 0, z2 = 0;
            for (int i = 0; i < n; i++) { double v = x[i], y = b0 * v + z1; z1 = b1 * v - a1 * y + z2; z2 = b2 * v - a2 * y; x[i] = (float) y; }
        }
        float peak = 1e-6f;
        for (float v : x) peak = Math.max(peak, Math.abs(v));
        float g = 0.89f / peak;
        int fin = Math.min(n / 2, sr / 100), fout = Math.min(n / 2, sr / 25);
        short[] out = new short[n];
        for (int i = 0; i < n; i++) {
            float e = 1f;
            if (i < fin) e = i / (float) fin;
            if (i > n - fout) e = Math.min(e, (n - i) / (float) fout);
            out[i] = (short) Math.max(-32768, Math.min(32767, Math.round(x[i] * g * e * 32767)));
        }
        return out;
    }

    static int readWav(File f, short[][] out) throws IOException {
        byte[] b = new byte[(int) f.length()];
        try (FileInputStream in = new FileInputStream(f)) {
            int off = 0, n;
            while (off < b.length && (n = in.read(b, off, b.length - off)) > 0) off += n;
        }
        if (b.length < 12 || b[0] != 'R' || b[1] != 'I' || b[2] != 'F' || b[3] != 'F') throw new IOException("Not a WAV file");
        int rate = 24000, channels = 1, bits = 16, p = 12, dataOff = -1, dataLen = 0;
        while (p + 8 <= b.length) {
            String id = new String(b, p, 4, "US-ASCII");
            int len = le32(b, p + 4);
            if (id.equals("fmt ")) { channels = le16(b, p + 10); rate = le32(b, p + 12); bits = le16(b, p + 22); }
            else if (id.equals("data")) { dataOff = p + 8; dataLen = (len <= 0 || dataOff + len > b.length) ? b.length - dataOff : len; break; }
            p += 8 + Math.max(0, len) + (len & 1);
        }
        if (dataOff < 0 || bits != 16) { out[0] = new short[0]; return rate; }
        int frames = dataLen / 2 / Math.max(1, channels);
        short[] s = new short[frames];
        for (int i = 0; i < frames; i++) {
            int sum = 0;
            for (int c = 0; c < channels; c++) { int q = dataOff + (i * channels + c) * 2; sum += (short) ((b[q] & 0xff) | (b[q + 1] << 8)); }
            s[i] = (short) (sum / channels);
        }
        out[0] = s;
        return rate;
    }

    static void writeWav(File f, short[] s, int rate) throws IOException {
        int dataLen = s.length * 2;
        byte[] h = new byte[44 + dataLen];
        put(h, 0, "RIFF"); le32(h, 4, 36 + dataLen); put(h, 8, "WAVE"); put(h, 12, "fmt ");
        le32(h, 16, 16); le16(h, 20, 1); le16(h, 22, 1); le32(h, 24, rate); le32(h, 28, rate * 2); le16(h, 32, 2); le16(h, 34, 16);
        put(h, 36, "data"); le32(h, 40, dataLen);
        for (int i = 0; i < s.length; i++) { h[44 + 2 * i] = (byte) (s[i] & 0xff); h[45 + 2 * i] = (byte) ((s[i] >> 8) & 0xff); }
        try (FileOutputStream o = new FileOutputStream(f)) { o.write(h); }
    }

    private static void put(byte[] b, int o, String s) { for (int i = 0; i < 4; i++) b[o + i] = (byte) s.charAt(i); }
    private static void le16(byte[] b, int o, int v) { b[o] = (byte) v; b[o + 1] = (byte) (v >> 8); }
    private static void le32(byte[] b, int o, int v) { for (int i = 0; i < 4; i++) b[o + i] = (byte) (v >> (8 * i)); }
    private static int le16(byte[] b, int o) { return (b[o] & 0xff) | ((b[o + 1] & 0xff) << 8); }
    private static int le32(byte[] b, int o) { return (b[o] & 0xff) | ((b[o + 1] & 0xff) << 8) | ((b[o + 2] & 0xff) << 16) | ((b[o + 3] & 0xff) << 24); }

    @SuppressWarnings("unused")
    private static String lower(String s) { return s.toLowerCase(Locale.ROOT); }
}
