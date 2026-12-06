import cv2

import advice
import classifier
from severity import estimate_severity

PREDICT = classifier.load()
DEMO_MODE = PREDICT is None

MAX_SIDE = 1024.0


def analyze(bgr, demo_label=None):
    height, width = bgr.shape[:2]
    shrink = MAX_SIDE / max(height, width)
    if shrink < 1.0:
        bgr = cv2.resize(bgr, (int(width * shrink), int(height * shrink)),
                         interpolation=cv2.INTER_AREA)
        height, width = bgr.shape[:2]

    if PREDICT is not None:
        disease_label, confidence = PREDICT(bgr)
        run_mode = "model"
    else:
        disease_label, confidence = (demo_label or "Tomato___Early_blight"), None
        run_mode = "demo"

    severity = estimate_severity(bgr, disease_label)
    severity_level = severity["level"]

    messages = []
    if severity["note"]:
        messages.append(severity["note"])
    if not severity["reliable"]:
        messages.append("The leaf was not found clearly - retake the photo "
                        "with one leaf on a plain background.")
    if advice.kind_of(disease_label) == "viral" and \
            not any("viral" in msg.lower() for msg in messages):
        messages.append("Viral disease: the severity value is approximate.")

    overlay_full = cv2.resize(severity["overlay"], (width, height),
                              interpolation=cv2.INTER_LINEAR)

    return {
        "mode": run_mode,
        "label": disease_label,
        "disease": advice.display_name(disease_label),
        "confidence": confidence,
        "level": severity_level,
        "severity_index": round(float(severity["severity_pct"]), 1),
        "advice": advice.get_advice(disease_label, severity_level),
        "notes": messages,
        "reliable": bool(severity["reliable"]),
        "overlay": overlay_full,
        "footer": advice.GENERAL_FOOTER,
    }
