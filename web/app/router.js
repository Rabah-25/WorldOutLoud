import { useEffect, useRef, useSyncExternalStore } from "react";

const routes = ["overview", "live-vision", "visual-memory", "assistant", "history", "settings"];

export function readRoute(hash) {
  const [name, anchor] = hash.startsWith("#/")
    ? hash.slice(2).split("/")
    : hash.startsWith("#observation-") ? ["visual-memory", hash.slice(1)] : [];
  const page = Math.max(0, routes.indexOf(name));
  const observation = page === 2 && anchor?.startsWith("observation-") ? anchor : null;
  return { page, observation };
}

const pageHref = (page) => "#/" + routes[page];
export const observationHref = (id) => "#/visual-memory/observation-" + encodeURIComponent(id);

function subscribe(notify) {
  window.addEventListener("hashchange", notify);
  return () => window.removeEventListener("hashchange", notify);
}

function go(page) {
  window.location.hash = pageHref(page);
}

export function useDashboardRoute() {
  // Hash routes go through the existing static index on FastAPI and Cloudflare.
  const hash = useSyncExternalStore(subscribe, () => window.location.hash);
  const { page, observation } = readRoute(hash);
  const previous = useRef(hash);
  useEffect(() => {
    if (previous.current !== hash && !observation)
      document.querySelector("main h1")?.focus();
    previous.current = hash;
  }, [hash, observation]);
  return { page, observation, go };
}
