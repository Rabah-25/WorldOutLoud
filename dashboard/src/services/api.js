import { requestError } from "../auth.js";

export function createApi(auth, fetcher = globalThis.fetch.bind(globalThis)) {
  async function request(path, options = {}, decode = (response) => response.json()) {
    const generation = auth.generation;
    const { signal } = options;
    signal?.throwIfAborted();
    const token = await auth.accessToken();
    signal?.throwIfAborted();
    if (generation !== auth.generation) throw Error("AUTH_SESSION_CHANGED");

    const url = "/api" + path;
    const response = await fetcher(url, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
        Authorization: "Bearer " + token,
      },
    });
    if (generation !== auth.generation) throw Error("AUTH_SESSION_CHANGED");
    if (!response.ok) {
      const failure = await response.json().catch(() => ({}));
      throw requestError(url, response.status, failure.detail);
    }
    const data = await decode(response);
    signal?.throwIfAborted();
    if (generation !== auth.generation) throw Error("AUTH_SESSION_CHANGED");
    return data;
  }

  function image(id, signal) {
    return request("/observations/" + encodeURIComponent(id) + "/image", { signal },
      (response) => response.blob());
  }

  return { request, image };
}

export async function fetchConfig(signal) {
  const response = await fetch("/api/config", { signal, cache: "no-store" });
  if (!response.ok) throw Error("Dashboard configuration unavailable");
  return response.json();
}
