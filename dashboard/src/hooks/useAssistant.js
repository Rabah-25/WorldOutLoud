import { useCallback, useEffect, useRef, useState } from "react";
import { geminiLive } from "../services/gemini-live.js";

export function useAssistant({ auth, api, lang, token, backend, readOnly, sessionFilter, refreshHistory, run }) {
  const [query, setQuery] = useState("");
  const [scope, setScope] = useState("auto");
  const [cloudImages, setCloudImages] = useState(false);
  const [speechConsent, setSpeechConsent] = useState(false);
  const [conversation, setConversation] = useState("idle");
  const [asked, setAsked] = useState("");
  const [answer, setAnswer] = useState("");
  const [answerProvider, setAnswerProvider] = useState("");
  const [answerProviderError, setAnswerProviderError] = useState("");
  const [supporting, setSupporting] = useState([]);
  const [alertsEnabled, setAlertsEnabled] = useState(false);
  const [alertText, setAlertText] = useState("");
  const voiceAbort = useRef(null);
  const speechGeneration = useRef(0);
  const alertAbort = useRef(null);

  const stopVoice = useCallback(() => {
    speechGeneration.current++;
    voiceAbort.current?.abort();
    voiceAbort.current = null;
    setConversation("idle");
  }, []);

  function changeSpeechConsent(allowed) {
    setSpeechConsent(allowed);
    if (!allowed) stopVoice();
  }

  function changeCloudImages(allowed) {
    setCloudImages(allowed);
    if (!allowed && cloudImages) stopVoice();
  }

  function setAnnouncements(enabled) {
    setAlertsEnabled(enabled);
    setAlertText("");
  }

  function clear() {
    stopVoice();
    alertAbort.current?.abort();
    setAlertsEnabled(false);
    setAlertText("");
    setCloudImages(false);
    setAsked("");
    setAnswer("");
    setAnswerProvider("");
    setAnswerProviderError("");
    setSupporting([]);
    setQuery("");
  }

  function beginTurn() {
    const epoch = ++speechGeneration.current;
    voiceAbort.current?.abort();
    const controller = new AbortController();
    voiceAbort.current = controller;
    return { epoch, controller };
  }

  async function ask(question = query) {
    const { epoch, controller } = beginTurn();
    alertAbort.current?.abort();
    setAsked(question);
    setAnswer("");
    setSupporting([]);
    setAnswerProvider("");
    setAnswerProviderError("");
    setConversation("thinking");
    try {
      const result = await api("/ask", {
        method: "POST",
        signal: controller.signal,
        body: JSON.stringify({ question, language: lang, scope, allow_cloud_images: cloudImages,
          ...(scope === "memory" && sessionFilter ? { session_id: sessionFilter } : {}) }),
      });
      if (epoch !== speechGeneration.current) return;
      setAnswer(result.answer);
      setAnswerProvider(result.provider || "not-reported");
      setAnswerProviderError(result.provider_error || result.history_error || "");
      setSupporting(result.supporting_observations || []);
      await refreshHistory();
    } finally {
      if (epoch === speechGeneration.current) setConversation("idle");
    }
  }

  async function listen() {
    if (!speechConsent) throw Error("Microphone consent required / Consentement du microphone requis");
    const { epoch, controller } = beginTurn();
    await geminiLive(auth, lang, controller.signal, (state) => {
      if (epoch === speechGeneration.current) setConversation(state);
    }, (result) => {
      if (epoch !== speechGeneration.current) return;
      setAsked(result.question);
      setAnswer(result.answer);
      setAnswerProvider(result.provider);
      setAnswerProviderError("");
      run(refreshHistory);
    }, cloudImages, scope === "memory" ? sessionFilter || null : null);
  }

  useEffect(() => () => { stopVoice(); }, [stopVoice]);

  useEffect(() => {
    if (!alertsEnabled || !token || !backend || readOnly) return;
    const controller = new AbortController();
    alertAbort.current = controller;
    const { signal } = controller;
    let timer;
    async function poll() {
      try {
        if (!document.hidden) {
          const data = await api("/alerts", {
            method: "POST", signal, body: JSON.stringify({ enabled: true, language: lang, audio: true }),
          });
          if (!signal.aborted && data.event)
            setAlertText(data.event.text + (data.event.audio_status ? " (" + data.event.audio_status + ")" : ""));
        }
      } catch (error) {
        if (!signal.aborted && error.name !== "AbortError") setAlertText(error.message);
      } finally {
        if (!signal.aborted) timer = setTimeout(poll, 500);
      }
    }
    poll();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [alertsEnabled, api, token, backend, readOnly, lang, conversation]);

  return {
    query, setQuery, scope, setScope, cloudImages, changeCloudImages, speechConsent, changeSpeechConsent,
    conversation, asked, answer, answerProvider, answerProviderError, supporting, alertsEnabled, alertText,
    setAnnouncements, ask, listen, stopVoice, clear,
  };
}
