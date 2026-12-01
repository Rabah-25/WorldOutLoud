export const strings = {
  en: {
    slogan: "See through AI. Understand through sound.",
    email: "Email",
    password: "Password",
    signIn: "Sign in with Supabase",
    signOut: "Sign out",
    join: "Connect",
    camera: "Start camera",
    view: "Watch live",
    stop: "Stop",
    ask: "Ask",
    listen: "Speak question",
    search: "Search memory",
    current: "Current scene",
    memory: "Past observations",
    timeline: "Visual memory",
    questions: "Questions and answers",
    remove: "Delete",
    consent: "I have consent from people visible in this session.",
    warning:
      "This assistant cannot assess safety and does not replace a white cane or guide dog.",
    offline: "Disconnected",
    query: "Question or search text",
    since: "From",
    until: "Until",
  },
  fr: {
    slogan: "Voyez grâce à l’IA. Comprenez grâce au son.",
    email: "E-mail",
    password: "Mot de passe",
    signIn: "Connexion Supabase",
    signOut: "Déconnexion",
    join: "Connexion",
    camera: "Démarrer la caméra",
    view: "Voir le direct",
    stop: "Arrêter",
    ask: "Demander",
    listen: "Dicter la question",
    search: "Chercher en mémoire",
    current: "Scène actuelle",
    memory: "Observations passées",
    timeline: "Mémoire visuelle",
    questions: "Questions et réponses",
    remove: "Supprimer",
    consent: "Les personnes visibles ont consenti à cette session.",
    warning:
      "Cet assistant ne peut pas évaluer la sécurité et ne remplace pas une canne blanche ou un chien guide.",
    offline: "Déconnecté",
    query: "Question ou texte à chercher",
    since: "Depuis",
    until: "Jusqu’à",
  },
};

export const pages = {
  en: [
    "Overview",
    "Live vision",
    "Visual memory",
    "AI assistant",
    "History",
    "Settings",
  ],
  fr: [
    "Vue d’ensemble",
    "Vision en direct",
    "Mémoire visuelle",
    "Assistant IA",
    "Historique",
    "Réglages",
  ],
};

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
