package org.worldoutloud.phone.nativeapp;

import android.Manifest;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.media.*;
import android.media.AudioTrack;
import android.net.Uri;
import android.os.Bundle;
import android.text.InputType;
import android.util.Size;
import android.widget.*;
import androidx.activity.ComponentActivity;
import androidx.camera.core.*;
import androidx.camera.lifecycle.ProcessCameraProvider;
import androidx.camera.view.PreviewView;
import androidx.core.content.ContextCompat;
import java.io.*;
import java.net.*;
import java.nio.ByteBuffer;
import java.util.*;
import java.util.concurrent.*;
import javax.net.ssl.HttpsURLConnection;
import org.json.*;
import org.webrtc.*;

/** Native CameraX -> libwebrtc publisher. All private requests use the current user's JWT. */
public final class PublisherActivity extends ComponentActivity {
  final ExecutorService network = Executors.newSingleThreadExecutor(),
      frames = Executors.newSingleThreadExecutor();
  EditText endpoint, email, password, question;
  TextView status;
  PreviewView preview;
  volatile int generation;
  volatile String token, refresh, origin, authOrigin, peerId, lastSession;
  final Set<HttpsURLConnection> connections = ConcurrentHashMap.newKeySet();
  long expires;
  PeerConnectionFactory factory;
  PeerConnection peer;
  VideoSource source;
  VideoTrack track;
  ProcessCameraProvider cameras;
  volatile AudioRecord recorder;
  volatile AudioTrack speaker;
  final RecoveryPolicy recovery = new RecoveryPolicy();
  volatile boolean publishing;
  boolean sent, fr;
  long lastFrame;

  String t(String en, String french) {
    return fr ? french : en;
  }

  void show(String message) {
    runOnUiThread(() -> status.setText(message));
  }

  void error(Exception error) {
    show(
        t(
                "Operation failed; check connection, permission or authentication. No insecure"
                    + " fallback.",
                "Échec : vérifiez connexion, permission ou authentification. Aucun contournement.")
            + " "
            + Endpoint.failure(error));
  }

  @Override
  public void onCreate(Bundle state) {
    super.onCreate(state);
    fr =
        getPreferences(MODE_PRIVATE)
            .getBoolean("french", Locale.getDefault().getLanguage().equals("fr"));
    PeerConnectionFactory.initialize(
        PeerConnectionFactory.InitializationOptions.builder(this).createInitializationOptions());
    factory =
        PeerConnectionFactory.builder()
            .setVideoEncoderFactory(new DefaultVideoEncoderFactory(null, true, true))
            .setVideoDecoderFactory(new DefaultVideoDecoderFactory(null))
            .createPeerConnectionFactory();
    LinearLayout form = new LinearLayout(this);
    form.setOrientation(1);
    ScrollView scroll = new ScrollView(this);
    scroll.addView(form);
    setContentView(scroll);
    endpoint = field(form, "HTTPS", InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
    email =
        field(
            form, "Email", InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS);
    password =
        field(
            form,
            t("Password", "Mot de passe"),
            InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
    button(
        form,
        "EN / FR",
        () -> {
          stop();
          getPreferences(MODE_PRIVATE).edit().putBoolean("french", !fr).apply();
          recreate();
        });
    button(form, t("Sign in", "Connexion"), this::login);
    CheckBox consent = new CheckBox(this);
    consent.setText(
        t(
            "I consent to camera/audio processing on my trusted backend. No navigation safety"
                + " guarantee.",
            "Je consens au traitement caméra/audio sur mon serveur de confiance. Aucune garantie"
                + " de navigation."));
    form.addView(consent);
    button(
        form,
        t("Start rear camera", "Démarrer caméra arrière"),
        () -> {
          if (!consent.isChecked()) {
            show(t("Consent required", "Consentement requis"));
            return;
          }
          if (token == null) {
            show(t("Sign in first", "Connectez-vous"));
            return;
          }
          if (checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[] {Manifest.permission.CAMERA}, 201);
          else {
            recovery.reset();
            start();
          }
        });
    button(form, t("Stop", "Arrêter"), this::stop);
    preview = new PreviewView(this);
    form.addView(preview, new LinearLayout.LayoutParams(-1, 420));
    question = field(form, t("Memory question", "Question mémoire"), InputType.TYPE_CLASS_TEXT);
    button(
        form, t("Ask memory", "Interroger la mémoire"), () -> ask(question.getText().toString()));
    button(
        form,
        t("Speak (6 seconds)", "Parler (6 secondes)"),
        () -> {
          if (!consent.isChecked() || token == null) return;
          if (checkSelfPermission(Manifest.permission.RECORD_AUDIO)
              != PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[] {Manifest.permission.RECORD_AUDIO}, 202);
          else speak();
        });
    button(
        form,
        t("Dashboard", "Tableau de bord"),
        () -> {
          if (origin != null) startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(origin)));
        });
    button(
        form,
        t("Sign out", "Déconnexion"),
        () -> {
          stop();
          String old = token;
          token = refresh = null;
          network.execute(
              () -> {
                try {
                  request("/api/auth/logout", new JSONObject(), old);
                } catch (Exception ignored) {
                }
              });
          show(t("Signed out", "Déconnecté"));
        });
    status = new TextView(this);
    form.addView(status);
    show(t("Stopped", "Arrêté"));
  }

