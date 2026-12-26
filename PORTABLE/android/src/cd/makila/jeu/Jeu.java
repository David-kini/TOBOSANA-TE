package cd.makila.jeu;

import android.app.Activity;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.webkit.ConsoleMessage;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.util.Log;
import android.widget.FrameLayout;
import java.io.IOException;
import java.util.HashMap;
import java.util.Map;

/** Le jeu MAKILA (WebAssembly et WebGL 2) dans la vue web d'Android : tout est dans l'application, rien ne vient d'Internet. */
public class Jeu extends Activity {
	/** Adresse réservée par Google à cet usage : elle n'existe pas sur le réseau, chaque fichier demandé est lu dans l'application. */
	private static final String ADRESSE = "https://appassets.androidplatform.net/";
	private FrameLayout cadre;
	private WebView vue;
	private Reseau reseau;
	private int relances;

	@Override protected void onCreate(Bundle etat) {
		super.onCreate(etat);
		getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
		if (Build.VERSION.SDK_INT >= 28) {   // l'image va jusque sous l'encoche (champ absent de la bibliothèque de compilation)
			try {
				WindowManager.LayoutParams p = getWindow().getAttributes();
				WindowManager.LayoutParams.class.getField("layoutInDisplayCutoutMode").setInt(p, 1);
				getWindow().setAttributes(p);
			} catch (Exception e) { Log.w("MAKILA", "encoche", e); }
		}
		cadre = new FrameLayout(this);
		cadre.setBackgroundColor(Color.rgb(11, 10, 9));
		setContentView(cadre);
		reseau = new Reseau(this);
		ouvrir();
	}

	private void ouvrir() {
		vue = new WebView(this);
		vue.setBackgroundColor(Color.rgb(11, 10, 9));
		vue.setOverScrollMode(View.OVER_SCROLL_NEVER);
		vue.setVerticalScrollBarEnabled(false);
		vue.setHorizontalScrollBarEnabled(false);
		vue.setHapticFeedbackEnabled(false);
		WebSettings r = vue.getSettings();
		r.setJavaScriptEnabled(true);
		r.setDomStorageEnabled(true);   // les sauvegardes
		r.setMediaPlaybackRequiresUserGesture(false);
		r.setAllowFileAccess(false);
		r.setAllowContentAccess(false);
		r.setCacheMode(WebSettings.LOAD_NO_CACHE);
		r.setTextZoom(100);
		vue.addJavascriptInterface(new Appli(), "MakilaApp");
		vue.addJavascriptInterface(reseau, "MakilaUdp");
		vue.setWebChromeClient(new WebChromeClient() {
			@Override public boolean onConsoleMessage(ConsoleMessage m) { Log.i("MAKILA", m.message()); return true; }
		});
		vue.setWebViewClient(new Fichiers());
		cadre.addView(vue, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
		vue.loadUrl(ADRESSE + "index.html");
		vue.requestFocus();
		pleinEcran();
	}

	private class Fichiers extends WebViewClient {
		@Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest q) {
			String chemin = q.getUrl().getPath();
			Map<String, String> entetes = new HashMap<String, String>();
			entetes.put("Cache-Control", "no-store");
			if (!q.getUrl().toString().startsWith(ADRESSE) || chemin == null || chemin.contains("..")) return new WebResourceResponse("text/plain", "utf-8", 403, "Forbidden", entetes, null);
			try {
				return new WebResourceResponse(type(chemin), null, 200, "OK", entetes, getAssets().open("web" + chemin));
			} catch (IOException e) {
				return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", entetes, null);
			}
		}

		@Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest q) { return !q.getUrl().toString().startsWith(ADRESSE); }

		/** Android a repris la mémoire de la vue web : on la rouvre (la partie reprend au dernier point de contrôle) au lieu de fermer l'application. */
		@Override public boolean onRenderProcessGone(WebView v, android.webkit.RenderProcessGoneDetail d) {
			cadre.removeView(v);
			v.destroy();
			reseau.fermer();
			if (relances++ < 3) ouvrir(); else finish();
			return true;
		}
	}

	private static String type(String n) {
		if (n.endsWith(".html")) return "text/html";
		if (n.endsWith(".js")) return "text/javascript";
		if (n.endsWith(".wasm")) return "application/wasm";
		if (n.endsWith(".json")) return "application/json";
		if (n.endsWith(".jpg")) return "image/jpeg";
		if (n.endsWith(".png")) return "image/png";
		if (n.endsWith(".woff2")) return "font/woff2";
		return "application/octet-stream";
	}

	/** window.MakilaApp */
	private class Appli {
		@JavascriptInterface public void quitter() {
			runOnUiThread(new Runnable() { @Override public void run() { finish(); } });
		}
	}

	/** Le bouton retour d'Android : pause en jeu, retour dans les menus. */
	@Override public boolean dispatchKeyEvent(KeyEvent e) {
		if (e.getKeyCode() == KeyEvent.KEYCODE_BACK && (e.getSource() & android.view.InputDevice.SOURCE_GAMEPAD) != android.view.InputDevice.SOURCE_GAMEPAD) {
			if (e.getAction() == KeyEvent.ACTION_UP && !e.isCanceled()) vue.evaluateJavascript("window.MK && MK.retour()", null);
			return true;
		}
		return super.dispatchKeyEvent(e);
	}

	@SuppressWarnings("deprecation") private void pleinEcran() {
		getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_FULLSCREEN
			| View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN);
	}

	@Override public void onWindowFocusChanged(boolean oui) { super.onWindowFocusChanged(oui); if (oui) pleinEcran(); }
	@Override protected void onPause() { vue.onPause(); super.onPause(); }   // la page reçoit visibilitychange : le jeu se met en pause et le son s'arrête
	@Override protected void onResume() { super.onResume(); vue.onResume(); pleinEcran(); }
	@Override protected void onDestroy() { reseau.fermer(); cadre.removeAllViews(); vue.destroy(); super.onDestroy(); }
}
