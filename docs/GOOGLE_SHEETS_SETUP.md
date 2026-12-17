# Connect the Source Intake Page to Google Sheets (2-Minute Setup)

Your dashboard intake page ([submit.html](submit.html)) works right away in export mode (CSV + YAML), and can also save every submission **automatically into a Google Sheet in your Google account** for free.

## Step 1 — Create the Google Sheet
1. Go to [sheets.new](https://sheets.new) signed into the Google account where you want to store submissions.
2. Name the spreadsheet (e.g., `Regulatory Radar — Source Submissions`).

## Step 2 — Paste the Apps Script
1. In the spreadsheet menu, click **Extensions → Apps Script**.
2. Delete the placeholder `myFunction` code and paste the entire contents of [`scripts/google_sheets_webhook.gs`](../scripts/google_sheets_webhook.gs).
3. Click the **Save** icon (⌘S / Ctrl+S).

## Step 3 — Deploy as a Web App
1. Click **Deploy → New deployment**.
2. Click the gear icon next to *Select type* and choose **Web app**.
3. Set:
   - **Description:** `Regulatory Radar Source Intake`
   - **Execute as:** `Me`
   - **Who has access:** `Anyone` *(required so colleagues without Google accounts can submit from GitHub Pages)*
4. Click **Deploy**, authorize the script when prompted, and copy the **Web app URL** (`https://script.google.com/macros/s/.../exec`).

## Step 4 — Paste the URL into `docs/submit-config.js`
1. Open [`docs/submit-config.js`](submit-config.js).
2. Paste your Web app URL:
   ```js
   window.INTAKE_CONFIG = {
     GOOGLE_SHEETS_WEBHOOK_URL: "https://script.google.com/macros/s/YOUR_SCRIPT_ID/exec",
   };
   ```
3. Commit and push to `main`. Every submission from `submit.html` will now appear instantly as a new row in the `Submissions` tab of your Google Sheet!

## Step 5 — Import & Validate Into Your Monitor
Whenever you're ready to onboard approved sources from your Google Sheet:
1. In Google Sheets, click **File → Download → Comma Separated Values (.csv)**.
2. Run the importer from your terminal:
   ```bash
   python -m monitor.import_sources ~/Downloads/submissions.csv --validate --output sources_imported.yaml
   ```
   - `--validate` tests every URL with `httpx` and tells you which portals are `OK (static)`, `JS-only (0 links)`, or `Blocked / Timeout`—great for sizing proxy needs before scaling.
   - `--region "Latin America"` lets you filter to a single region when exporting regional YAML files.
