# Surgical Face-Crop Masked RSI for Multi-Character Ensembles

**Unified Live Research Demo (6-Char + 12-Char Ablations & Extended Video):** https://farazshaikh.github.io/surgical-masked-rsi/  
**Standalone 12-Character Scaling Ablation:** https://farazshaikh.github.io/surgical-masked-rsi/ablation_12char.html  
**Research Paper (PDF, 6 pp.):** https://farazshaikh.github.io/surgical-masked-rsi/rsi_demo/surgical_masked_rsi_paper.pdf  
**Research Paper (HTML):** https://farazshaikh.github.io/surgical-masked-rsi/rsi_demo/paper.html  
**1080p Progression Video (6-Char + 12-Char, 61.7s MP4):** https://farazshaikh.github.io/surgical-masked-rsi/rsi_demo/rsi_progression.mp4

## Key Results (`vanalysis` FaceNet 512-D Monotonic Gate)

| Metric | Uncorrected Baseline (Iter 0) | Surgical Masked RSI (Iter 4) | Delta |
| --- | --- | --- | --- |
| Composite RSI Score | `65.94` | **`79.55`** | `+13.61` |
| Mean FaceNet 512-D ID | `0.569` | **`0.729`** | `+0.160` |
| Worst-Case Character ID | `0.411` (`Sam`) | **`0.677`** | `+0.266` |
| Min Inter-Cast Swap Margin | `+0.326` | **`+0.536`** | `+0.210` |
| Verified Cast Pass (`≥ 0.60`) | `2 / 6` | **`6 / 6`** | `0.000` collateral drift |

## Repository Layout

- `index.html` — Editorial research demo page with embedded 1080p progression video, 6 canonical reference portraits, zoomed `Ref | Base | RSI` crop audit, and complete 5-iteration log.
- `ablation_12char.html` — 12-character scaling & 2×6 spatial placement ablation (`12/12` exact slot placement, `12/12` green identity pass, `Min ID 0.715`, `Mean ID 0.784`, `RSI 79.27`, `0.000` collateral drift across 4 back-row surgical repairs).
- `rsi_12char/` — 6 new orthogonal portraits (`f7_nadia.png` … `f12_diego.png`), `Iter 0–2` clean/annotated 12-character composites, zoomed before/after surgical crop pairs, and `rsi_12char_history.json`.
- `rsi_demo/surgical_masked_rsi_paper.pdf` — Publication-grade 6-page research paper.
- `rsi_demo/paper.html` — Print-CSS academic paper source with embedded vector SVG charts.
- `rsi_demo/rsi_progression.mp4` — 1920×1080 30fps progression walkthrough (`Image → Embedding Score → Image` per iteration + Before/After split-wipe).
- `rsi_demo/render_rsi_video.py` — Reproducible `PIL` + `ffmpeg` renderer for `rsi_progression.mp4`.
- `rsi_demo/rsi_history.json` — Ground-truth 5-iteration `vanalysis` evaluation telemetry.
- `sitcom_cast/f1_riya.png` … `f6_liam.png` — 6-axis orthogonal canonical character reference portraits.
