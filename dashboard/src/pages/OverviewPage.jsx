import React from "react";
import { Metric } from "../components/Metric";
import { Signal } from "../components/Signal";
import { cameraPhase, savedCount, viewerPhase } from "../services/pipeline-status.js";

export function OverviewPage({ preferences, account, connection, camera, data, go }) {
  const { l, lang, names } = preferences;
  const { token, email } = account;
  const { config, backend } = connection;
  const { status, latest } = data;
  const { viewerStats } = camera;
  const idle = l("Standby", "En attente");
  const unknown = l("Unavailable", "Indisponible");
  const phase = cameraPhase(status);
  const cameraLabel = { live: l("Receiving video", "Vidéo reçue"),
    connecting: l("Connecting", "Connexion"), stale: l("Video stale", "Vidéo périmée"), idle, unknown }[phase];
  const viewing = viewerPhase(camera.connection, viewerStats);
  const viewerLabel = { live: l("Playing live", "Lecture en direct"), stale: l("Playback stale", "Lecture périmée"),
    waiting_frames: l("Waiting for frames", "En attente des images"), connecting: l("Connecting", "Connexion"), idle }[viewing];
  const totalSaved = savedCount(status);

  return (
    <>
      <div className="hero">
        <div>
          <small>WORLDOUTLOUD / VISION + AUDIO</small>
          <h2>
            {l("See through AI.", "Voyez grâce à l’IA.")}
            <br />
            <em>
              {l("Understand through sound.", "Comprenez grâce au son.")}
            </em>
          </h2>
          <p>
            {token
              ? l("Welcome, ", "Bienvenue, ") + email
              : l(
                  "Your space for live vision, visual memory and spoken answers.",
                  "Votre espace de vision en direct, de mémoire visuelle et de réponses vocales.",
                )}
          </p>
          <button onClick={() => go(1)}>{names[1]} →</button>
        </div>
        <Signal />
      </div>
      <h2>{l("System overview", "État du système")}</h2>
      <div className="metrics">
        {[
          [
            names[1],
            cameraLabel,
            1,
            status ? `${status.pipeline?.transport?.fps ?? 0} FPS · ${status.metrics?.received ?? 0} ${l('received','reçues')}` : l('Awaiting camera status','En attente de la caméra'),
            phase === 'live' ? 'live' : phase === 'stale' ? 'warning' : 'neutral',
          ],
          [
            l("Processing server", "Serveur de traitement"),
            status ? l("Connected", "Connecté") : backend ? l('Awaiting status','En attente') : l('Laptop required','Ordinateur requis'),
            0,
          ],
          [
            "Supabase",
            token
              ? l("Signed in", "Connecté")
              : config?.supabase_configured
                ? l("Configured", "Configuré")
                : unknown,
            2,
          ],
          [
            l("AI processing", "Traitement IA"),
            status
              ? `OCR ${status.ocr ? "✓" : "–"} · YOLO ${status.detector ? "✓" : "–"}`
              : unknown,
            3,
          ],
          [
            l("Live viewer", "Lecteur en direct"),
            viewerLabel,
            4,
            viewing === 'live' ? `${viewerStats?.fps ?? '—'} FPS` : l('Decoded frames confirm playback','Les images décodées confirment la lecture'),
            viewing === 'live' ? 'live' : viewing === 'stale' ? 'warning' : 'neutral',
          ],
          [names[2], totalSaved ?? '—', 2, l('Saved observations in your account','Observations enregistrées dans votre compte')],
          [l('Voice conversation','Conversation vocale'), status?.pipeline?.voice?.active ? l('Active','Active') : idle, 3],
        ].map(([name, value, id, detail, tone]) => (
          <Metric key={name} {...{ name, value, id, detail, tone }} />
        ))}
      </div>
      <div className="summary">
        <div>
          <small>{names[2]}</small>
          <h3>
            {latest
              ? new Date(latest.timestamp).toLocaleString(lang)
              : l("No observation loaded", "Aucune observation chargée")}
          </h3>
          <p>
            {latest?.objects?.map((o) => o.label).join(" · ") ||
              l(
                "Saved observations appear here when available.",
                "Les observations enregistrées apparaîtront ici.",
              )}
          </p>
        </div>
        <button onClick={() => go(2)}>{names[2]} →</button>
      </div>
    </>
  );
}