  EditText field(LinearLayout parent, String label, int type) {
    EditText e = new EditText(this);
    e.setHint(label);
    e.setContentDescription(label);
    e.setInputType(type);
    e.setSaveEnabled(false);
    parent.addView(e);
    return e;
  }

  void button(LinearLayout p, String label, Runnable action) {
    Button b = new Button(this);
    b.setText(label);
    b.setOnClickListener(v -> action.run());
    p.addView(b);
  }

  static String checkedOrigin(String raw) throws Exception {
    return Endpoint.origin(raw);
  }

  void login() {
    stop();
    final int epoch = generation;
    final String mail = email.getText().toString(), pass = password.getText().toString();
    password.setText("");
    token = refresh = null;
    lastSession = null;
    try {
      origin = checkedOrigin(endpoint.getText().toString());
    } catch (Exception e) {
      error(e);
      return;
    }
    final String destination = origin;
    network.execute(
        () -> {
          if (epoch != generation) return;
          try {
            JSONObject r =
                requestAt(
                    destination,
                    "/api/auth/login",
                    new JSONObject().put("email", mail).put("password", pass),
                    null,
                    "POST");
            if (epoch != generation) return;
            authOrigin = destination;
            acceptSession(r);
            show(
                t(
                    "Signed in; give consent and start camera",
                    "Connecté ; consentez et démarrez la caméra"));
          } catch (Exception e) {
            error(e);
          }
        });
  }

  void acceptSession(JSONObject r) throws Exception {
    token = r.getString("access_token");
    refresh = r.getString("refresh_token");
    expires = System.currentTimeMillis() + r.getLong("expires_in") * 1000;
  }

  String access() throws Exception {
    if (token == null || !Objects.equals(origin, authOrigin)) throw new IOException();
    if (System.currentTimeMillis() > expires - 30000) {
      String previous = refresh;
      int epoch = generation;
      JSONObject r =
          requestAt(
              authOrigin,
              "/api/auth/refresh",
              new JSONObject().put("refresh_token", previous),
              null,
              "POST");
      if (epoch != generation || !Objects.equals(previous, refresh)) throw new IOException();
      acceptSession(r);
    }
    return token;
  }

  JSONObject request(String path, JSONObject body, String bearer) throws Exception {
    return request(path, body, bearer, body == null ? "GET" : "POST");
  }

  JSONObject request(String path, JSONObject body, String bearer, String method) throws Exception {
    String base = origin;
    if (bearer != null && !Objects.equals(base, authOrigin))
      throw new IOException("AUTH_ORIGIN_CHANGED");
    return requestAt(base, path, body, bearer, method);
  }

