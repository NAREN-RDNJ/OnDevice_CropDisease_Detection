import cv2
import numpy as np

SIZE = 256

DEFAULTS = {
    "h_lo": 30,
    "h_hi": 85,
    "s_min": 40,
    "v_min": 40,
    "open_k": 3,
    "erode": 2,
    "lesion_mode": "adaptive",
    "b_w": 0.5,
    "merge_k": 0,
    "sep_min": 6,
    "leaf_mode": "hybrid",
    "shadow_frac": 0.3,
    "dead_a": -2.0,
    "bg_min": 14.0,
    "close_k": 15,
    "mild": 24.5,
    "severe": 45,
}

HEALTHY_KEYWORDS = ("healthy",)
VIRAL_KEYWORDS = ("virus", "mosaic", "curl")


def _biggest_blob_filled(binary):
    contours = cv2.findContours(binary, cv2.RETR_EXTERNAL,
                                cv2.CHAIN_APPROX_SIMPLE)[-2]
    result = np.zeros_like(binary)
    if contours:
        biggest = max(contours, key=cv2.contourArea)
        cv2.drawContours(result, [biggest], -1, 255, -1)
    return result


def _saturation_mask(image):
    hsv_img = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    sat_blur = cv2.GaussianBlur(hsv_img[:, :, 1], (5, 5), 0)
    _, binary = cv2.threshold(sat_blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary


def _chroma_mask(image):
    lab_img = cv2.cvtColor(cv2.GaussianBlur(image, (5, 5), 0),
                           cv2.COLOR_BGR2LAB).astype(np.float32)
    chroma = np.sqrt((lab_img[:, :, 1] - 128.0) ** 2 + (lab_img[:, :, 2] - 128.0) ** 2)
    chroma_u8 = np.clip(chroma * 4.0, 0, 255).astype(np.uint8)
    _, binary = cv2.threshold(chroma_u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary


def _hybrid_mask(image, shadow_frac=0.45):
    chroma_part = _chroma_mask(image)
    sat_part = _saturation_mask(image)
    lab_img = cv2.cvtColor(cv2.GaussianBlur(image, (5, 5), 0), cv2.COLOR_BGR2LAB)
    lightness = lab_img[:, :, 0].astype(np.float32)
    border = 8
    border_pixels = np.concatenate([lightness[:border].ravel(),
                                    lightness[-border:].ravel(),
                                    lightness[:, :border].ravel(),
                                    lightness[:, -border:].ravel()])
    shadow_floor = shadow_frac * float(np.percentile(border_pixels, 75))
    recovered = ((sat_part > 0) & (chroma_part == 0) &
                 (lightness > shadow_floor)).astype(np.uint8) * 255
    return cv2.bitwise_or(chroma_part, recovered)


def _background_diff_mask(image, min_dist):
    lab_img = cv2.cvtColor(cv2.GaussianBlur(image, (5, 5), 0), cv2.COLOR_BGR2LAB)
    lab_img = lab_img.astype(np.float32)
    border = 8
    border_pixels = np.concatenate([lab_img[:border].reshape(-1, 3),
                                    lab_img[-border:].reshape(-1, 3),
                                    lab_img[:, :border].reshape(-1, 3),
                                    lab_img[:, -border:].reshape(-1, 3)])
    bg_color = np.median(border_pixels, axis=0)
    distance = np.sqrt(((lab_img - bg_color) ** 2).sum(axis=2))
    return (distance > min_dist).astype(np.uint8) * 255


def _leaf_mask_color(image, mode="combined", bg_min=14.0, close_k=15, shadow_frac=0.45):
    if mode == "chroma":
        binary = _chroma_mask(image)
    elif mode == "hybrid":
        binary = _hybrid_mask(image, shadow_frac)
    else:
        binary = _saturation_mask(image)
        if mode == "combined":
            binary = cv2.bitwise_or(binary, _background_diff_mask(image, bg_min))
    close_size = max(7, int(close_k))
    close_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close_size, close_size))
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, close_kernel)
    open_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, open_kernel)
    return _biggest_blob_filled(binary)


def _leaf_mask_grabcut(image):
    height, width = image.shape[:2]
    gc_mask = np.zeros((height, width), np.uint8)
    bg_model = np.zeros((1, 65), np.float64)
    fg_model = np.zeros((1, 65), np.float64)
    box = (int(0.04 * width), int(0.04 * height), int(0.92 * width), int(0.92 * height))
    try:
        cv2.grabCut(image, gc_mask, box, bg_model, fg_model, 3, cv2.GC_INIT_WITH_RECT)
    except cv2.error:
        return np.full((height, width), 255, np.uint8)
    foreground = np.where((gc_mask == cv2.GC_FGD) | (gc_mask == cv2.GC_PR_FGD),
                          255, 0).astype(np.uint8)
    return _biggest_blob_filled(foreground)


def leaf_mask(bgr, p=None):
    cfg = dict(DEFAULTS)
    if p:
        cfg.update(p)
    color_mask = _leaf_mask_color(bgr, cfg["leaf_mode"], cfg["bg_min"],
                                  cfg["close_k"], cfg["shadow_frac"])
    coverage = float(cv2.countNonZero(color_mask)) / color_mask.size
    if coverage < 0.08 or coverage > 0.97:
        gc_result = _leaf_mask_grabcut(bgr)
        gc_coverage = float(cv2.countNonZero(gc_result)) / gc_result.size
        if 0.08 <= gc_coverage <= 0.97:
            return gc_result, "grabcut"
    return color_mask, "saturation"


