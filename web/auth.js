// Supabase Auth tokens stay in this tab's memory; no persistent visual-memory cache.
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
    const data = await response.json();
    if (!response.ok)
      throw new Error(data.detail || "Supabase authentication unavailable");
    if (generation !== this.generation) throw new Error("AUTH_SESSION_CHANGED");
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
      this.refreshing = this.grant("refresh", {
        refresh_token: this.session.refresh_token,
      })
        .catch((error) => {
          if (error.message !== "AUTH_SESSION_CHANGED") this.clear();
          throw error;
        })
        .finally(() => {
          this.refreshing = null;
        });
    }
    return this.refreshing;
  }
  clear() {
    this.generation++;
    this.session = null;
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