  JSONObject requestAt(String base, String path, JSONObject body, String bearer, String method)
      throws Exception {
    HttpsURLConnection c = (HttpsURLConnection) new URL(base + path).openConnection();
    connections.add(c);
    c.setInstanceFollowRedirects(false);
    c.setConnectTimeout(15000);
    c.setReadTimeout(20000);
    c.setRequestMethod(method);
    if (bearer != null) c.setRequestProperty("Authorization", "Bearer " + bearer);
    try {
      if (body != null) {
        c.setRequestProperty("Content-Type", "application/json");
        c.setDoOutput(true);
        try (OutputStream out = c.getOutputStream()) {
          out.write(body.toString().getBytes("UTF-8"));
        }
      }
      int code = c.getResponseCode();
      if (code != 200) throw new IOException("HTTP " + code);
      ByteArrayOutputStream out = new ByteArrayOutputStream();
      byte[] block = new byte[4096];
      try (InputStream in = c.getInputStream()) {
        int n;
        while ((n = in.read(block)) != -1) {
          if (out.size() + n > 2000000) throw new IOException();
          out.write(block, 0, n);
        }
      }
      return new JSONObject(out.toString("UTF-8"));
    } finally {
      connections.remove(c);
      c.disconnect();
    }
  }

  void recover(int epoch) {
    runOnUiThread(
        () -> {
          if (epoch != generation) return;
          long delay = recovery.nextDelay();
          stop();
          int pending = generation;
          if (delay < 0) {
            show(
                t(
                    "Connection unavailable; start again to retry",
                    "Connexion indisponible ; redémarrez"));
            return;
          }
          show(t("Connection interrupted; retrying", "Connexion interrompue ; nouvelle tentative"));
          status.postDelayed(
              () -> {
                if (pending == generation && token != null) start();
              },
              delay);
        });
  }

  void monitor(int epoch) {
    status.postDelayed(
        () -> {
          if (epoch != generation || !publishing) return;
          network.execute(
              () -> {
                try {
                  JSONObject state = request("/api/status", null, access());
                  if (epoch != generation) return;
                  if (state.optBoolean("stream")
                      && Objects.equals(lastSession, state.optString("session_id"))
                      && state.optDouble("frame_age_ms", 99999) < 3000) {
                    recovery.reset();
                    show(
                        t("Backend frames: ", "Images reçues : ")
                            + state.getJSONObject("metrics").getLong("received"));
                    monitor(epoch);
                  } else recover(epoch);
                } catch (Exception e) {
                  recover(epoch);
                }
              });
        },
        10000);
  }

  void start() {
    stop();
    publishing = true;
    int epoch = generation;
    show(t("Preparing camera and ICE", "Préparation caméra et ICE"));
    network.execute(
        () -> {
          if (epoch != generation) return;
          try {
            JSONObject settings = request("/api/rtc/config", null, access());
            List<PeerConnection.IceServer> ice = new ArrayList<>();
            JSONArray servers = settings.getJSONArray("iceServers");
            for (int i = 0; i < servers.length(); i++) {
              JSONObject server = servers.getJSONObject(i);
              JSONArray urls = server.getJSONArray("urls");
              for (int j = 0; j < urls.length(); j++)
                ice.add(PeerConnection.IceServer.builder(urls.getString(j)).createIceServer());
            }
            runOnUiThread(
                () -> {
                  if (epoch != generation) return;
                  try {
                    preparePeer(ice, epoch);
                    bindCamera(epoch);
                  } catch (Exception e) {
                    stop();
                    error(e);
                  }
                });
          } catch (Exception e) {
            runOnUiThread(
                () -> {
                  stop();
                  error(e);
                });
          }
        });
  }

