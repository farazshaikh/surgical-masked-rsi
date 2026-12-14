import json
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont

BASE = "/wrk/tmp/marathi_test"
OUT_MP4 = f"{BASE}/rsi_demo/rsi_progression.mp4"
HISTORY = json.load(open(f"{BASE}/rsi_demo/rsi_history.json"))

W, H = 1920, 1080
FPS = 30

# Editorial / Non-AI archival palette
BG = (250, 249, 246)           # #FAF9F6 warm paper
SURFACE = (255, 255, 255)      # #FFFFFF
TINT = (244, 243, 239)         # #F4F3EF
INK = (20, 20, 20)             # #141414
INK2 = (74, 74, 72)            # #4A4A48
INK3 = (118, 117, 112)         # #767570
RULE = (214, 212, 206)         # #D6D4CE
PASS = (27, 94, 58)            # #1B5E3A muted forest
PASS_BG = (236, 245, 239)
WARN = (138, 90, 0)            # #8A5A00 muted ochre
WARN_BG = (250, 244, 230)
FAIL = (155, 44, 44)           # #9B2C2C muted brick
FAIL_BG = (249, 236, 236)

FONT_SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

def fnt(path, size):
    return ImageFont.truetype(path, size)

F_TITLE = fnt(FONT_SERIF_B, 25)
F_SUB = fnt(FONT_SANS, 15)
F_CARD_NAME = fnt(FONT_SERIF_B, 17)
F_CARD_TRAIT = fnt(FONT_SANS, 12)
F_CARD_SCORE = fnt(FONT_MONO_B, 24)
F_CARD_TAG = fnt(FONT_SANS_B, 11)
F_STAGE_HDR = fnt(FONT_SERIF_B, 21)
F_STAGE_SUB = fnt(FONT_SANS, 13)
F_PILL = fnt(FONT_SANS_B, 12)
F_BIG_RSI = fnt(FONT_MONO_B, 42)
F_MET_LBL = fnt(FONT_SANS, 14)
F_MET_VAL = fnt(FONT_MONO_B, 16)
F_SMALL = fnt(FONT_SANS, 12)
F_SMALL_B = fnt(FONT_SANS_B, 12)
F_CHART_LBL = fnt(FONT_MONO, 11)

CAST = [
    ("Riya",  "sitcom_cast/f1_riya.png",  "Dark Curls · Green"),
    ("Chloe", "sitcom_cast/f2_chloe.png", "Copper · Gold Glasses"),
    ("Zara",  "sitcom_cast/f3_zara.png",  "Micro-Braids · Burgundy"),
    ("Mateo", "sitcom_cast/f4_mateo.png", "Dark Waves · Scruff"),
    ("Sam",   "sitcom_cast/f5_sam.png",   "Two-Block · Cobalt"),
    ("Liam",  "sitcom_cast/f6_liam.png",  "Blonde · Full Beard"),
]

# Preload and resize portraits & iteration frames
PORTRAITS = {}
for name, rel, _ in CAST:
    im = Image.open(f"{BASE}/{rel}").convert("RGB")
    PORTRAITS[name] = im.resize((126, 174), Image.LANCZOS)

IMG_W, IMG_H = 1260, 720  # exact 1.75 aspect ratio (1344x768)
ITER_IMGS = {}
for item in HISTORY:
    it = item["iter"]
    raw = Image.open(f"{BASE}/{item['img']}").convert("RGB").resize((IMG_W, IMG_H), Image.LANCZOS)
    ann = Image.open(f"{BASE}/{item['annot']}").convert("RGB").resize((IMG_W, IMG_H), Image.LANCZOS)
    ITER_IMGS[it] = (raw, ann)

ITER_META = {
    0: ("Iteration 0 — Uncorrected 6-Person Baseline", "BASELINE", TINT, INK2,
        "4 of 6 characters drift below 0.60 FaceNet threshold (Sam 0.411, Mateo 0.465, Riya 0.532, Chloe 0.592)."),
    1: ("Iteration 1 — Full-Frame Re-Edit (Attempt 1)", "REJECTED · COLLATERAL DRIFT", FAIL_BG, FAIL,
        "Riya improved (+0.114), but global attention perturbed Chloe (-0.181) & Zara (-0.197). Guard rejected."),
    2: ("Iteration 2 — Full-Frame Re-Edit (Attempt 2)", "REJECTED · COLLATERAL DRIFT", FAIL_BG, FAIL,
        "Sam (+0.121) & Riya (+0.134) rose, but Chloe (-0.157) & Zara (-0.175) regressed. Guard rejected."),
    3: ("Iteration 3 — Full-Frame Re-Edit (Attempt 3)", "REJECTED · COLLATERAL DRIFT", FAIL_BG, FAIL,
        "Full-frame diffusion re-editing failed to converge monotonically across 3 seeds. Guard rejected."),
    4: ("Iteration 4 — Surgical Face-Crop Masked RSI", "ACCEPTED · 6/6 VERIFIED PASS", PASS_BG, PASS,
        "Isolated 2.2x face-crop repair lifted all 4 drifted faces cleanly above 0.68 with 0.000 collateral drift."),
}

