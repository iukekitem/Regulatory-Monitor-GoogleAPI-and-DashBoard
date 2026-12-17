/**
 * Google Apps Script Web App for Regulatory Radar Source Intake
 *
 * Receives JSON POSTs from docs/submit.html and appends one row per source
 * into the "Submissions" sheet of your Google Spreadsheet.
 *
 * Setup: See docs/GOOGLE_SHEETS_SETUP.md
 */

const SHEET_NAME = "Submissions";
const HEADERS = [
  "submitted_at",
  "status",
  "region",
  "country",
  "jurisdiction",
  "language",
  "agency",
  "source_name",
  "url",
  "type",
  "schedule",
  "multi_sector",
  "keywords",
  "notes",
  "owner_name",
  "owner_email",
];

function getOrCreateSheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName(SHEET_NAME);
  if (!sheet) {
    sheet = ss.insertSheet(SHEET_NAME);
  }
  if (sheet.getLastRow() === 0) {
    sheet.appendRow(HEADERS);
    sheet.getRange(1, 1, 1, HEADERS.length).setFontWeight("bold");
    sheet.setFrozenRows(1);
  }
  return sheet;
}

function doPost(e) {
  try {
    const raw = (e && e.postData && e.postData.contents) ? e.postData.contents : "{}";
    const payload = JSON.parse(raw);
    const sources = Array.isArray(payload.sources) ? payload.sources : [payload];

    const sheet = getOrCreateSheet_();
    const nowIso = new Date().toISOString();

    const rows = sources.map(function (src) {
      return HEADERS.map(function (col) {
        if (col === "submitted_at") return src[col] || nowIso;
        if (col === "status") return src[col] || "pending";
        return src[col] !== undefined && src[col] !== null ? String(src[col]) : "";
      });
    });

    if (rows.length > 0) {
      sheet.getRange(sheet.getLastRow() + 1, 1, rows.length, HEADERS.length).setValues(rows);
    }

    return ContentService.createTextOutput(
      JSON.stringify({ ok: true, rows_added: rows.length })
    ).setMimeType(ContentService.MimeType.JSON);
  } catch (err) {
    return ContentService.createTextOutput(
      JSON.stringify({ ok: false, error: String(err) })
    ).setMimeType(ContentService.MimeType.JSON);
  }
}

function doGet() {
  return ContentService.createTextOutput(
    JSON.stringify({ ok: true, service: "Regulatory Radar Source Intake" })
  ).setMimeType(ContentService.MimeType.JSON);
}
