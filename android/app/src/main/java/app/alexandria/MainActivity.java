package app.alexandria;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.util.Log;
import android.view.WindowInsets;
import android.webkit.CookieManager;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.TextView;
import android.widget.Toast;
import com.chaquo.python.Python;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import org.json.JSONObject;

/** Ein Fenster um die vorhandene Oberfläche. Der Kern läuft als Python im selben Prozess und ist nur über 127.0.0.1 erreichbar. */
public class MainActivity extends Activity {
    private static final String TAG = "ALEXANDRIA";
    private static final int WAEHLEN = 1, SPEICHERN = 2;
    private static boolean geprueft;      // Android darf das Fenster jederzeit neu aufbauen, der Selbsttest soll trotzdem nur einmal je Start laufen
    private FrameLayout rahmen;
    private WebView netz;
    private String adresse, keks, ladeAdresse;
    private ValueCallback<Uri[]> wartet;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        rahmen = new FrameLayout(this);
        rahmen.setBackgroundColor(Color.rgb(13, 16, 19));
        setContentView(rahmen);
        rahmen.setOnApplyWindowInsetsListener((v, i) -> {
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets s = i.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(s.left, s.top, s.right, s.bottom);
            } else v.setPadding(i.getSystemWindowInsetLeft(), i.getSystemWindowInsetTop(), i.getSystemWindowInsetRight(), i.getSystemWindowInsetBottom());
            // Verbraucht melden, sonst rechnet die Seite den Rand der Systemleiste ein zweites Mal ein
            return Build.VERSION.SDK_INT >= 30 ? WindowInsets.CONSUMED : i.consumeSystemWindowInsets();
        });
        if (Build.VERSION.SDK_INT >= 33) getOnBackInvokedDispatcher().registerOnBackInvokedCallback(0, this::zurueck);
        hinweis("Alexandria wird geöffnet.");
        boolean pruefbar = (getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0, probe = pruefbar && getIntent().getBooleanExtra("selbsttest", false);
        String auftrag = pruefbar ? getIntent().getStringExtra("auftrag") : null;
        new Thread(() -> {
            try {
                String ordner = getFilesDir().getAbsolutePath();
                com.chaquo.python.PyObject kern = Python.getInstance().getModule("alexandria.android");
                boolean erster; synchronized (MainActivity.class) { erster = !geprueft; geprueft = true; }
                if (probe && erster) melden("SELBSTTEST", kern.callAttr("selbsttest", ordner).toString());
                JSONObject s = new JSONObject(kern.callAttr("starten", ordner).toString());
                runOnUiThread(() -> zeigen(s, probe));
                if (auftrag != null) melden("ABGLEICH", kern.callAttr("probe", ordner, new String(android.util.Base64.decode(auftrag, 0), "UTF-8")).toString());
            } catch (Throwable f) {
                Log.e(TAG, "Start fehlgeschlagen", f);
                runOnUiThread(() -> hinweis("Alexandria konnte nicht starten. Deine Daten sind unverändert.\n\n" + f.getMessage()));
            }
        }, "start").start();
    }

    private void hinweis(String text) {
        TextView t = new TextView(this);
        t.setText(text); t.setTextColor(Color.rgb(230, 220, 198)); t.setTextSize(18); t.setPadding(64, 160, 64, 64);
        rahmen.removeAllViews(); rahmen.addView(t);
    }

    /** Logcat kürzt lange Zeilen, deshalb in Stücken. Nur in der Probefassung. */
    private static void melden(String was, String text) {
        for (int i = 0, n = 0; i < text.length(); i += 2000, n++) Log.i(TAG, was + " " + n + " " + text.substring(i, Math.min(text.length(), i + 2000)).replace("\n", " "));
        Log.i(TAG, was + " ENDE");
    }

    private void zeigen(JSONObject s, boolean probe) {
        if (isDestroyed()) return;
        adresse = "http://127.0.0.1:" + s.optInt("port") + "/";
        keks = "app=" + s.optString("geheimnis");
        CookieManager k = CookieManager.getInstance();
        k.setAcceptCookie(true);
        k.setCookie(adresse, keks + "; Path=/; HttpOnly; SameSite=Strict", ok -> {
            netz = new WebView(this);
            netz.setBackgroundColor(Color.rgb(13, 16, 19));
            netz.getSettings().setJavaScriptEnabled(true);
            netz.getSettings().setAllowFileAccess(false);
            netz.getSettings().setAllowContentAccess(false);
            netz.setWebViewClient(new WebViewClient() {
                @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                    if (r.getUrl().toString().startsWith(adresse)) return false;
                    if ("https".equals(r.getUrl().getScheme()) || "http".equals(r.getUrl().getScheme()))
                        try { startActivity(new Intent(Intent.ACTION_VIEW, r.getUrl())); } catch (ActivityNotFoundException f) { Toast.makeText(MainActivity.this, "Keine App kann diesen Link öffnen.", Toast.LENGTH_LONG).show(); }
                    return true;
                }
                @Override public void onPageFinished(WebView v, String url) { if (probe) v.postDelayed(() -> v.evaluateJavascript(
                    "JSON.stringify({knopf:!!document.querySelector('.entertain'),satz:(document.querySelector('.lagesatz')||{}).textContent||'',halle:!!document.querySelector('canvas.da'),bild:[...document.images].filter(b=>b.complete&&b.naturalWidth>0).length,agent:navigator.userAgent})", r -> melden("OBERFLAECHE", r)), 8000); }
            });
            netz.setWebChromeClient(new WebChromeClient() {
                @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> c, FileChooserParams p) {
                    if (wartet != null) wartet.onReceiveValue(null);
                    wartet = c;
                    try { startActivityForResult(p.createIntent(), WAEHLEN); } catch (ActivityNotFoundException f) { wartet = null; return false; }
                    return true;
                }
            });
            netz.setDownloadListener((url, agent, ablage, typ, n) -> {
                if (!url.startsWith(adresse)) return;
                ladeAdresse = url;
                startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/json").putExtra(Intent.EXTRA_TITLE, "Alexandria-Export.json"), SPEICHERN);
            });
            rahmen.removeAllViews(); rahmen.addView(netz);
            netz.loadUrl(adresse);
        });
    }

    @Override protected void onActivityResult(int was, int ergebnis, Intent d) {
        super.onActivityResult(was, ergebnis, d);
        if (was == WAEHLEN && wartet != null) { wartet.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(ergebnis, d)); wartet = null; }
        if (was == SPEICHERN && ergebnis == RESULT_OK && d != null && d.getData() != null && ladeAdresse != null) {
            Uri ziel = d.getData(); String von = ladeAdresse;
            new Thread(() -> {
                String text = "Gespeichert.";
                try {
                    HttpURLConnection c = (HttpURLConnection) new URL(von).openConnection();
                    c.setRequestProperty("Cookie", keks);
                    try (InputStream ein = c.getInputStream(); OutputStream aus = getContentResolver().openOutputStream(ziel, "wt")) {
                        byte[] b = new byte[65536]; int n;
                        while ((n = ein.read(b)) > 0) aus.write(b, 0, n);
                    }
                } catch (Exception f) { Log.e(TAG, "Export", f); text = "Der Export konnte nicht gespeichert werden."; }
                String m = text; runOnUiThread(() -> Toast.makeText(this, m, Toast.LENGTH_LONG).show());
            }).start();
        }
    }

    private void zurueck() { if (netz != null && netz.canGoBack()) netz.goBack(); else moveTaskToBack(true); }
    @SuppressWarnings("deprecation") @Override public void onBackPressed() { zurueck(); }
    @Override protected void onDestroy() { if (netz != null) { rahmen.removeAllViews(); netz.destroy(); netz = null; } super.onDestroy(); }
}