BASE_COS = {k: v["cos"] for k, v in HISTORY[0]["metrics"]["per_char"].items()}

def score_color(cos):
    if cos >= 0.60:
        return PASS, PASS_BG, "PASS"
    if cos >= 0.48:
        return WARN, WARN_BG, "DRIFT"
    return FAIL, FAIL_BG, "FAIL"

def draw_frame(iter_idx, phase, reveal_alpha, wipe_x=None):
    """
    phase: 'clean_pre', 'score', 'clean_post', 'finale'
    reveal_alpha: 0.0 (raw image) .. 1.0 (annotated overlay)
    """
    canvas = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(canvas)
    item = HISTORY[iter_idx]
    m = item["metrics"]
    show_scores = (phase in ("score", "clean_post", "finale"))

    # Top hairline rule & compact header
    draw.rectangle([36, 14, W - 36, 17], fill=INK)
    draw.text((36, 22), "Surgical Face-Crop Masked RSI  —  6-Character Identity Verification Loop", font=F_TITLE, fill=INK)
    draw.text((W - 36, 29), "vanalysis · FaceNet 512-D (VGGFace2) · MiniMax-H3", font=F_SUB, fill=INK3, anchor="ra")

    # ===================== TOP STRIP: 6 CANONICAL PORTRAITS =====================
    top_y = 60
    card_w = 296
    card_h = 194
    gap = 14
    for idx, (name, _, trait) in enumerate(CAST):
        cx = 36 + idx * (card_w + gap)
        cos = m["per_char"][name]["cos"]
        col, col_bg, tag = score_color(cos)

        # Card border (subtle highlight when showing scores on Iter 4 repaired or regression)
        border_col = RULE
        if show_scores:
            if iter_idx == 4 and name in ("Sam", "Mateo", "Riya", "Chloe"):
                border_col = PASS
            elif iter_idx in (1, 2, 3) and cos < BASE_COS[name] - 0.08:
                border_col = FAIL

        draw.rectangle([cx, top_y, cx + card_w, top_y + card_h], fill=SURFACE, outline=border_col, width=2 if border_col != RULE else 1)
        # Portrait
        canvas.paste(PORTRAITS[name], (cx + 10, top_y + 10))
        draw.rectangle([cx + 10, top_y + 10, cx + 136, top_y + 184], outline=RULE, width=1)

        # Right column inside card
        tx = cx + 148
        draw.text((tx, top_y + 12), f"{idx+1}. {name}", font=F_CARD_NAME, fill=INK)
        draw.text((tx, top_y + 34), trait, font=F_CARD_TRAIT, fill=INK3)
        draw.line([tx, top_y + 54, cx + card_w - 10, top_y + 54], fill=RULE, width=1)

        if show_scores:
            draw.text((tx, top_y + 62), "FACENET COS", font=F_CARD_TAG, fill=INK3)
            draw.text((tx, top_y + 78), f"{cos:.3f}", font=F_CARD_SCORE, fill=col)

            # Progress bar (0.0 .. 1.0) with 0.60 pass tick
            bx1, bx2 = tx, cx + card_w - 12
            by1, by2 = top_y + 112, top_y + 122
            draw.rectangle([bx1, by1, bx2, by2], fill=TINT, outline=RULE, width=1)
            fill_w = int((bx2 - bx1) * max(0.0, min(1.0, cos)))
            draw.rectangle([bx1, by1, bx1 + fill_w, by2], fill=col)
            # 0.60 threshold tick
            tick_x = bx1 + int((bx2 - bx1) * 0.60)
            draw.line([tick_x, by1 - 3, tick_x, by2 + 3], fill=INK, width=1)

            # Status + delta vs baseline
            delta = cos - BASE_COS[name]
            if iter_idx == 0:
                status_txt = tag
            elif abs(delta) < 0.001:
                status_txt = f"{tag} · LOCKED"
            else:
                sign = "+" if delta > 0 else ""
                status_txt = f"{tag} ({sign}{delta:.2f})"
            draw.rectangle([tx, top_y + 134, cx + card_w - 12, top_y + 160], fill=col_bg, outline=col, width=1)
            draw.text(((tx + cx + card_w - 12) // 2, top_y + 147), status_txt, font=F_CARD_TAG, fill=col, anchor="mm")
        else:
            draw.text((tx, top_y + 76), "REFERENCE", font=F_CARD_TAG, fill=INK3)
            draw.text((tx, top_y + 94), "Evaluating...", font=F_SMALL, fill=INK3)
            bx1, bx2 = tx, cx + card_w - 12
            draw.rectangle([bx1, top_y + 116, bx2, top_y + 124], fill=TINT, outline=RULE, width=1)

    # ===================== MAIN STAGE HEADER =====================
    sh_y = 268
    title_str, verdict_str, v_bg, v_col, desc_str = ITER_META[iter_idx]
    if phase == "finale":
        title_str = "Before vs. After  —  Uncorrected Baseline (65.94)  vs.  Surgical Masked RSI (79.55)"
        verdict_str = "+13.61 RSI · 6/6 VERIFIED"
        v_bg, v_col = PASS_BG, PASS

    draw.rectangle([36, sh_y, W - 36, sh_y + 52], fill=SURFACE, outline=RULE, width=1)
    draw.text((52, sh_y + 14), title_str, font=F_STAGE_HDR, fill=INK)

    # Phase pill (1. Image -> 2. Embedding Score -> 3. Same Image)
    if phase == "clean_pre":
        p_txt, p_bg, p_col = "STEP 1 / 3  ·  GENERATED IMAGE", TINT, INK
    elif phase == "score":
        p_txt, p_bg, p_col = "STEP 2 / 3  ·  EMBEDDING SCORE OVERLAY", PASS_BG if iter_idx == 4 else (WARN_BG if iter_idx == 0 else FAIL_BG), (PASS if iter_idx == 4 else (WARN if iter_idx == 0 else FAIL))
    elif phase == "clean_post":
        p_txt, p_bg, p_col = "STEP 3 / 3  ·  CLEAN VERIFIED IMAGE", TINT, INK
    else:
        p_txt, p_bg, p_col = "FINAL COMPARISON  ·  BASELINE  →  SURGICAL RSI", PASS_BG, PASS

    px2 = W - 52
    px1 = px2 - 360
    draw.rectangle([px1, sh_y + 10, px2, sh_y + 42], fill=p_bg, outline=p_col, width=1)
    draw.text(((px1 + px2) // 2, sh_y + 26), p_txt, font=F_PILL, fill=p_col, anchor="mm")

    # ===================== LEFT: MAIN ENSEMBLE IMAGE =====================
    img_x, img_y = 36, 332
    raw_im, ann_im = ITER_IMGS[iter_idx]
    if phase == "finale" and wipe_x is not None:
        base_raw, _ = ITER_IMGS[0]
        final_raw, _ = ITER_IMGS[4]
        comp = base_raw.copy()
        wx = max(0, min(IMG_W, int(wipe_x)))
        if wx > 0:
            comp.paste(final_raw.crop((0, 0, wx, IMG_H)), (0, 0))
        canvas.paste(comp, (img_x, img_y))
        if 4 < wx < IMG_W - 4:
            draw.line([img_x + wx, img_y, img_x + wx, img_y + IMG_H], fill=SURFACE, width=3)
            draw.line([img_x + wx, img_y, img_x + wx, img_y + IMG_H], fill=INK, width=1)
        # Corner labels
        if wx > 230:
            draw.rectangle([img_x + 14, img_y + 14, img_x + 258, img_y + 44], fill=SURFACE, outline=PASS, width=1)
            draw.text((img_x + 24, img_y + 22), "SURGICAL RSI · 79.55 (6/6 PASS)", font=F_SMALL_B, fill=PASS)
        if wx < IMG_W - 230:
            draw.rectangle([img_x + IMG_W - 252, img_y + 14, img_x + IMG_W - 14, img_y + 44], fill=SURFACE, outline=INK2, width=1)
            draw.text((img_x + IMG_W - 242, img_y + 22), "BASELINE · 65.94 (2/6 PASS)", font=F_SMALL_B, fill=INK2)
    else:
        if reveal_alpha <= 0.001:
            shown = raw_im
        elif reveal_alpha >= 0.999:
            shown = ann_im
        else:
            shown = Image.blend(raw_im, ann_im, reveal_alpha)
        canvas.paste(shown, (img_x, img_y))
    draw.rectangle([img_x, img_y, img_x + IMG_W, img_y + IMG_H], outline=RULE, width=1)

    # ===================== RIGHT: TELEMETRY & TRAJECTORY RAIL =====================
    rx = img_x + IMG_W + 18
    rw = W - 36 - rx
    ry = img_y
    rh = IMG_H
    draw.rectangle([rx, ry, rx + rw, ry + rh], fill=SURFACE, outline=RULE, width=1)

    pad = 22
    y_cur = ry + 18
    draw.text((rx + pad, y_cur), "COMPOSITE RSI SCORE", font=F_CARD_TAG, fill=INK3)
    y_cur += 20

    if show_scores:
        score_col = PASS if iter_idx == 4 else (INK if iter_idx == 0 else FAIL)
        draw.text((rx + pad, y_cur), f"{m['composite']:.2f}", font=F_BIG_RSI, fill=score_col)
        draw.text((rx + pad + 148, y_cur + 22), "/ 100", font=F_SUB, fill=INK3)
        if iter_idx > 0:
            d_rsi = m["composite"] - HISTORY[0]["metrics"]["composite"]
            dsign = "+" if d_rsi > 0 else ""
            dcol = PASS if d_rsi > 0 else FAIL
            draw.text((rx + rw - pad, y_cur + 16), f"{dsign}{d_rsi:.2f} vs base", font=F_MET_VAL, fill=dcol, anchor="ra")
    else:
        draw.text((rx + pad, y_cur), "— . —", font=F_BIG_RSI, fill=INK3)
        draw.text((rx + pad + 148, y_cur + 22), "awaiting eval", font=F_SUB, fill=INK3)

    y_cur += 58
    # Verdict box
    if show_scores:
        draw.rectangle([rx + pad, y_cur, rx + rw - pad, y_cur + 36], fill=v_bg, outline=v_col, width=1)
        draw.text((rx + rw // 2, y_cur + 18), verdict_str, font=F_PILL, fill=v_col, anchor="mm")
    else:
        draw.rectangle([rx + pad, y_cur, rx + rw - pad, y_cur + 36], fill=TINT, outline=RULE, width=1)
        draw.text((rx + rw // 2, y_cur + 18), "VISUAL INSPECTION (BEFORE SCORING)", font=F_PILL, fill=INK3, anchor="mm")

    y_cur += 50
    draw.line([rx + pad, y_cur, rx + rw - pad, y_cur], fill=RULE, width=1)
    y_cur += 14
    draw.text((rx + pad, y_cur), "5-SIGNAL VERIFICATION METRICS", font=F_CARD_TAG, fill=INK3)
    y_cur += 24

    n_pass = sum(1 for v in m["per_char"].values() if v["cos"] >= 0.60)
    rows = [
        ("Mean FaceNet 512-D ID", f"{m['id_mean']:.3f}", PASS if m["id_mean"] >= 0.65 else INK),
        ("Min (Worst-Case) ID", f"{m['id_min']:.3f}", PASS if m["id_min"] >= 0.60 else FAIL),
        ("Min Inter-Cast Swap Margin", f"+{m['margin_min']:.3f}", PASS if m["margin_min"] >= 0.45 else INK),
        ("Skin Sharpness (Laplacian)", f"{m['sharp_mean']:.3f}", INK),
        ("CIELAB Skin Color Lock", f"{m['color_mean']:.3f}", INK),
        ("Cast Pass Rate (≥ 0.60)", f"{n_pass} / 6", PASS if n_pass == 6 else (WARN if n_pass >= 2 else FAIL)),
    ]
    for lbl, val, vcol in rows:
        draw.text((rx + pad, y_cur), lbl, font=F_MET_LBL, fill=INK2)
        draw.text((rx + rw - pad, y_cur), val if show_scores else "—", font=F_MET_VAL, fill=vcol if show_scores else INK3, anchor="ra")
        y_cur += 29
        draw.line([rx + pad, y_cur - 5, rx + rw - pad, y_cur - 5], fill=(236, 234, 228), width=1)

    # Note text (wrapped cleanly)
    y_cur += 8
    words = desc_str.split()
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if len(test) > 54:
            lines.append(cur)
            cur = w
        else:
            cur = test
    if cur:
        lines.append(cur)
    for ln in lines[:3]:
        draw.text((rx + pad, y_cur), ln, font=F_SMALL, fill=INK2)
        y_cur += 18

    # ===================== MINI TRAJECTORY CHART =====================
    ch_x1 = rx + pad + 30
    ch_x2 = rx + rw - pad - 10
    ch_y1 = ry + rh - 185
    ch_y2 = ry + rh - 42
    draw.line([rx + pad, ch_y1 - 24, rx + rw - pad, ch_y1 - 24], fill=RULE, width=1)
    draw.text((rx + pad, ch_y1 - 18), "RSI TRAJECTORY (ITER 0 → ITER 4)", font=F_CARD_TAG, fill=INK3)

    # Axes
    draw.line([ch_x1, ch_y2, ch_x2, ch_y2], fill=INK2, width=1)
    draw.line([ch_x1, ch_y1, ch_x1, ch_y2], fill=INK2, width=1)
    for val in (55, 65, 75, 85):
        gy = ch_y2 - int((val - 50) / 36.0 * (ch_y2 - ch_y1))
        draw.line([ch_x1, gy, ch_x2, gy], fill=(235, 233, 228), width=1)
        draw.text((ch_x1 - 6, gy), str(val), font=F_CHART_LBL, fill=INK3, anchor="rm")

    # Baseline dashed line at 65.94
    by_ref = ch_y2 - int((65.94 - 50) / 36.0 * (ch_y2 - ch_y1))
    for dx in range(ch_x1, ch_x2, 10):
        draw.line([dx, by_ref, min(ch_x2, dx + 5), by_ref], fill=INK3, width=1)

    max_plot_iter = iter_idx if show_scores else max(-1, iter_idx - 1)
    pts = []
    for k in range(5):
        px = ch_x1 + int(k / 4.0 * (ch_x2 - ch_x1 - 24)) + 12
        val = HISTORY[k]["metrics"]["composite"]
        py = ch_y2 - int((val - 50) / 36.0 * (ch_y2 - ch_y1))
        pts.append((px, py, val))
        draw.text((px, ch_y2 + 12), f"I{k}", font=F_CHART_LBL, fill=PASS if k == 4 and max_plot_iter >= 4 else INK3, anchor="mm")

    # Draw lines for plotted iterations
    if max_plot_iter >= 1:
        ff_end = min(max_plot_iter, 3)
        for k in range(ff_end):
            draw.line([pts[k][0], pts[k][1], pts[k+1][0], pts[k+1][1]], fill=FAIL, width=2)
    if max_plot_iter >= 4:
        draw.line([pts[0][0], pts[0][1], pts[4][0], pts[4][1]], fill=PASS, width=3)

    for k in range(max_plot_iter + 1):
        px, py, val = pts[k]
        pcol = INK if k == 0 else (PASS if k == 4 else FAIL)
        r = 6 if k == iter_idx else 4
        draw.ellipse([px - r, py - r, px + r, py + r], fill=pcol, outline=SURFACE, width=1)
        if k in (0, 4) or k == iter_idx:
            ly = py - 14 if k in (0, 2, 4) else py + 14
            draw.text((px, ly), f"{val:.1f}", font=F_CHART_LBL, fill=pcol, anchor="mm")

    return canvas


def main():
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-profile:v", "main", "-level", "4.0", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    def emit(img, count=1):
        raw = img.tobytes()
        for _ in range(count):
            proc.stdin.write(raw)

    # 5 iterations, each with 3-beat rhythm:
    #   Beat 1: Clean image (1.5s = 45 frames)
    #   Fade in overlay (0.33s = 10 frames)
    #   Beat 2: Embedding score overlay (2.5s = 75 frames; 3.0s on Iter 4)
    #   Fade back to clean image (0.33s = 10 frames)
    #   Beat 3: Same clean image (1.5s = 45 frames; 2.0s on Iter 4)
    for it in range(5):
        # Beat 1: Clean generated image
        emit(draw_frame(it, "clean_pre", 0.0), 45)
        # Smooth crossfade to score overlay
        for f in range(1, 11):
            emit(draw_frame(it, "score", f / 10.0), 1)
        # Beat 2: Hold embedding score overlay
        emit(draw_frame(it, "score", 1.0), 90 if it == 4 else 72)
        # Smooth crossfade back to clean image
        for f in range(9, -1, -1):
            emit(draw_frame(it, "clean_post", f / 10.0), 1)
        # Beat 3: Hold same clean image
        emit(draw_frame(it, "clean_post", 0.0), 60 if it == 4 else 42)

    # Finale: Smooth Before -> After split-wipe (2.0s wipe + 2.0s hold on final)
    for f in range(60):
        t = f / 59.0
        # ease-in-out
        e = t * t * (3 - 2 * t)
        emit(draw_frame(4, "finale", 0.0, wipe_x=int(e * IMG_W)), 1)
    emit(draw_frame(4, "finale", 0.0, wipe_x=IMG_W), 60)

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed ({rc}):\n{err[-1000:]}")
    print("RENDERED_OK:", OUT_MP4, os.path.getsize(OUT_MP4))

if __name__ == "__main__":
    main()