  void preparePeer(List<PeerConnection.IceServer> ice, int epoch) {
    sent = false;
    source = factory.createVideoSource(false);
    source.adaptOutputFormat(640, 480, 15);
    track = factory.createVideoTrack("camera", source);
    PeerConnection.RTCConfiguration config = new PeerConnection.RTCConfiguration(ice);
    config.sdpSemantics = PeerConnection.SdpSemantics.UNIFIED_PLAN;
    peer =
        factory.createPeerConnection(
            config,
            new PeerConnection.Observer() {
              public void onSignalingChange(PeerConnection.SignalingState s) {}

              public void onIceConnectionChange(PeerConnection.IceConnectionState s) {
                if (epoch == generation) {
                  show("ICE: " + s.name());
                  if (s == PeerConnection.IceConnectionState.CONNECTED) monitor(epoch);
                  else if (s == PeerConnection.IceConnectionState.FAILED) recover(epoch);
                }
              }

              public void onIceConnectionReceivingChange(boolean v) {}

              public void onIceGatheringChange(PeerConnection.IceGatheringState s) {
                if (s == PeerConnection.IceGatheringState.COMPLETE) sendOffer(epoch);
              }

              public void onIceCandidate(IceCandidate c) {}

              public void onIceCandidatesRemoved(IceCandidate[] c) {}

              public void onAddStream(MediaStream s) {}

              public void onRemoveStream(MediaStream s) {}

              public void onDataChannel(DataChannel d) {}

              public void onRenegotiationNeeded() {}
            });
    if (peer == null) throw new IllegalStateException();
    peer.addTrack(track, Collections.singletonList("camera"));
    peer.createOffer(
        new Sdp() {
          public void onCreateSuccess(SessionDescription d) {
            if (epoch != generation) return;
            peer.setLocalDescription(
                new Sdp() {
                  public void onSetSuccess() {
                    if (peer != null
                        && peer.iceGatheringState() == PeerConnection.IceGatheringState.COMPLETE)
                      sendOffer(epoch);
                  }
                },
                d);
          }
        },
        new MediaConstraints());
    status.postDelayed(
        () -> {
          if (epoch == generation && !sent) {
            stop();
            show(t("ICE gathering timed out; start again", "Délai ICE dépassé ; redémarrez"));
          }
        },
        20000);
  }

  abstract class Sdp implements SdpObserver {
    public void onCreateSuccess(SessionDescription d) {}

    public void onSetSuccess() {}

    public void onCreateFailure(String s) {
      error(new java.io.IOException("SDP_CREATE_FAILED"));
    }

    public void onSetFailure(String s) {
      error(new java.io.IOException("SDP_SET_FAILED"));
    }
  }

  synchronized void sendOffer(int epoch) {
    if (sent || epoch != generation || peer == null || peer.getLocalDescription() == null) return;
    sent = true;
    String sdp = peer.getLocalDescription().description;
    network.execute(
        () -> {
          if (epoch != generation) return;
          try {
            JSONObject body =
                new JSONObject()
                    .put("sdp", sdp)
                    .put("type", "offer")
                    .put("role", "publish")
                    .put("platform", "android")
                    .put("device_name", "CameraX phone");
            JSONObject answer = request("/api/rtc", body, access());
            String remoteId = answer.optString("peer_id");
            if (epoch != generation) {
              if (!remoteId.isEmpty()) request("/api/rtc/" + remoteId, null, token, "DELETE");
              return;
            }
            peerId = remoteId;
            lastSession = answer.optString("session_id", null);
            runOnUiThread(
                () -> {
                  if (epoch == generation && peer != null) {
                    try {
                      peer.setRemoteDescription(
                          new Sdp() {},
                          new SessionDescription(
                              SessionDescription.Type.ANSWER, answer.getString("sdp")));
                    } catch (Exception e) {
                      error(e);
                    }
                  }
                });
          } catch (Exception e) {
            runOnUiThread(
                () -> {
                  if (epoch == generation) {
                    stop();
                    error(e);
                  }
                });
          }
        });
  }

