"""Experimental camera-view announcements, never collision or navigation advice."""

import math

from backend.services.assistant.answers import LABELS_FR

CATEGORIES = {"chair", "bottle", "backpack", "laptop"}


class Alerts:
    def __init__(self):
        self.reset()

    def reset(self):
        self.sequence = None
        self.candidates = {}
        self.last_sample = None
        self.last_alert = -math.inf
        self.cooldowns = {}

    def observe(self, batch, now, language="en", enabled=False, busy=False):
        if not enabled or batch is None:
            self.candidates = {}
            self.last_sample = None
            return None
        sequence = batch["sequence"]
        if self.sequence is not None and sequence <= self.sequence:
            return None
        self.sequence = sequence
        if self.last_sample is None or now - self.last_sample > 1.5:
            self.candidates = {}
        self.last_sample = now
        labels = {
            obj["label"]
            for obj in batch["objects"]
            if obj["label"] in CATEGORIES and obj["confidence"] >= 0.8
        }
        self.candidates = {label: self.candidates.get(label, 0) + 1 for label in labels}
        if busy or now - self.last_alert < 8:
            return None
        label = next(
            (
                label
                for label in sorted(labels)
                if self.candidates[label] >= 2
                and now - self.cooldowns.get(label, -math.inf) >= 30
            ),
            None,
        )
        if label is None:
            return None
        self.last_alert = now
        self.cooldowns[label] = now
        return {
            "label": label,
            "text": (
                "Objet détecté dans la vue de la caméra : " + LABELS_FR[label] + "."
            )
            if language == "fr"
            else (label.capitalize() + " detected in the camera view."),
            "language": language,
            "sequence": sequence,
            "experimental": True,
        }
