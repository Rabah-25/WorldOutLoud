import React, { useEffect, useRef, useState } from "react";
import { useDashboardRoute } from "./router.js";
import { useAssistant } from "../hooks/useAssistant.js";
import { useAuth } from "../hooks/useAuth.js";
import { useBackendConfig } from "../hooks/useBackendConfig.js";
import { useCameraSession } from "../hooks/useCameraSession.js";
import { useDashboardData } from "../hooks/useDashboardData.js";
import { usePreferences } from "../hooks/usePreferences.js";
import { WorkspaceLayout } from "../layouts/WorkspaceLayout";
import { OverviewPage } from "../pages/OverviewPage";
import { LiveVisionPage } from "../pages/LiveVisionPage";
import { VisualMemoryPage } from "../pages/VisualMemoryPage";
import { AssistantPage } from "../pages/AssistantPage";
import { HistoryPage } from "../pages/HistoryPage";
import { SettingsPage } from "../pages/SettingsPage";
import { AccountPanel } from "../components/settings/AccountPanel";

export function App() {
  const preferences = usePreferences();
  const { page, observation, go } = useDashboardRoute();
  const [error, setError] = useState("");
  const onCleared = useRef(null);
  const account = useAuth(onCleared);
  const connection = useBackendConfig(setError);
  const { token, auth, api } = account;
  const { config, backend, readOnly, reachable } = connection;
  const { lang, l } = preferences;

  async function run(action) {
    setError("");
    try {
      await action();
    } catch (failure) {
      if (failure.name !== "AbortError" && failure.message !== "AUTH_SESSION_CHANGED")
        setError(failure.message);
    }
  }

  const camera = useCameraSession({ auth, api: api.request, lang, l, onError: setError });
  const data = useDashboardData({ api: api.request, token, backend, reachable, page, onError: setError });
  const assistant = useAssistant({
    auth, api: api.request, lang, token, backend, readOnly,
    sessionFilter: data.sessionFilter, refreshHistory: data.refreshHistory, run,
  });

  useEffect(() => {
    onCleared.current = () => {
      camera.clear();
      assistant.clear();
      data.clear();
    };
  });

  function submitSignIn(event) {
    event.preventDefault();
    run(() => account.signIn(data.refresh));
  }

  return (
    <WorkspaceLayout preferences={preferences} page={page} go={go} error={error} status={data.status}>
      {page === 0 && <OverviewPage {...{ preferences, account, connection, camera, data, go }} />}
      <AccountPanel hidden={page !== 0 && page !== 5} {...{ preferences, account, connection }}
        cameraConnection={camera.connection} status={data.status} signIn={submitSignIn}
        signOut={() => run(account.signOut)} refresh={() => run(data.refresh)} />
      {page === 5 && <SettingsPage {...{ preferences, token, connection, assistant, go }} />}
      {config?.processing_available === false && (
        <p className="notice">
          {l(
            "Production dashboard online. The processing server is offline; live vision, semantic search and AI are unavailable. Private memory supports keyword search.",
            "Tableau de bord en ligne. Le serveur de traitement est hors ligne ; le direct, la recherche sémantique et l’IA sont indisponibles. La mémoire privée reste consultable par mots-clés.",
          )}
        </p>
      )}
      {/* Keep the sole video element and its ref alive while the route changes. */}
      <LiveVisionPage active={page === 1} {...{ preferences, token, connection, camera, data, run }}
        cloudImages={assistant.cloudImages} />
      <AssistantPage active={page === 3} {...{ preferences, token, connection, assistant, run }} status={data.status} />
      <VisualMemoryPage active={page === 2} {...{ observation, preferences, token, connection, data, run }}
        loadImage={api.image} />
      <HistoryPage active={page === 4} {...{ preferences, data }} />
    </WorkspaceLayout>
  );
}
