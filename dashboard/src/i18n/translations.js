import * as en from "./en.js";
import * as fr from "./fr.js";

export const strings = { en: en.strings, fr: fr.strings };
export const pages = { en: en.pages, fr: fr.pages };

export function pageIntros(l) {
  return [
    "",
    l(
      "Connect a camera or watch a private stream from your Quest.",
      "Connectez une caméra ou regardez le flux privé de votre Quest.",
    ),
    l(
      "Find a sign, an object or a moment you saved.",
      "Retrouvez un panneau, un objet ou un moment enregistré.",
    ),
    l(
      "Ask about what is in front of you or something you saw earlier.",
      "Posez une question sur la scène actuelle ou un souvenir.",
    ),
    l(
      "Revisit questions and the evidence behind each answer.",
      "Retrouvez vos questions et les observations associées.",
    ),
    l(
      "Manage your account, accessibility and local preferences.",
      "Gérez votre compte, l’accessibilité et vos préférences locales.",
    ),
  ];
}
