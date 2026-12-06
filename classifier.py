
import json
from pathlib import Path

import cv2
import numpy as np
import lightgbm as lgb
from PIL import Image

PROJECT_DIR = Path(__file__).resolve().parent
IMG_SIZE = (128, 128)


def load():
    model = lgb.Booster(
        model_file=str(PROJECT_DIR / "tomato_lightgbm.txt")
    )

    scaler_data = np.load(PROJECT_DIR / "scaler_params.npz")
    mean = scaler_data["mean"]
    scale = scaler_data["scale"]

    with open(PROJECT_DIR / "classes.json", "r") as f:
        classes = json.load(f)

    def predict(bgr):
        if bgr is None:
            raise ValueError("Invalid image")

        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(rgb).resize(IMG_SIZE)
        rgb_arr = np.array(img).astype(np.float32)

        features = []

        for ch in range(3):
            channel = rgb_arr[:, :, ch]
            hist, _ = np.histogram(
                channel, bins=8, range=(0, 255), density=True
            )
            features.extend(hist.tolist())
            features.extend([channel.mean(), channel.std()])

        hsv_arr = np.array(img.convert("HSV")).astype(np.float32)

        for ch in range(3):
            channel = hsv_arr[:, :, ch]
            hist, _ = np.histogram(
                channel, bins=8, range=(0, 255), density=True
            )
            features.extend(hist.tolist())
            features.extend([channel.mean(), channel.std()])

        R = rgb_arr[:, :, 0]
        G = rgb_arr[:, :, 1]
        B = rgb_arr[:, :, 2]

        features.extend([
            (G - R).mean(),
            (G - B).mean(),
            ((G - R) / (G + R + 1e-6)).mean()
        ])

        features = np.array(features, dtype=np.float32)

        if features.size != model.num_feature():
            raise ValueError(
                f"Expected {model.num_feature()} features, got {features.size}"
            )

        scaled = (features - mean) / scale
        probabilities = model.predict(scaled.reshape(1, -1))[0]

        predicted_id = int(np.argmax(probabilities))
        confidence = float(probabilities[predicted_id])

        return classes[predicted_id], confidence

    return predict
