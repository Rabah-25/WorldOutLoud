// Supabase Auth tokens stay in this tab's memory; no persistent visual-memory cache.
export function requestError(path, status, detail) {
  return new Error(`${path.split("?")[0]}: HTTP ${status} — ${typeof detail === "string" ? detail : "Request failed"}`);
}

export class AuthSession {
  constructor(fetcher = fetch, onChange = () => {}) {
    this.fetcher = fetcher;
    this.onChange = onChange;
    this.session = null;
    this.refreshing = null;
    this.generation = 0;
  }
  async grant(path, body, generation = this.generation) {
    const response = await this.fetcher("/api/auth/" + path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await response.json().catch(() => ({}));
    if (generation !== this.generation) throw new Error("AUTH_SESSION_CHANGED");
    if (!response.ok)
      throw requestError("/api/auth/" + path, response.status, data.detail);
    if (typeof data.access_token !== "string" || !data.access_token || typeof data.refresh_token !== "string" || !data.refresh_token || !Number.isFinite(data.expires_in) || data.expires_in <= 0)
      throw requestError("/api/auth/" + path, response.status, "Invalid authentication response");
    this.session = { ...data, expiresAt: Date.now() + data.expires_in * 1000 };
    this.onChange(this.session);
    return data.access_token;
  }
  async signIn(email, password) {
    this.clear();
    return this.grant("login", { email, password });
  }
  async accessToken() {
    if (!this.session) throw new Error("Supabase sign-in required");
    if (this.session.expiresAt - Date.now() > 30000)
      return this.session.access_token;
    if (!this.refreshing) {
      const generation=this.generation;
      const pending = this.grant("refresh", {
        refresh_token: this.session.refresh_token,
      })
        .catch((error) => {
          if (generation===this.generation && error.message !== "AUTH_SESSION_CHANGED") this.clear();
          throw error;
        })
        .finally(() => {
          if(this.refreshing===pending)this.refreshing = null;
        });
      this.refreshing=pending;
    }
    return this.refreshing;
  }
  clear() {
    this.generation++;
    this.session = null;
    this.refreshing = null;
    this.onChange(null);
  }
  async signOut() {
    const token = this.session?.access_token;
    this.clear();
    if (token) {
      const response = await this.fetcher("/api/auth/logout", {
        method: "POST",
        headers: { Authorization: "Bearer " + token },
      });
      if (!response.ok)
        throw new Error("Supabase sign-out unavailable; local session cleared");
    }
  }
}
