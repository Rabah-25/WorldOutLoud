"""Small explainable EN/FR intent rules and honest evidence-only answers."""

import re
import unicodedata
from datetime import datetime, timedelta, timezone


def normalized(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFKD", text.casefold())
        if not unicodedata.combining(c)
    )


def intent(question, scope="auto"):
    text = normalized(question)
    past = bool(
        re.search(
            r"\b(last|session|dernier|derniere|dernieres|earlier|before|previous|passed|ago|yesterday|avant|passe|precedent|hier)\b|il y a|what did|what was|ou ai.je vu|ou as.tu vu|did (?:i|we) see|what happened|quel etait|etait ecrit|tout a l.heure",
            text,
        )
    )
    resolved = ("memory" if past else "current") if scope == "auto" else scope
    if re.search(
        r"\b(safe|safety|danger|hazard|collision|navigate|navigation|securite|traverser|avancer)\b|can i walk|clear path|path clear|passage libre|voie libre|bloque le passage",
        text,
    ):
        kind = "safety"
    elif re.search(r"how far|distance|combien de metres|a quelle distance", text):
        kind = "distance"
    elif re.search(
        r"who is|who are|identify|identity|qui est|identifier|when i entered|before i reached|before.*(?:door|room)|avant.*(?:porte|piece)|most recent warning|derniere alerte|quand je suis entre|avant d.atteindre|open or closed|door open|doing|action|stairs|escalier|porte ouverte|porte fermee|en train de",
        text,
    ):
        kind = "unsupported"
    elif re.search(
        r"\b(read|sign|written|text|label|lire|lis|ecrit|texte|panneau|etiquette)\b",
        text,
    ):
        kind = "read"
    elif re.search(r"\b(colou?r|couleur)\b", text):
        kind = "appearance"
    elif re.search(r"\b(where|ou)\b", text):
        kind = "position"
    elif re.search(
        r"\b(see|objects?|front|chair|bottle|cup|laptop|vois|voyez|devant|objets?|chaise|bouteille)\b",
        text,
    ):
        kind = "objects"
    else:
        kind = "general"
    return resolved, kind


LABELS_FR = {
    "person": "personne",
    "chair": "chaise",
    "dining table": "table",
    "table": "table",
    "bottle": "bouteille",
    "cup": "tasse",
    "backpack": "sac à dos",
    "cell phone": "téléphone",
    "laptop": "ordinateur portable",
    "book": "livre",
    "couch": "canapé",
    "tv": "téléviseur",
    "keyboard": "clavier",
    "mouse": "souris",
    "door": "porte",
}


def requested_label(question, labels):
    text = normalized(question)
    for label in labels:
        terms = (normalized(label), normalized(LABELS_FR.get(label, label))) + (
            ("sac", "sac a dos") if label == "backpack" else ()
        )
        if any(re.search(r"\b" + re.escape(term) + r"s?\b", text) for term in terms):
            return label
    return None


def observations_before(rows, label):
    valid = []
    for row in rows[:50]:
        try:
            stamp = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
            if stamp.tzinfo is not None:
                valid.append((stamp, row))
        except (KeyError, ValueError, TypeError):
            continue
    valid.sort(key=lambda item: item[0], reverse=True)
    anchor = next(
        (
            stamp
            for stamp, row in valid
            if any(
                o.get("label") == label and o.get("confidence", 0) >= 0.45
                for o in row.get("objects", [])
            )
        ),
        None,
    )
    if anchor is None:
        return []
    return [row for stamp, row in valid if stamp < anchor][:3][::-1]


