package cd.makila.jeu;

import android.content.Context;
import android.net.wifi.WifiManager;
import android.util.Base64;
import android.util.Log;
import android.webkit.JavascriptInterface;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.NetworkInterface;
import java.util.ArrayDeque;
import java.util.Collections;

/** window.MakilaUdp : les paquets de la partie entre téléphones (PSP/src/lan.c). Une adresse est un entier dont l'octet de poids faible est le premier nombre, comme sur la PSP. */
class Reseau {
	private static final int FILE_MAX = 512;
	private final Context contexte;
	private final ArrayDeque<String> file = new ArrayDeque<String>();
	private DatagramSocket prise;
	private WifiManager.MulticastLock verrou;
	private WifiManager.WifiLock eveil;

	Reseau(Context c) { contexte = c.getApplicationContext(); }

	/** Ouvre le port ; renvoie l'adresse du téléphone sur le Wi-Fi ou sur son point d'accès, ou "" s'il n'est relié à rien. */
	@JavascriptInterface public synchronized String ouvrir(int port) {
		fermer();
		String moi = adresse();
		if (moi.isEmpty()) return "";
		try {
			final DatagramSocket s = new DatagramSocket(null);
			s.setReuseAddress(true);
			s.setBroadcast(true);
			s.bind(new InetSocketAddress(port));
			prise = s;
			WifiManager w = (WifiManager) contexte.getSystemService(Context.WIFI_SERVICE);
			if (w != null) {   // sans ces verrous, beaucoup de téléphones perdent les paquets envoyés à tous
				verrou = w.createMulticastLock("makila"); verrou.acquire();
				eveil = w.createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "makila"); eveil.acquire();
			}
			Thread t = new Thread("makila-udp") { @Override public void run() { ecouter(s); } };
			t.setDaemon(true);
			t.start();
			return moi;
		} catch (Exception e) {
			Log.w("MAKILA", "réseau", e);
			fermer();
			return "";
		}
	}

	private void ecouter(DatagramSocket s) {
		byte[] b = new byte[2048];
		while (!s.isClosed()) {
			try {
				DatagramPacket p = new DatagramPacket(b, b.length);
				s.receive(p);
				if (!(p.getAddress() instanceof Inet4Address)) continue;
				byte[] a = p.getAddress().getAddress();
				int ip = (a[0] & 255) | (a[1] & 255) << 8 | (a[2] & 255) << 16 | (a[3] & 255) << 24;
				String l = ip + " " + p.getPort() + " " + Base64.encodeToString(b, 0, p.getLength(), Base64.NO_WRAP);
				synchronized (file) { if (file.size() >= FILE_MAX) file.poll(); file.add(l); }
			} catch (Exception e) {
				if (s.isClosed()) return;
				try { Thread.sleep(20); } catch (InterruptedException i) { return; }
			}
		}
	}

	@JavascriptInterface public String recevoir() {
		synchronized (file) {
			if (file.isEmpty()) return "";
			StringBuilder r = new StringBuilder();
			for (String l : file) { if (r.length() > 0) r.append('\n'); r.append(l); }
			file.clear();
			return r.toString();
		}
	}

	@JavascriptInterface public void envoyer(int ip, int port, String donnees) {
		DatagramSocket s = prise;
		if (s == null) return;
		try {
			byte[] d = Base64.decode(donnees, Base64.DEFAULT);
			InetAddress a = InetAddress.getByAddress(new byte[] {(byte) ip, (byte) (ip >> 8), (byte) (ip >> 16), (byte) (ip >> 24)});
			s.send(new DatagramPacket(d, d.length, a, port));
		} catch (Exception e) { /* paquet perdu : le jeu le renverra */ }
	}

	@JavascriptInterface public synchronized void fermer() {
		if (prise != null) { prise.close(); prise = null; }
		if (verrou != null && verrou.isHeld()) verrou.release();
		if (eveil != null && eveil.isHeld()) eveil.release();
		verrou = null; eveil = null;
		synchronized (file) { file.clear(); }
	}

	private static String adresse() {
		String autre = "";
		try {
			for (NetworkInterface n : Collections.list(NetworkInterface.getNetworkInterfaces())) {
				if (!n.isUp() || n.isLoopback() || n.isPointToPoint()) continue;
				String nom = n.getName();
				for (InetAddress a : Collections.list(n.getInetAddresses())) {
					if (!(a instanceof Inet4Address) || a.isLinkLocalAddress()) continue;
					if (nom.startsWith("wlan") || nom.startsWith("ap") || nom.startsWith("swlan") || nom.startsWith("softap")) return a.getHostAddress();
					if (!nom.startsWith("rmnet") && !nom.startsWith("ccmni")) autre = a.getHostAddress();
				}
			}
		} catch (Exception e) { Log.w("MAKILA", "adresse", e); }
		return autre;
	}
}
