import { useEffect, useState } from "react";
import { fetchConfig } from "../services/api.js";

export function useBackendConfig(setError) {
  const [config, setConfig] = useState(null);
  const [reachable, setReachable] = useState(null);

  useEffect(() => {
    const controller = new AbortController();
    let timer;
    async function refresh() {
      try {
        const next = await fetchConfig(controller.signal);
        if (controller.signal.aborted) return;
        setConfig(next);
        setReachable(true);
        if (!next.supabase_configured)
          setError("Supabase is not configured / Supabase non configuré.");
      } catch {
        if (!controller.signal.aborted) setReachable(false);
      } finally {
        if (!controller.signal.aborted) timer = setTimeout(refresh, 15000);
      }
    }
    refresh();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [setError]);

  return { config, reachable,
    backend: reachable === true && config?.processing_available !== false,
    environment: config?.deployment_environment || "unverified",
    readOnly: reachable === false || config?.read_only === true };
}