def _lesion_mask_hue(bgr, leaf, p):
    smoothed = cv2.GaussianBlur(bgr, (3, 3), 0)
    hsv_img = cv2.cvtColor(smoothed, cv2.COLOR_BGR2HSV)
    green_area = cv2.inRange(hsv_img, (p["h_lo"], p["s_min"], p["v_min"]),
                             (p["h_hi"], 255, 255))
    return cv2.bitwise_and(leaf, cv2.bitwise_not(green_area))


def _lesion_mask_adaptive(bgr, leaf, p):
    lab_img = cv2.cvtColor(cv2.GaussianBlur(bgr, (3, 3), 0), cv2.COLOR_BGR2LAB)
    lab_img = lab_img.astype(np.float32)
    a_centered = lab_img[:, :, 1] - 128.0
    disease_score = a_centered + p["b_w"] * (lab_img[:, :, 2] - 128.0)
    score_u8 = np.clip(disease_score + 128.0, 0, 255).astype(np.uint8)
    in_leaf = leaf > 0
    leaf_scores = score_u8[in_leaf]
    if leaf_scores.size < 200:
        return np.zeros_like(leaf)

    def fallback_no_split():
        if float(np.median(a_centered[in_leaf])) >= p.get("dead_a", -2.0):
            return in_leaf.astype(np.uint8) * 255
        return np.zeros_like(leaf)

    cutoff, _ = cv2.threshold(leaf_scores.reshape(-1, 1), 0, 255,
                              cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    low_group = leaf_scores[leaf_scores <= cutoff]
    high_group = leaf_scores[leaf_scores > cutoff]
    if low_group.size == 0 or high_group.size == 0:
        return fallback_no_split()
    gap = float(high_group.mean()) - float(low_group.mean())
    if gap < p["sep_min"]:
        return fallback_no_split()
    return ((score_u8 > cutoff) & in_leaf).astype(np.uint8) * 255


def lesion_mask(bgr, leaf, p):
    if p.get("lesion_mode", "adaptive") == "adaptive":
        result = _lesion_mask_adaptive(bgr, leaf, p)
    else:
        result = _lesion_mask_hue(bgr, leaf, p)
    if p["open_k"] > 1:
        open_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE,
                                                (p["open_k"], p["open_k"]))
        result = cv2.morphologyEx(result, cv2.MORPH_OPEN, open_kernel)
    if p.get("merge_k", 0) > 1:
        merge_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE,
                                                 (p["merge_k"], p["merge_k"]))
        result = cv2.morphologyEx(result, cv2.MORPH_CLOSE, merge_kernel)
        result = cv2.bitwise_and(result, leaf)
    return result


def level_from_pct(pct, mild=10.0, severe=35.0):
    if pct < mild:
        return "Mild"
    if pct <= severe:
        return "Moderate"
    return "Severe"


def estimate_severity(bgr, disease=None, params=None):
    cfg = dict(DEFAULTS)
    if params:
        cfg.update(params)

    resized = cv2.resize(bgr, (SIZE, SIZE), interpolation=cv2.INTER_AREA)
    label = (disease or "").lower()

    leaf, method = leaf_mask(resized, cfg)
    if cfg["erode"] > 0:
        leaf = cv2.erode(leaf, np.ones((3, 3), np.uint8), iterations=cfg["erode"])
    leaf_px = int(cv2.countNonZero(leaf))

    if any(word in label for word in HEALTHY_KEYWORDS):
        return {"severity_pct": 0.0, "level": "None", "leaf_px": leaf_px,
                "lesion_px": 0, "method": method, "reliable": True,
                "note": "healthy leaf", "overlay": resized.copy(),
                "leaf": leaf, "lesion": np.zeros_like(leaf)}

    lesion = lesion_mask(resized, leaf, cfg)
    lesion_px = int(cv2.countNonZero(lesion))
    pct = 100.0 * lesion_px / max(leaf_px, 1)

    reliable, note = True, ""
    if lesion_px == 0:
        note = "no separable lesion colour found - reported as Mild"
    elif lesion_px >= 0.97 * max(leaf_px, 1):
        note = "no green tissue left - leaf treated as fully diseased"
    if leaf_px < 0.05 * SIZE * SIZE:
        reliable, note = False, "leaf not found"
    elif any(word in label for word in VIRAL_KEYWORDS):
        note = "viral: whole-leaf discolouration, area severity is approximate"

    overlay = resized.copy()
    overlay[lesion > 0] = (0, 0, 255)
    overlay = cv2.addWeighted(resized, 0.5, overlay, 0.5, 0)
    outline = cv2.findContours(leaf, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[-2]
    cv2.drawContours(overlay, outline, -1, (255, 200, 0), 1)

    return {"severity_pct": pct,
            "level": level_from_pct(pct, cfg["mild"], cfg["severe"]),
            "leaf_px": leaf_px, "lesion_px": lesion_px, "method": method,
            "reliable": reliable, "note": note, "overlay": overlay,
            "leaf": leaf, "lesion": lesion}


if __name__ == "__main__":
    import sys
    import time
    if len(sys.argv) < 2:
        print("usage: python severity.py image.jpg [disease_name]")
        sys.exit(1)
    photo = cv2.imread(sys.argv[1])
    if photo is None:
        print("could not read", sys.argv[1])
        sys.exit(1)
    start = time.time()
    outcome = estimate_severity(photo, sys.argv[2] if len(sys.argv) > 2 else None)
    elapsed_ms = (time.time() - start) * 1000.0
    print("severity: %.1f%%  level: %s  leaf_px=%d lesion_px=%d  mask=%s  (%.1f ms)"
          % (outcome["severity_pct"], outcome["level"], outcome["leaf_px"],
             outcome["lesion_px"], outcome["method"], elapsed_ms))
    if outcome["note"]:
        print("note:", outcome["note"])
    cv2.imwrite("overlay.png", outcome["overlay"])
    print("saved overlay.png")
