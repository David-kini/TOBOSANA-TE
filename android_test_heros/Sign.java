import com.android.apksig.ApkSigner;
import java.io.*; import java.security.*; import java.security.cert.X509Certificate; import java.util.*;
public class Sign {
  public static void main(String[] a) throws Exception {
    // args: keystore storepass alias in.apk out.apk
    KeyStore ks=KeyStore.getInstance("PKCS12"); ks.load(new FileInputStream(a[0]), a[1].toCharArray());
    PrivateKey pk=(PrivateKey)ks.getKey(a[2], a[1].toCharArray());
    X509Certificate c=(X509Certificate)ks.getCertificate(a[2]);
    ApkSigner.SignerConfig sc=new ApkSigner.SignerConfig.Builder("CERT", pk, Collections.singletonList(c)).build();
    new ApkSigner.Builder(Collections.singletonList(sc)).setInputApk(new File(a[3])).setOutputApk(new File(a[4]))
      .setV1SigningEnabled(false).setV2SigningEnabled(true).setMinSdkVersion(24).build().sign();
    System.out.println("signed "+a[4]);
  }
}