  void bindCamera(int epoch) {
    com.google.common.util.concurrent.ListenableFuture<ProcessCameraProvider> future =
        ProcessCameraProvider.getInstance(this);
    future.addListener(
        () -> {
          try {
            if (epoch != generation) return;
            cameras = future.get();
            Preview view = new Preview.Builder().build();
            view.setSurfaceProvider(preview.getSurfaceProvider());
            ImageAnalysis analysis =
                new ImageAnalysis.Builder()
                    .setTargetResolution(new Size(640, 480))
                    .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                    .build();
            analysis.setAnalyzer(
                frames,
                image -> {
                  try {
                    long now = System.nanoTime();
                    if (!publishing
                        || epoch != generation
                        || source == null
                        || now - lastFrame < 66666666) return;
                    lastFrame = now;
                    int w = image.getWidth(), h = image.getHeight();
                    JavaI420Buffer buffer = JavaI420Buffer.allocate(w, h);
                    try {
                      ImageProxy.PlaneProxy[] p = image.getPlanes();
                      int rotation = image.getImageInfo().getRotationDegrees();
                      JavaI420Buffer raw = buffer;
                      copyPlane(p[0], raw.getDataY(), raw.getStrideY(), w, h);
                      copyPlane(p[1], raw.getDataU(), raw.getStrideU(), (w + 1) / 2, (h + 1) / 2);
                      copyPlane(p[2], raw.getDataV(), raw.getStrideV(), (w + 1) / 2, (h + 1) / 2);
                      if (rotation != 0) {
                        JavaI420Buffer upright =
                            JavaI420Buffer.allocate(
                                rotation % 180 == 0 ? w : h, rotation % 180 == 0 ? h : w);
                        try {
                          FramePlanes.rotate(
                              raw.getDataY(),
                              raw.getStrideY(),
                              upright.getDataY(),
                              upright.getStrideY(),
                              w,
                              h,
                              rotation);
                          FramePlanes.rotate(
                              raw.getDataU(),
                              raw.getStrideU(),
                              upright.getDataU(),
                              upright.getStrideU(),
                              (w + 1) / 2,
                              (h + 1) / 2,
                              rotation);
                          FramePlanes.rotate(
                              raw.getDataV(),
                              raw.getStrideV(),
                              upright.getDataV(),
                              upright.getStrideV(),
                              (w + 1) / 2,
                              (h + 1) / 2,
                              rotation);
                        } catch (Exception e) {
                          upright.release();
                          throw e;
                        }
                        buffer = upright;
                        raw.release();
                      }
                    } catch (Exception e) {
                      buffer.release();
                      throw e;
                    }
                    VideoFrame frame =
                        new VideoFrame(buffer, 0, image.getImageInfo().getTimestamp());
                    try {
                      VideoSource current = source;
                      if (current != null) {
                        current.adaptOutputFormat(
                            frame.getBuffer().getWidth(), frame.getBuffer().getHeight(), 15);
                        current.getCapturerObserver().onFrameCaptured(frame);
                      }
                    } finally {
                      frame.release();
                    }
                  } catch (Exception e) {
                    error(e);
                  } finally {
                    image.close();
                  }
                });
            cameras.unbindAll();
            cameras.bindToLifecycle(this, CameraSelector.DEFAULT_BACK_CAMERA, view, analysis);
            if (source != null) source.getCapturerObserver().onCapturerStarted(true);
          } catch (Exception e) {
            stop();
            error(e);
          }
        },
        ContextCompat.getMainExecutor(this));
  }

  static void copyPlane(
      ImageProxy.PlaneProxy plane, ByteBuffer out, int stride, int width, int height) {
    FramePlanes.copy(
        plane.getBuffer(),
        plane.getRowStride(),
        plane.getPixelStride(),
        out,
        stride,
        width,
        height);
  }

  void ask(String text) {
    int epoch = generation;
    network.execute(
        () -> {
          if (epoch != generation) return;
          try {
            JSONObject body =
                new JSONObject()
                    .put("question", text)
                    .put("language", fr ? "fr" : "en")
                    .put("scope", "memory");
            if (lastSession != null) body.put("session_id", lastSession);
            JSONObject answer = request("/api/ask", body, access());
            if (epoch == generation) show(answer.getString("answer"));
          } catch (Exception e) {
            error(e);
          }
        });
  }

  synchronized void stopSpeaker() {
    AudioTrack old = speaker;
    speaker = null;
    if (old != null) {
      try {
        old.stop();
      } catch (IllegalStateException ignored) {
      }
      old.release();
    }
  }

