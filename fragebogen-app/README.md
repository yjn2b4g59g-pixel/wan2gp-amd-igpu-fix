# Fragebögen ausfüllen (Handy-Web-App)

Statische App, läuft komplett im Browser – keine Server, keine Uploads.
Antworten liegen im localStorage; „PDFs erstellen“ füllt die Original-PDFs (pdf-lib) und bietet Teilen/Speichern an.

- `index.html`, `app.js`, `style.css`, `sw.js` (Offline), `manifest.json`
- `forms-data.js` – Fragen + PDF-Zuordnung, erzeugt von `tools/build_forms.py` aus `pdfs/`
- `tools/e2e.js` – Test: füllt alles aus und erzeugt die PDFs

Lokal testen: `python3 -m http.server` im Ordner, dann `http://localhost:8000`.
Hosting: Ordner auf beliebigen statischen Host (z. B. Netlify) legen; auf dem Handy „Zum Home-Bildschirm“.
