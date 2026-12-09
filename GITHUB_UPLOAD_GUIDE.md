# Uploading Your QR & Public Analysis Files to GitHub

This bundle includes:

1. `bvgec_public_analysis.html` — Standalone public analysis page with a live QR code (point to `#analysis-section` or any hosted URL), KPI cards, metric tabs (`Production`, `Affordability`, `CO₂ Avoided`), a Chart.js bar chart, and a live JSON editor.
2. `qr_component.py` — Reusable Streamlit helper (`render_public_qr`) for showing a QR code inside your Python dashboard or sidebar.

## Where to Place Each File

- `bvgec_public_analysis.html` -> Repository root (or `public/` / `docs/`)
- `qr_component.py` -> Repository root (alongside `app.py` and `utils.py`)
- `requirements.txt` -> Repository root (add `qrcode[pil]` so cloud environments install it)

## How to Upload and Link to the Analysis

1. Extract `bvgec-github-qr-bundle-v2.zip` (or select individual files) and upload them to your GitHub repository via **Add file -> Upload files** or `git push`.
2. If hosting `bvgec_public_analysis.html` via **GitHub Pages**, enable Pages in **Settings -> Pages**, then set the QR code target URL to your published link ending in `#analysis-section`.
3. If using `qr_component.py` in Streamlit, call `render_public_qr(url="https://your-deployed-link/#analysis-section")` on your target page or sidebar.