def evidence_answer(question, language, scope, kind, evidence, native=None):
    fr = language == "fr"
    unknown = (
        "Je ne suis pas sûr. Je n'ai pas assez de preuves visuelles."
        if fr
        else "I'm not sure. I don't have enough visual evidence."
    )
    if kind == "safety":
        return (
            "Je ne peux pas évaluer la sécurité." if fr else "I cannot assess safety."
        )
    if kind == "unsupported":
        return (
            "Je ne peux pas déterminer cela avec les détecteurs disponibles."
            if fr
            else "I cannot determine that with the available detectors."
        )
    if kind == "distance":
        # Only NativeContext.current() may supply this argument. Saved/server boxes
        # are not a calibrated distance measurement, nor synchronized depth evidence.
        objects = (native or {}).get("objects", []) if scope == "current" else []
        label = requested_label(question, [o["label"] for o in objects])
        matches = [
            o
            for o in objects
            if o["label"] == label
            and o.get("distance_m") is not None
            and o.get("distance_status") == "approximate_current_depth"
            and o.get("confidence", 0) >= 0.45
        ]
        if len(matches) == 1:
            metres = matches[0]["distance_m"]
            if fr:
                return f"Distance approximative actuelle pour {LABELS_FR.get(label, label)} : {metres:.1f} mètres."
            return f"Approximate current distance to {label}: {metres:.1f} metres."
        return (
            "La distance ne peut pas être déterminée avec les données actuelles."
            if fr
            else "Distance cannot be determined from the current evidence."
        )
    if kind == "chronology":
        label = requested_label(question, LABELS_FR)
        facts = "; ".join(
            row.get("text")
            or ", ".join(
                LABELS_FR.get(o["label"], o["label"]) if fr else o["label"]
                for o in row.get("objects", [])
                if o.get("confidence", 0) >= 0.45
            )
            for row in evidence
        )
        if not facts.strip("; "):
            return unknown
        prefix = (
            (
                "Avant la dernière observation sauvegardée de "
                + LABELS_FR.get(label, label)
                + ", observations antérieures : "
            )
            if fr
            else (
                "Before the latest saved "
                + str(label)
                + " observation, earlier saved evidence: "
            )
        )
        return prefix + facts[:500]
    if kind == "read":
        texts = [row["text"].strip() for row in evidence if row.get("text", "").strip()]
        if not texts:
            return (
                "Je n'ai pas de texte lisible dans les observations sélectionnées."
                if fr
                else "I have no readable text in the selected observations."
            )
        return ("Texte reconnu : " if fr else "Recognized text: ") + texts[0][:700]
    if kind in ("objects", "position"):
        objects = [
            (row, o)
            for row in evidence
            for o in row.get("objects", [])
            if o.get("confidence", 0) >= 0.45
        ]
        labels = list(dict.fromkeys(o["label"] for _, o in objects))
        if kind == "position":
            label = requested_label(question, labels)
            matches = [(row, o) for row, o in objects if o["label"] == label]
            if scope == "memory" and matches:
                row, _ = matches[0]
                timestamp = row.get("timestamp")
                if timestamp:
                    when = (
                        datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                        .astimezone(timezone.utc)
                        .strftime("%Y-%m-%d %H:%M UTC")
                    )
                    if fr:
                        return f"{LABELS_FR.get(label, label)} a été observé à {when}. La position réelle n'est pas connue."
                    return f"{label} was observed at {when}. Its real-world location is not known."
            if len(matches) == 1:
                row, obj = matches[0]
                width = row.get("processing", {}).get("width", 0)
                box = obj.get("box", [])
                if width and len(box) == 4 and 0 <= box[0] < box[2] <= width:
                    x = (box[0] + box[2]) / (2 * width)
                    place = (
                        (
                            "à gauche"
                            if x < 0.4
                            else "à droite"
                            if x > 0.6
                            else "au centre"
                        )
                        if fr
                        else (
                            "on the left"
                            if x < 0.4
                            else "on the right"
                            if x > 0.6
                            else "in the centre"
                        )
                    )
                    return (
                        f"{LABELS_FR.get(label, label)} apparaît {place} de l'image."
                        if fr
                        else f"{label} appears {place} of the image."
                    )
            return (
                "Je ne peux pas localiser cet objet dans les observations sélectionnées."
                if fr
                else "I cannot locate that object in the selected observations."
            )
        if labels:
            return (
                ("Objets détectés : " if fr else "Detected objects: ")
                + ", ".join(LABELS_FR.get(x, x) if fr else x for x in labels[:12])
                + "."
            )
        return unknown
    facts = "; ".join(
        row.get("text")
        or ", ".join(
            LABELS_FR.get(o["label"], o["label"]) if fr else o["label"]
            for o in row.get("objects", [])
        )
        for row in evidence
    )
    return (
        ("Observations : " if fr else "Observed: ") + facts[:500]
        if facts.strip("; ")
        else unknown
    )


def memory_window(question, now):
    text = normalized(question)
    words = {
        "one": 1,
        "une": 1,
        "un": 1,
        "two": 2,
        "deux": 2,
        "three": 3,
        "trois": 3,
        "five": 5,
        "cinq": 5,
        "ten": 10,
        "dix": 10,
    }
    match = re.search(
        r"\b(\d{1,4}|" + "|".join(words) + r")\s+(?:dernieres?\s+)?minutes?\b", text
    )
    if not match:
        return None, None
    term = match[1]
    minutes = int(term) if term.isdigit() else words[term]
    target = now - timedelta(minutes=minutes)
    if "ago" in text or "il y a" in text:
        return (target - timedelta(seconds=30)).isoformat(), min(
            now, target + timedelta(seconds=30)
        ).isoformat()
    return target.isoformat(), now.isoformat()
