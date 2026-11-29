package org.worldoutloud.quest;

import android.content.Context;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

public final class QuestAccountStore {
    private static final String ALIAS = "org.worldoutloud.quest.production-account";
    private static final String PREF = "production_account";
    private static final String FIELD = "credential";

    private QuestAccountStore() {}

    private static SecretKey key(boolean create) throws Exception {
        KeyStore store = KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        SecretKey existing = (SecretKey) store.getKey(ALIAS, null);
        if (existing != null || !create) return existing;
        KeyGenerator generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
        generator.init(new KeyGenParameterSpec.Builder(ALIAS, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());
        return generator.generateKey();
    }

    public static boolean save(Context app, String value) {
        try {
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.ENCRYPT_MODE, key(true));
            String sealed = Base64.encodeToString(cipher.getIV(), Base64.NO_WRAP) + "." +
                Base64.encodeToString(cipher.doFinal(value.getBytes(StandardCharsets.UTF_8)), Base64.NO_WRAP);
            return app.getSharedPreferences(PREF, Context.MODE_PRIVATE).edit().putString(FIELD, sealed).commit();
        } catch (Exception unavailable) { return false; }
    }

    public static String load(Context app) {
        try {
            String sealed = app.getSharedPreferences(PREF, Context.MODE_PRIVATE).getString(FIELD, null);
            if (sealed == null) return null;
            String[] halves = sealed.split("\\.", 2);
            SecretKey secret = key(false);
            if (secret == null) return null;
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.DECRYPT_MODE, secret, new GCMParameterSpec(128, Base64.decode(halves[0], Base64.NO_WRAP)));
            return new String(cipher.doFinal(Base64.decode(halves[1], Base64.NO_WRAP)), StandardCharsets.UTF_8);
        } catch (Exception unavailable) { return null; }
    }

    public static void clear(Context app) {
        app.getSharedPreferences(PREF, Context.MODE_PRIVATE).edit().remove(FIELD).apply();
    }
}
