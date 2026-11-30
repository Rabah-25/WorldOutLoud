import { useEffect, useState } from "react";
import { pages, pageIntros, strings } from "../i18n/translations.js";

export function usePreferences() {
  const [lang, setLang] = useState(() => localStorage.getItem("wol-language") === "fr" ? "fr" : "en");
  const [large, updateLarge] = useState(() => localStorage.getItem("wol-large") === "true");
  const [contrast, updateContrast] = useState(() => localStorage.getItem("wol-contrast") === "true");
  const l = (en, fr) => lang === "en" ? en : fr;

  useEffect(() => {
    document.documentElement.lang = lang;
    localStorage.setItem("wol-language", lang);
  }, [lang]);

  function setLarge(value) {
    updateLarge(value);
    localStorage.setItem("wol-large", String(value));
  }

  function setContrast(value) {
    updateContrast(value);
    localStorage.setItem("wol-contrast", String(value));
  }

  return { lang, setLang, large, setLarge, contrast, setContrast, l, t: strings[lang],
    names: pages[lang], intros: pageIntros(l) };
}
