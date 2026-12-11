"""
Pipeline deteksi api — disalin dari notebook Colab (LANGKAH 1-7),
tanpa matplotlib / google.colab supaya ringan dan bisa jalan di Vercel.
Urutan: Citra -> Praproses -> Segmentasi -> Morfologi -> Filter kontur -> Keputusan
"""
import base64
import cv2
import numpy as np

CONFIG = {
    "resize_width":   640,
    "blur_kernel":    5,
    "hsv_lower":      (0, 70, 170),
    "hsv_upper":      (35, 255, 255),
    "strong_v":       230,     # seed: inti api sangat terang
    "min_mean_v":     200,     # rata-rata V gumpalan minimal
    "ycbcr_diff":     40,
    "kernel_size":    5,
    "min_area_ratio": 0.002,
    "min_fire_ratio": 0.005,
}


def preprocess(img_bgr, width=None, blur_k=None):
    width = width or CONFIG["resize_width"]
    blur_k = blur_k or CONFIG["blur_kernel"]
    h, w = img_bgr.shape[:2]
    if w > width:
        scale = width / w
        img_bgr = cv2.resize(img_bgr, (width, int(h * scale)), interpolation=cv2.INTER_AREA)
    return cv2.medianBlur(img_bgr, blur_k)


def segment_hsv(img_bgr):
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    lower = np.array(CONFIG["hsv_lower"], dtype=np.uint8)
    upper = np.array(CONFIG["hsv_upper"], dtype=np.uint8)
    return cv2.inRange(hsv, lower, upper)


def segment_hysteresis(img_bgr):
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    weak = segment_hsv(img_bgr)
    strong = cv2.inRange(hsv, (0, 40, CONFIG["strong_v"]), (40, 255, 255))
    n, labels = cv2.connectedComponents(weak)
    keep = np.unique(labels[strong > 0])
    keep = keep[keep != 0]
    return (np.isin(labels, keep) * 255).astype(np.uint8)


def segment_ycbcr(img_bgr):
    ycrcb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2YCrCb).astype(np.float32)
    Y, Cr, Cb = ycrcb[..., 0], ycrcb[..., 1], ycrcb[..., 2]
    rule = ((Y > Cb) & (Cr > Cb) & (Y > Y.mean()) & (Cb < Cb.mean())
            & (Cr > Cr.mean()) & (np.abs(Cb - Cr) >= CONFIG["ycbcr_diff"]))
    return (rule * 255).astype(np.uint8)


def apply_morphology(mask):
    ks = CONFIG["kernel_size"]
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ks, ks))
    opened = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    closed = cv2.morphologyEx(opened, cv2.MORPH_CLOSE, kernel)
    return opened, closed


def filter_contours(mask, img_bgr):
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    min_area = CONFIG["min_area_ratio"] * mask.shape[0] * mask.shape[1]
    v = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)[..., 2]
    kept = []
    for c in contours:
        if cv2.contourArea(c) < min_area:
            continue
        m = np.zeros(mask.shape, np.uint8)
        cv2.drawContours(m, [c], -1, 255, cv2.FILLED)
        if cv2.mean(v, mask=m)[0] < CONFIG["min_mean_v"]:
            continue
        kept.append(c)
    clean = np.zeros_like(mask)
    cv2.drawContours(clean, kept, -1, 255, thickness=cv2.FILLED)
    return clean, kept


def detect_fire(img_bgr, method="hsv"):
    img = preprocess(img_bgr)
    mask_raw = segment_hysteresis(img) if method == "hsv" else segment_ycbcr(img)
    mask_open, mask_close = apply_morphology(mask_raw)
    mask_final, contours = filter_contours(mask_close, img)

    fire_ratio = float(np.count_nonzero(mask_final)) / mask_final.size
    detected = fire_ratio >= CONFIG["min_fire_ratio"]

    result = img.copy()
    overlay = result.copy()
    overlay[mask_final > 0] = (0, 0, 255)
    result = cv2.addWeighted(overlay, 0.35, result, 0.65, 0)
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        cv2.rectangle(result, (x, y), (x + w, y + h), (0, 255, 0), 2)
    label = f"API TERDETEKSI ({fire_ratio*100:.1f}%)" if detected else "Tidak ada api"
    color = (0, 0, 255) if detected else (0, 200, 0)
    cv2.putText(result, label, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 4)
    cv2.putText(result, label, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

    return {"image": img, "mask_raw": mask_raw, "mask_open": mask_open,
            "mask_close": mask_close, "mask_final": mask_final,
            "contours": contours, "fire_ratio": fire_ratio,
            "detected": detected, "result": result, "method": method}


# ---------- khusus web: ubah hasil jadi JSON + gambar base64 ----------

def _b64(img, ext=".jpg"):
    params = [cv2.IMWRITE_JPEG_QUALITY, 88] if ext == ".jpg" else []
    ok, buf = cv2.imencode(ext, img, params)
    mime = "image/jpeg" if ext == ".jpg" else "image/png"
    return f"data:{mime};base64," + base64.b64encode(buf).decode()


def run_all(img_bgr):
    out = {}
    for method in ("hsv", "ycbcr"):
        r = detect_fire(img_bgr, method)
        out[method] = {
            "detected": bool(r["detected"]),
            "fire_ratio": r["fire_ratio"],
            "regions": len(r["contours"]),
            "stages": [
                {"title": "Citra asli (setelah praproses)", "src": _b64(r["image"])},
                {"title": f"Mask mentah ({method.upper()})", "src": _b64(r["mask_raw"], ".png")},
                {"title": "Setelah opening", "src": _b64(r["mask_open"], ".png")},
                {"title": "Setelah closing", "src": _b64(r["mask_close"], ".png")},
                {"title": "Setelah filter kontur", "src": _b64(r["mask_final"], ".png")},
                {"title": "Hasil deteksi", "src": _b64(r["result"])},
            ],
        }
    out["config"] = {"min_fire_ratio": CONFIG["min_fire_ratio"]}
    return out
