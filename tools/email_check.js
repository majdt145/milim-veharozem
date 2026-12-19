// Gate: the emails api/form.js sends must fit a phone screen.
// Runs the form relay with a fake Resend for every form type and refuses a
// no-wrap table cell with long text: it widens its column and, in RTL, pushes
// every answer off the left edge of a phone (Mostafa's Gmail, 2026-12-18).
// With an out folder it also saves each email as a page: open those at 360 px
// wide and see every answer on screen before the change goes live.
// usage: node tools/email_check.js [path to api/form.js] [out folder]
const fs = require("fs");
const path = require("path");
const apiPath = path.resolve(process.argv[2] || path.join(__dirname, "..", "api", "form.js"));
const outDir = process.argv[3];
const MAX_NOWRAP = 16; // characters; the longest short label today is 12

process.env.RESEND_API_KEY = "test-key";
process.env.FORM_TO_EMAIL = "clinic@example.test";
const handler = require(apiPath);
let sent = null;
global.fetch = async (url, opts) => { sent = JSON.parse(opts.body); return { ok: true, text: async () => "" }; };

const long = "תשובה ארוכה לבדיקה, מספיק ארוכה כדי לעבור לשורה הבאה במסך של טלפון";
const forms = {
  callback: { name: "בדיקה", phone: "050-0000000", branch: "עכו", message: long },
  workshop: { name: "בדיקה", phone: "050-0000000", message: long },
  job: { name: "בדיקה", phone: "050-0000000", position: "קלינאית תקשורת", email: "a@example.test" },
  package: { name: "בדיקה", phone: "050-0000000", city: "עכו", grade: "כיתה ג׳", purpose: long,
    q1: long, q2: "—", q3: long, q4: "—", q5: long, q6: "—", q7: long, q8: long, q9: long },
};

(async () => {
  const fails = [];
  for (const [formType, fields] of Object.entries(forms)) {
    sent = null;
    const attachments = formType === "job" ? [{ filename: "cv.pdf", contentBase64: "AAAA" }] : [];
    await new Promise((resolve) => handler({ method: "POST", body: { formType, lang: "he", fields, attachments, website: "" } },
      { status() { return this; }, json: resolve }));
    if (!sent) { fails.push(`${formType}: no email was built`); continue; }
    for (const m of sent.html.matchAll(/<td[^>]*white-space:\s*nowrap[^>]*>([\s\S]*?)<\/td>/g)) {
      const text = m[1].replace(/<[^>]+>/g, "").trim();
      if (text.length > MAX_NOWRAP) fails.push(`${formType}: no-wrap cell of ${text.length} characters: "${text.slice(0, 40)}"`);
    }
    if (outDir) fs.writeFileSync(path.join(outDir, `email-${formType}.html`),
      '<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="margin:8px">' + sent.html + "</body></html>", "utf8");
  }
  console.log(fails.length ? "FAIL\n" + fails.join("\n") : `PASS: ${Object.keys(forms).length} emails, no long no-wrap cell`);
  process.exit(fails.length ? 1 : 0);
})();
