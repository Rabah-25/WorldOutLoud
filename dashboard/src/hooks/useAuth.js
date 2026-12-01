import { useMemo, useState } from "react";
import { AuthSession } from "../services/auth.js";
import { createApi } from "../services/api.js";

export function useAuth(onCleared) {
  const [token, setToken] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loginError, setLoginError] = useState("");
  const [signingIn, setSigningIn] = useState(false);
  const [auth] = useState(() => new AuthSession(window.fetch.bind(window), (session) => {
    setToken(session?.access_token || "");
    if (!session) onCleared.current?.();
  }));
  const api = useMemo(() => createApi(auth), [auth]);

  async function signIn(refresh) {
    if (signingIn) return;
    setLoginError("");
    setSigningIn(true);
    try {
      await auth.signIn(email, password);
      await refresh();
    } catch (failure) {
      setLoginError(failure.message);
      throw failure;
    } finally {
      setSigningIn(false);
      setPassword("");
    }
  }

  return {
    auth, api, token, email, password, loginError, signingIn, setEmail, setPassword,
    signIn, signOut: () => auth.signOut(),
  };
}
