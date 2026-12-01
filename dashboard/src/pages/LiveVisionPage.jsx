import React from "react";
import { Icon } from "../components/common/WorkspaceGraphics";
import { detectionSource } from "../detection-source";
export function LiveVisionPage({ active, preferences, camera, connection: backendConnection, data, token, cloudImages, run }) {
  const { l, lang, t } = preferences;
  const { backend, readOnly } = backendConnection;
  const { status, latest, refresh } = data;
  const { video, playing, setPlaying, previewMirrored, connection, viewerStats, devices, device,
    setDevice, consent, changeConsent, stop, facing, setFacing, rotation, setRotation,
    setPreviewMirrored, sourceMirrored, setSourceMirrored, start, publisher } = camera;

  return (
    <section hidden={!active}>
      <h2>
        {lang === "en" ? "Live surroundings" : "Environnement en direct"}
      </h2>
      <div className="monitor">
        {" "}
        <video
          onPlaying={() => setPlaying(true)}
          onWaiting={() => setPlaying(false)}
          onEmptied={() => setPlaying(false)}
          className={previewMirrored ? "mirrored-preview" : ""}
          ref={video}
          autoPlay
          playsInline
          muted
          aria-label={lang === "en" ? "Live camera" : "Caméra en direct"}
        />
        {!playing && (
          <div className="empty">
            <Icon id={1} />
            <strong>
              {connection === "waiting"
                ? l(
                    "No live camera for this account",
                    "Aucune caméra pour ce compte",
                  )
                : connection === "connecting"
                  ? l("Connecting…", "Connexion…")
                  : l("Waiting for video", "En attente de vidéo")}
            </strong>
            <span>
              {l(
                "Start a camera or watch your authenticated Quest publisher.",
                "Démarrez une caméra ou regardez le flux de votre Quest connecté.",
              )}
            </span>
          </div>
        )}
        {playing && (
          <b className="live">
            {publisher && connection !== "connected"
              ? l("LOCAL PREVIEW", "APERÇU LOCAL")
              : l("LIVE", "DIRECT")}
          </b>
        )}
      </div>
      <div className="telemetry">
        <span>WebRTC · {connection}</span>
        <span>
          {l("Received frames", "Images reçues")} ·{" "}
          {status?.metrics?.received ?? "—"}
        </span>
        <span>
          {l("Saved frames", "Images enregistrées")} ·{" "}
          {status?.metrics?.saved ?? "—"}
        </span>
      </div>
      <div className="telemetry" role="status">
        <span>{l('Quest capture FPS','FPS capture Quest')}: {status?.pipeline?.capture?.age_ms < 5000 ? status.pipeline.capture.capture_fps : '?'}</span>
        <span>{l('Transport FPS','FPS transport')}: {status?.pipeline?.transport?.fps ?? '?'}</span>
        <span>{l('Frame age (ms)','Âge de l’image (ms)')}: {status?.frame_age_ms ?? '?'}</span>
        <span>{l('Stored observations (database)','Observations stockées (base)')}: {status?.pipeline?.storage?.total_ready ?? '?'}</span>
        <span>{l('Processed / skipped','Traitées / ignorées')}: {status?.pipeline?.processing?.processed ?? '?'} / {status?.pipeline?.processing?.skipped ?? '?'}</span>
        <span>{l('Viewer decoded / FPS / dropped','Images décodées / FPS / pertes')}: {viewerStats?.decoded ?? '?'} / {viewerStats?.fps ?? '?'} / {viewerStats?.dropped ?? '?'}</span>
        <span>{l('Viewer last decoded frame (ms)','Dernière image décodée (ms)')}: {viewerStats?.age_ms ?? '?'}</span>
        <span>{l('Cloud visual context','Contexte visuel cloud')}: {status?.pipeline?.voice?.visual_context ?? (cloudImages ? 'ready after voice starts' : 'consent required')}</span>
      </div>
      {devices.length > 0 && (
        <label>
          {l("Camera device", "Appareil caméra")}
          <select
            value={device}
            onChange={(e) => setDevice(e.target.value)}
          >
            <option value="">{l("Automatic", "Automatique")}</option>
            {devices.map((d, i) => (
              <option key={d.deviceId} value={d.deviceId}>
                {d.label || `Camera ${i + 1}`}
              </option>
            ))}
          </select>
        </label>
      )}
      {latest?.text && (
        <details>
          <summary>
            {l("Latest saved OCR", "Dernier texte enregistré")}
          </summary>
          <time>{new Date(latest.timestamp).toLocaleString(lang)}</time>
          <p>{latest.text}</p>
        </details>
      )}
      {status?.quest_observation && <p className="intro">Quest YOLOv9t · {new Date(status.quest_observation.camera_timestamp).toLocaleTimeString(lang)} · {l('Headset snapshot; not aligned to this viewer frame','Capture du casque ; non alignée sur cette image du lecteur')}</p>}
      {status?.quest_observation?.surface_ahead && (
        <p>
          {status.quest_observation.surface_ahead.distance_m == null
            ? l("Surface ahead: distance unavailable", "Surface devant vous : distance indisponible")
            : l("Surface ahead", "Surface devant vous") + " · ≈ " +
              new Intl.NumberFormat(lang, { maximumFractionDigits: 1 }).format(status.quest_observation.surface_ahead.distance_m) + " m"}
        </p>
      )}
      {status?.quest_observation?.objects?.map((o, i) => (
        <span className="chip" key={i}>
          {detectionSource(o.source,lang)} · {o.label} · {Math.round(o.confidence * 100)}%{" "}
          {o.distance_m != null ? l(`surface ~${o.distance_m} m`, `surface ~${o.distance_m} m`) : o.distance_status === 'camera_moved_since_capture' ? l('hold still','restez immobile') : l('distance uncertain','distance incertaine')}
        </span>
      ))}
      <label className="consent">
        <input
          type="checkbox"
          checked={consent}
          onChange={(e) => changeConsent(e.target.checked)}
        />
        {t.consent}
      </label>
      <label>
        {lang === "en" ? "Camera" : "Cam\u00e9ra"}
        <select
          value={facing}
          onChange={(e) => {
            stop();
            setFacing(e.target.value);
            setPreviewMirrored(e.target.value === "user");
          }}
        >
          <option value="environment">
            {lang === "en"
              ? "Rear / environment"
              : "Arri\u00e8re / environnement"}
          </option>
          <option value="user">
            {lang === "en" ? "Front / webcam" : "Avant / webcam"}
          </option>
        </select>
      </label>
      <label className="consent">
        <input
          type="checkbox"
          checked={previewMirrored}
          onChange={(e) => setPreviewMirrored(e.target.checked)}
        />
        {lang === "en"
          ? "Mirror preview only"
          : "Miroir de l\u2019aper\u00e7u uniquement"}
      </label>
      <details>
        <summary>
          {lang === "en"
            ? "Source orientation correction"
            : "Correction de l\u2019orientation source"}
        </summary>
        <p>
          {lang === "en"
            ? "Usually leave at 0 degrees and unmirrored. Stop and restart after changing. Preview mirroring never changes analysis pixels."
            : "Normalement 0 degrees et sans miroir. Arr\u00eatez puis red\u00e9marrez apr\u00e8s modification. Le miroir de l\u2019aper\u00e7u ne modifie pas l\u2019analyse."}
        </p>
        <label>
          Rotation
          <select
            value={rotation}
            onChange={(e) => setRotation(Number(e.target.value))}
          >
            {[0, 90, 180, 270].map((v) => (
              <option key={v} value={v}>
                {v} degrees
              </option>
            ))}
          </select>
        </label>
        <label className="consent">
          <input
            type="checkbox"
            checked={sourceMirrored}
            onChange={(e) => setSourceMirrored(e.target.checked)}
          />
          {lang === "en"
            ? "Source pixels are mirrored"
            : "Les pixels source sont invers\u00e9s"}
        </label>
      </details>
      <div className="actions">
        <button
          disabled={!token || !backend || readOnly}
          onClick={() => run(() => start("publish"))}
        >
          {t.camera}
        </button>
        <button
          disabled={!token || !backend || readOnly}
          onClick={() => run(() => start("view"))}
        >
          {t.view}
        </button>
        <button onClick={stop}>{t.stop}</button>
        <button disabled={!token} onClick={() => run(refresh)}>
          {lang === "en" ? "Refresh status" : "Actualiser"}
        </button>
      </div>
    </section>
  );
}
