from __future__ import annotations

import base64
import io
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from PIL import Image


STOPWORDS = {
    "the", "a", "an", "and", "or", "in", "on", "at", "near", "with", "of",
    "for", "to", "is", "was", "it", "my", "has", "have", "inside", "very",
    "found", "lost", "item", "report", "left", "dropped", "misplaced",
}


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 3)


def _get_pixels(img: Image.Image):
    return list(img.get_flattened_data() if hasattr(img, "get_flattened_data") else img.getdata())


def _rgb_histogram(img: Image.Image) -> list[float]:
    r_bins = [0] * 8
    g_bins = [0] * 8
    b_bins = [0] * 8
    pixels = _get_pixels(img)
    for r, g, b in pixels:
        r_bins[r // 32] += 1
        g_bins[g // 32] += 1
        b_bins[b // 32] += 1
    total = float(len(pixels)) or 1.0
    return [round(x / total, 4) for x in (r_bins + g_bins + b_bins)]


def _dominant_color_name(rgb: list[float]) -> str:
    r, g, b = rgb
    if max(r, g, b) < 55:
        return "black"
    if min(r, g, b) > 205:
        return "white"
    if abs(r - g) < 18 and abs(g - b) < 18:
        return "grey" if r < 160 else "silver"
    if r > g + 35 and r > b + 35:
        return "brown" if r < 145 and g > 45 else "red"
    if b > r + 25 and b >= g:
        return "navy" if b < 130 else "blue"
    if g >= r and g > b + 15:
        return "olive" if r > 80 else "green"
    if r > 180 and g > 120 and b < 90:
        return "amber"
    return "multicolor"


def extract_image_signature(image_bytes: bytes | None = None, file_path: Path | None = None) -> dict[str, Any]:
    """Compute perceptual aHash + dHash + center-crop RGB histogram (reduces background bias) via Pillow."""
    raw = image_bytes
    if raw is None and file_path and file_path.exists():
        raw = file_path.read_bytes()
    if not raw:
        return {}

    try:
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        w, h = img.size

        # 8x8 grayscale perceptual average hash
        small = img.resize((8, 8), Image.Resampling.LANCZOS).convert("L")
        pixels = _get_pixels(small)
        avg = sum(pixels) / len(pixels)
        ahash = "".join("1" if p >= avg else "0" for p in pixels)

        # 9x8 difference hash (captures edge structure regardless of brightness shift)
        d_img = img.resize((9, 8), Image.Resampling.LANCZOS).convert("L")
        d_pix = _get_pixels(d_img)
        dhash_bits: list[str] = []
        for row in range(8):
            for col in range(8):
                left = d_pix[row * 9 + col]
                right = d_pix[row * 9 + col + 1]
                dhash_bits.append("1" if left > right else "0")
        dhash = "".join(dhash_bits)

        # Center crop (middle 65%) reduces white studio/floor background bias
        cx0, cy0 = int(w * 0.175), int(h * 0.175)
        cx1, cy1 = int(w * 0.825), int(h * 0.825)
        center = img.crop((cx0, cy0, max(cx0 + 16, cx1), max(cy0 + 16, cy1))).resize((64, 64), Image.Resampling.LANCZOS)
        c_pix = _get_pixels(center)
        total = float(len(c_pix)) or 1.0
        mean_rgb = [
            round(sum(p[0] for p in c_pix) / total, 1),
            round(sum(p[1] for p in c_pix) / total, 1),
            round(sum(p[2] for p in c_pix) / total, 1),
        ]
        hist = _rgb_histogram(center)

        return {
            "ahash": ahash,
            "dhash": dhash,
            "hist": hist,
            "mean_rgb": mean_rgb,
            "dominant_color": _dominant_color_name(mean_rgb),
        }
    except Exception:
        return {}


def decode_data_url_image(data_url: str) -> bytes | None:
    if not data_url or "," not in data_url:
        return None
    try:
        _, b64 = data_url.split(",", 1)
        return base64.b64decode(b64)
    except Exception:
        return None


def _cosine_sim(va: list[float], vb: list[float]) -> float:
    if not va or not vb or len(va) != len(vb):
        return 0.0
    dot = sum(x * y for x, y in zip(va, vb))
    na = math.sqrt(sum(x * x for x in va)) or 1.0
    nb = math.sqrt(sum(x * x for x in vb)) or 1.0
    return max(0.0, min(1.0, dot / (na * nb)))


def compute_image_similarity(
    sig_a: dict[str, Any],
    sig_b: dict[str, Any],
    cat_a: str,
    cat_b: str,
    col_a: str,
    col_b: str,
) -> float:
    if sig_a.get("ahash") and sig_b.get("ahash"):
        ha, hb = sig_a["ahash"], sig_b["ahash"]
        ahash_sim = max(0.0, 1.0 - (sum(c1 != c2 for c1, c2 in zip(ha, hb)) / max(len(ha), 1)))

        da, db = sig_a.get("dhash", ""), sig_b.get("dhash", "")
        dhash_sim = (
            max(0.0, 1.0 - (sum(c1 != c2 for c1, c2 in zip(da, db)) / max(len(da), 1)))
            if da and db
            else ahash_sim
        )
        hist_sim = _cosine_sim(sig_a.get("hist") or [], sig_b.get("hist") or [])

        # RGB Euclidean proximity on center object
        rgb_a, rgb_b = sig_a.get("mean_rgb") or [], sig_b.get("mean_rgb") or []
        if len(rgb_a) == 3 and len(rgb_b) == 3:
            rgb_dist = math.sqrt(sum((x - y) ** 2 for x, y in zip(rgb_a, rgb_b)))
            rgb_sim = max(0.0, 1.0 - (rgb_dist / 260.0))
        else:
            rgb_sim = hist_sim

        color_bonus = (
            0.06
            if col_a and col_b and (col_a.lower() in col_b.lower() or col_b.lower() in col_a.lower())
            else 0.0
        )
        raw = 0.28 * ahash_sim + 0.24 * dhash_sim + 0.28 * hist_sim + 0.20 * rgb_sim + color_bonus
        return round(min(100.0, raw * 100.0), 1)

    score = 15.0
    if cat_a == cat_b:
        score += 25.0
    if col_a and col_b and (col_a.lower() in col_b.lower() or col_b.lower() in col_a.lower()):
        score += 25.0
    return round(score, 1)


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if len(w) > 1 and w not in STOPWORDS}


def shared_keywords(item_a: dict[str, Any], item_b: dict[str, Any]) -> list[str]:
    ta = _tokenize(f"{item_a['title']} {item_a.get('brand','')} {item_a.get('color','')} {item_a['description']}")
    tb = _tokenize(f"{item_b['title']} {item_b.get('brand','')} {item_b.get('color','')} {item_b['description']}")
    return sorted(ta & tb)


def compute_text_similarity(item_a: dict[str, Any], item_b: dict[str, Any]) -> float:
    text_a = f"{item_a['title']} {item_a['category']} {item_a.get('brand','')} {item_a.get('color','')} {item_a['description']}"
    text_b = f"{item_b['title']} {item_b['category']} {item_b.get('brand','')} {item_b.get('color','')} {item_b['description']}"
    tok_a = _tokenize(text_a)
    tok_b = _tokenize(text_b)
    if not tok_a or not tok_b:
        return 0.0
    jaccard = len(tok_a & tok_b) / len(tok_a | tok_b)
    overlap_coef = len(tok_a & tok_b) / min(len(tok_a), len(tok_b))
    cat_bonus = 0.14 if item_a["category"] == item_b["category"] else -0.10
    brand_a, brand_b = (item_a.get("brand") or "").lower().strip(), (item_b.get("brand") or "").lower().strip()
    brand_bonus = 0.18 if brand_a and brand_b and (brand_a in brand_b or brand_b in brand_a) else 0.0
    raw = (0.45 * jaccard + 0.55 * overlap_coef) * 0.85 + cat_bonus + brand_bonus
    return round(max(0.0, min(100.0, raw * 100.0)), 1)


def compute_location_score(lat1: float, lng1: float, lat2: float, lng2: float) -> tuple[float, float]:
    dist_km = haversine_km(lat1, lng1, lat2, lng2)
    score = 100.0 * math.exp(-dist_km / 2.2)
    return round(max(5.0, min(100.0, score)), 1), dist_km


def compute_timestamp_score(lost_ts: str, found_ts: str) -> tuple[float, float]:
    try:
        t_lost = datetime.fromisoformat(lost_ts.replace("Z", "+00:00"))
        t_found = datetime.fromisoformat(found_ts.replace("Z", "+00:00"))
        diff_hours = (t_found - t_lost).total_seconds() / 3600.0
    except Exception:
        return 60.0, 0.0

    if -2.0 <= diff_hours <= 12.0:
        score = 96.0
    elif 12.0 < diff_hours <= 48.0:
        score = 84.0
    elif 48.0 < diff_hours <= 120.0:
        score = 68.0
    elif diff_hours > 120.0:
        score = max(35.0, 65.0 - (diff_hours - 120.0) * 0.2)
    else:
        score = max(15.0, 50.0 + diff_hours * 2.5)
    return round(score, 1), round(diff_hours, 1)


def score_candidate_pair(lost_item: dict[str, Any], found_item: dict[str, Any]) -> dict[str, Any]:
    img_sim = compute_image_similarity(
        lost_item.get("image_signature") or {},
        found_item.get("image_signature") or {},
        lost_item["category"],
        found_item["category"],
        lost_item.get("color", ""),
        found_item.get("color", ""),
    )
    txt_sim = compute_text_similarity(lost_item, found_item)
    loc_score, dist_km = compute_location_score(
        lost_item["latitude"], lost_item["longitude"],
        found_item["latitude"], found_item["longitude"],
    )
    ts_score, diff_hours = compute_timestamp_score(
        lost_item["event_timestamp"], found_item["event_timestamp"]
    )
    keywords = shared_keywords(lost_item, found_item)

    overall = round(
        0.34 * img_sim + 0.34 * txt_sim + 0.18 * loc_score + 0.14 * ts_score,
        1,
    )
    explanation = (
        f"Image {img_sim}%, text/attrs {txt_sim}% ({len(keywords)} shared terms), "
        f"distance {int(round(dist_km * 1000))}m ({loc_score}%), time delta {diff_hours:+.1f}h ({ts_score}%)."
    )
    return {
        "image_similarity": img_sim,
        "text_similarity": txt_sim,
        "location_score": loc_score,
        "timestamp_score": ts_score,
        "overall_score": overall,
        "distance_km": dist_km,
        "time_diff_hours": diff_hours,
        "shared_keywords": keywords,
        "explanation": explanation,
    }
