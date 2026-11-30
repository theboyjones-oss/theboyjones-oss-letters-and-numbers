package com.theboyjones.lettersnumbers;

import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;

import androidx.annotation.NonNull;
import androidx.work.Constraints;
import androidx.work.ExistingPeriodicWorkPolicy;
import androidx.work.NetworkType;
import androidx.work.PeriodicWorkRequest;
import androidx.work.WorkManager;
import androidx.work.Worker;
import androidx.work.WorkerParameters;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.concurrent.TimeUnit;

/** Every 15 minutes or so (Android decides exactly when), asks the game server whether a friend has
 *  challenged this player or is waiting to play them, and shows a notification for anything new. */
public class NotifyWorker extends Worker {
    private static final String WORK = "challenge-check", CHANNEL = "challenges";

    public NotifyWorker(@NonNull Context c, @NonNull WorkerParameters p) { super(c, p); }

    static void configure(Context ctx, String user, String key, String url, String apikey) {
        SharedPreferences p = ctx.getSharedPreferences("notify", 0);
        WorkManager wm = WorkManager.getInstance(ctx.getApplicationContext());
        if (user == null || user.isEmpty()) {
            p.edit().remove("user").remove("key").apply();
            wm.cancelUniqueWork(WORK);
            return;
        }
        p.edit().putString("user", user).putString("key", key).putString("url", url).putString("apikey", apikey).apply();
        PeriodicWorkRequest req = new PeriodicWorkRequest.Builder(NotifyWorker.class, 15, TimeUnit.MINUTES)
                .setConstraints(new Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()).build();
        wm.enqueueUniquePeriodicWork(WORK, ExistingPeriodicWorkPolicy.KEEP, req);
    }

    @NonNull
    @Override
    public Result doWork() {
        Context ctx = getApplicationContext();
        SharedPreferences p = ctx.getSharedPreferences("notify", 0);
        String user = p.getString("user", null), key = p.getString("key", null);
        if (user == null || key == null) return Result.success();
        try {
            HttpURLConnection c = (HttpURLConnection) new URL(p.getString("url", "") + "/rest/v1/rpc/notify_check").openConnection();
            c.setRequestMethod("POST");
            c.setConnectTimeout(15000);
            c.setReadTimeout(15000);
            c.setDoOutput(true);
            c.setRequestProperty("apikey", p.getString("apikey", ""));
            c.setRequestProperty("Content-Type", "application/json");
            JSONObject body = new JSONObject().put("p_user", user).put("p_key", key);
            try (OutputStream o = c.getOutputStream()) { o.write(body.toString().getBytes("UTF-8")); }
            if (c.getResponseCode() != 200) return Result.success();
            ByteArrayOutputStream b = new ByteArrayOutputStream();
            try (InputStream in = c.getInputStream()) { byte[] buf = new byte[4096]; int n; while ((n = in.read(buf)) > 0) b.write(buf, 0, n); }
            JSONArray rows = new JSONArray(b.toString("UTF-8"));
            String seen = p.getString("seen", "");
            StringBuilder now = new StringBuilder();
            for (int i = 0; i < rows.length(); i++) {
                JSONObject r = rows.getJSONObject(i);
                String id = r.getString("game_id") + ":" + r.getString("kind");
                now.append(id).append(' ');
                if (seen.contains(id)) continue;
                String name = r.optString("from_name", "A friend");
                show(ctx, id.hashCode(), "waiting".equals(r.getString("kind"))
                        ? name + " is waiting to play you" : name + " challenged you",
                        "waiting".equals(r.getString("kind")) ? "Open Letters & Numbers to start the game." : "Open Letters & Numbers to accept.");
            }
            p.edit().putString("seen", now.toString()).apply();
        } catch (Exception ignored) { }
        return Result.success();
    }

    private static void show(Context ctx, int id, String title, String text) {
        if (android.os.Build.VERSION.SDK_INT >= 33 && ctx.checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return;
        NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
        nm.createNotificationChannel(new NotificationChannel(CHANNEL, "Challenges from friends", NotificationManager.IMPORTANCE_DEFAULT));
        Intent open = new Intent(ctx, MainActivity.class).putExtra("open", "online").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent pi = PendingIntent.getActivity(ctx, id, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        android.app.Notification n = new android.app.Notification.Builder(ctx, CHANNEL)
                .setSmallIcon(R.drawable.ic_notify).setContentTitle(title).setContentText(text)
                .setContentIntent(pi).setAutoCancel(true).build();
        nm.notify(id, n);
    }
}
