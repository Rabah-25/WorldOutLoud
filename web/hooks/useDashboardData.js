import { useEffect, useRef, useState } from "react";

function observationPath({ term, object, since, until, sessionFilter }, explicit = false) {
  const params = new URLSearchParams();
  if (sessionFilter) params.set("session_id", sessionFilter);
  if (explicit || term) params.set("q", term);
  if (explicit || object) params.set("label", object);
  if (since) params.set("since", new Date(since).toISOString());
  if (until) params.set("until", new Date(until).toISOString());
  return "/observations" + (params.size ? "?" + params : "");
}

export function useDashboardData({ api, token, backend, reachable, page, onError }) {
  const [status, setStatus] = useState(null);
  const [items, setItems] = useState([]);
  const [latest, setLatest] = useState(null);
  const [history, setHistory] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [term, setTerm] = useState("");
  const [object, setObject] = useState("");
  const [since, setSince] = useState("");
  const [until, setUntil] = useState("");
  const [sessionFilter, setSessionFilter] = useState("");
  const [historyTerm, setHistoryTerm] = useState("");
  const [waiting, setWaiting] = useState(false);
  const filters = { term, object, since, until, sessionFilter };
  const searchRequest = useRef(null);

  useEffect(() => {
    if (reachable === false) setStatus(null);
  }, [reachable]);

  useEffect(() => {
    if (!token || !backend) return;
    const controller = new AbortController();
    const { signal } = controller;
    let timer;
    let inFlight = false;

    async function poll() {
      if (signal.aborted || inFlight) return;
      inFlight = true;
      try {
        if (document.hidden) return;
        const next = await api("/status", { signal });
        if (signal.aborted) return;
        setStatus(next);
        if ([0, 1, 2].includes(page)) {
          const path = page === 2
            ? observationPath({ term, object, since, until, sessionFilter })
            : "/observations";
          const rows = await api(path, { signal });
          if (!signal.aborted) {
            setItems(rows);
            if (path === "/observations") setLatest(rows[0] ?? null);
          }
        } else if (page === 4) {
          const rows = await api("/questions", { signal });
          if (!signal.aborted) setHistory(rows);
        }
      } catch (error) {
        if (!signal.aborted) {
          setStatus(null);
          onError(error.message);
        }
      } finally {
        inFlight = false;
        if (!signal.aborted) timer = setTimeout(poll, 3000);
      }
    }

    timer = setTimeout(poll, page === 2 ? 250 : 0);
    const visible = () => {
      if (document.hidden || inFlight) return;
      clearTimeout(timer);
      timer = setTimeout(poll, 0);
    };
    document.addEventListener("visibilitychange", visible);
    return () => {
      controller.abort();
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", visible);
    };
  }, [api, token, page, backend, term, since, until, object, sessionFilter, onError]);

  useEffect(() => () => searchRequest.current?.abort(), [page, term, object, since, until, sessionFilter]);

  async function refresh() {
    if (backend) setStatus(await api("/status"));
    const rows = await api("/observations");
    setItems(rows);
    setLatest(rows[0] ?? null);
    setHistory(await api("/questions"));
  }

  async function search() {
    searchRequest.current?.abort();
    const controller = new AbortController();
    searchRequest.current = controller;
    setWaiting(true);
    try {
      setItems(await api(observationPath(filters, true), { signal: controller.signal }));
    } finally {
      if (searchRequest.current === controller) {
        searchRequest.current = null;
        setWaiting(false);
      }
    }
  }

  function clear() {
    searchRequest.current?.abort();
    searchRequest.current = null;
    setWaiting(false);
    setItems([]);
    setLatest(null);
    setTerm("");
    setSince("");
    setUntil("");
    setHistoryTerm("");
    setObject("");
    setSessionFilter("");
    setSessions([]);
    setHistory([]);
    setStatus(null);
  }

  async function remove(id) {
    await api("/observations/" + encodeURIComponent(id), { method: "DELETE" });
    await refresh();
  }

  return {
    status, items, latest, history, sessions, ...filters, historyTerm, waiting, refresh, search, clear, remove,
    setTerm, setObject, setSince, setUntil, setHistoryTerm,
    refreshSessions: async () => setSessions(await api("/sessions")),
    changeSession: (value) => {
      setSessionFilter(value);
      setItems([]);
    },
    refreshHistory: async () => setHistory(await api("/questions")),
  };
}