  void speak() {
    if (recorder != null) return;
    int epoch = generation;
    network.execute(
        () -> {
          AudioRecord mic = null;
          try {
            int min =
                AudioRecord.getMinBufferSize(
                    16000, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT);
            mic =
                new AudioRecord(
                    MediaRecorder.AudioSource.VOICE_RECOGNITION,
                    16000,
                    AudioFormat.CHANNEL_IN_MONO,
                    AudioFormat.ENCODING_PCM_16BIT,
                    Math.max(min, 6400));
            synchronized (this) {
              if (epoch != generation) {
                mic.release();
                mic = null;
                return;
              }
              recorder = mic;
              mic.startRecording();
            }
            show(t("Listening for six seconds", "Écoute pendant six secondes"));
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] b = new byte[3200];
            while (out.size() < 192000 && epoch == generation) {
              int n = mic.read(b, 0, Math.min(b.length, 192000 - out.size()));
              if (n <= 0) break;
              out.write(b, 0, n);
            }
            if (epoch != generation) return;
            JSONObject body =
                new JSONObject()
                    .put(
                        "audio",
                        android.util.Base64.encodeToString(
                            out.toByteArray(), android.util.Base64.NO_WRAP))
                    .put("language", fr ? "fr" : "en");
            if (lastSession != null) body.put("session_id", lastSession);
            JSONObject response = request("/api/speech", body, access());
            if (epoch != generation) return;
            show(response.getString("answer"));
            if (response.getInt("sample_rate") != 24000) throw new IOException("Invalid PCM rate");
            byte[] pcm =
                android.util.Base64.decode(
                    response.getString("audio"), android.util.Base64.DEFAULT);
            if (pcm.length == 0 || pcm.length % 2 != 0) throw new IOException("Invalid PCM16");
            stopSpeaker();
            AudioTrack audio =
                new AudioTrack(
                    AudioManager.STREAM_MUSIC,
                    24000,
                    AudioFormat.CHANNEL_OUT_MONO,
                    AudioFormat.ENCODING_PCM_16BIT,
                    pcm.length,
                    AudioTrack.MODE_STATIC);
            synchronized (this) {
              if (epoch != generation) {
                audio.release();
                return;
              }
              speaker = audio;
              audio.write(pcm, 0, pcm.length);
              audio.play();
            }
          } catch (Exception e) {
            if (epoch == generation) error(e);
          } finally {
            recorder = null;
            if (mic != null) {
              try {
                mic.stop();
              } catch (Exception ignored) {
              }
              mic.release();
            }
          }
        });
  }

  synchronized void stop() {
    generation++;
    for (HttpsURLConnection connection : connections) connection.disconnect();
    publishing = false;
    if (cameras != null) cameras.unbindAll();
    PeerConnection old = peer;
    peer = null;
    if (old != null) {
      old.close();
      old.dispose();
    }
    VideoSource oldSource = source;
    source = null;
    frames.execute(
        () -> {
          if (oldSource != null) {
            oldSource.getCapturerObserver().onCapturerStopped();
            oldSource.dispose();
          }
        });
    if (track != null) {
      track.dispose();
      track = null;
    }
    String id = peerId, auth = token, base = origin;
    peerId = null;
    if (id != null && !id.isEmpty())
      network.execute(
          () -> {
            try {
              requestAt(base, "/api/rtc/" + id, null, auth, "DELETE");
            } catch (Exception ignored) {
            }
          });
    if (recorder != null)
      try {
        recorder.stop();
      } catch (Exception ignored) {
      }
    stopSpeaker();
    if (status != null)
      show(t("Stopped; camera and audio released", "Arrêté ; caméra et audio libérés"));
  }

  @Override
  public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {
    super.onRequestPermissionsResult(code, permissions, results);
    if (results.length == 0 || results[0] != PackageManager.PERMISSION_GRANTED) {
      show(t("Permission denied", "Permission refusée"));
      return;
    }
    if (code == 201) start();
    else if (code == 202) speak();
  }

  @Override
  protected void onStop() {
    super.onStop();
    stop();
  }

  @Override
  protected void onDestroy() {
    stop();
    network.shutdown();
    frames.execute(() -> factory.dispose());
    frames.shutdown();
    super.onDestroy();
  }
}
