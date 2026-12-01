import React from "react";

export function AccountPanel({ preferences, account, connection, hidden, cameraConnection, status, signIn, signOut, refresh }) {
  const { lang, l, t } = preferences;
  const { token, email, password, loginError, signingIn, setEmail, setPassword } = account;
  const { environment, readOnly, config } = connection;
  return (
    <div hidden={hidden}>
      <p className="notice" role="status">
        {environment === "disposable"
          ? lang === "en"
            ? "Disposable test environment — use a disposable test account. Your production account is separate."
            : "Environnement de test jetable — utilisez un compte de test. Votre compte de production est distinct."
          : environment === "production"
            ? lang === "en"
              ? "Production environment — use your production WorldOutLoud account."
              : "Environnement de production — utilisez votre compte WorldOutLoud de production."
            : lang === "en"
              ? "Account environment unverified — confirm the Supabase project before signing in."
              : "Environnement du compte non verifie — verifiez le projet Supabase avant la connexion."}
      </p>
      {readOnly && (
        <p role="status">
          {lang === "en"
            ? "Read-only memory: sign-in and search are available; uploads and changes are disabled."
            : "Mémoire en lecture seule : connexion et recherche disponibles ; envois et modifications desactives."}
        </p>
      )}
      <p>{t.warning}</p>
      <p>
        {lang === "en"
          ? "Only selected images are stored privately in Supabase. Default retention: 24 hours. Deletion hides an image immediately; physical cleanup is asynchronous."
          : "Seules les images s\u00e9lectionn\u00e9es sont stock\u00e9es en priv\u00e9 dans Supabase. Conservation : 24 heures. La suppression masque imm\u00e9diatement l\u2019image ; le nettoyage physique est asynchrone."}
      </p>
      <section className="connection">
        <h2>{l("Your account", "Votre compte")}</h2>
        {!token ? (
          <form
            onSubmit={signIn}
          >
            <label>
              {t.email}
              <input
                type="email"
                autoComplete="username"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </label>
            <label>
              {t.password}
              <input
                type="password"
                autoComplete="current-password"
                aria-describedby={loginError ? "login-error" : undefined}
                aria-invalid={Boolean(loginError)}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </label>
            {loginError && <p id="login-error" role="alert" className="error">{loginError}</p>}
            <button type="submit" disabled={signingIn || !config?.supabase_configured}>
              {t.signIn}
            </button>
          </form>
        ) : (
          <>
            <p>{email}</p>
            <button onClick={signOut}>
              {t.signOut}
            </button>
            <button onClick={refresh}>{t.join}</button>
          </>
        )}
        <div role="status">
          <p>
            {token
              ? lang === "en"
                ? "Signed in"
                : "Connect\u00e9"
              : t.offline}{" "}
            / {cameraConnection}
          </p>
          {status && (
            <p>
              {lang === "en"
                ? "Received / Saved"
                : "Re\u00e7ues / Enregistr\u00e9es"}
              : {status.metrics.received} / {status.metrics.saved} / OCR:{" "}
              {status.ocr ? "ON" : "OFF"} / YOLO:{" "}
              {status.detector ? "ON" : "OFF"}
            </p>
          )}
          {status?.metrics.memory_error && (
            <p role="alert">{status.metrics.memory_error}</p>
          )}
          {status?.cleanup_error && (
            <p>
              {status.cleanup_error === "SUPABASE_CLEANUP_DISABLED"
                ? lang === "en"
                  ? "Read-only diagnostics: scheduled cleanup is disabled."
                  : "Diagnostic en lecture seule : nettoyage automatique d\u00e9sactiv\u00e9."
                : status.cleanup_error}
            </p>
          )}
          {status && (
            <details>
              <summary>
                {lang === "en"
                  ? "Developer diagnostics"
                  : "Diagnostic technique"}
              </summary>
              <pre>{JSON.stringify(status.metrics, null, 2)}</pre>
            </details>
          )}
        </div>
      </section>
    </div>
  );
}
