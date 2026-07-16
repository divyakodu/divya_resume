#!/usr/bin/env node
// Renders a resume.json -> <outDir>/index.html, then prints it -> <outDir>/resume.pdf.
// This is the ONLY thing that should ever produce files under an output dir -- never hand-edit them.
// Usage: node scripts/build.js [path/to/resume.json] [outputDir]
//   Default outputDir is "site" (the live, published GitHub Pages folder).
//   For a tailored/JD-specific draft, pass an outputDir under tailored/<slug>/
//   so you don't overwrite the published resume until it's approved.
//
// Style reference: reference/style-reference-resume.pdf (layout/typography only).
// Content reference: reference/Divya_Kodukula_*.{docx,pdf} + data/resume.json.
// Single-column editorial layout: small photo next to name, serif name /
// sans-serif body, grayscale palette, hairline rules, skills as a two-column
// table. No sidebar, no accent color.

const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const ROOT = path.resolve(__dirname, "..");
const dataPath = path.resolve(ROOT, process.argv[2] || "data/resume.json");
const siteDir = path.resolve(ROOT, process.argv[3] || "site");

const resume = JSON.parse(fs.readFileSync(dataPath, "utf8"));

// Safety guardrail: resume data tagged as HCL-internal (SAP ID present, or
// a @hcltech.com email) may only ever be built into hcl-internal/. This is
// a hard technical block, not just a documentation rule, so a future
// session can't accidentally publish it by pointing the build at site/ or
// tailored/ even if it forgets the hcl-internal-resume skill's instructions.
const internalContact = resume.profile && resume.profile.contact ? resume.profile.contact : {};
const isHclInternal = Boolean(internalContact.sapId) || /@hcltech\.com$/i.test(internalContact.email || "");
const hclInternalRoot = path.join(ROOT, "hcl-internal") + path.sep;
if (isHclInternal && !(siteDir + path.sep).startsWith(hclInternalRoot)) {
  console.error(
    `Refusing to build: ${path.relative(ROOT, dataPath)} contains an internal SAP ID or @hcltech.com email, ` +
    `but the output dir (${path.relative(ROOT, siteDir)}) is outside hcl-internal/. ` +
    `HCL-internal resume data may only be built into hcl-internal/.`
  );
  process.exit(1);
}

function esc(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function title(entry) {
  return entry.titleVariants && entry.titleVariants.default
    ? entry.titleVariants.default
    : entry.title || "";
}

// Bullets are written "Label: rest of sentence" -- bold the label.
function renderLabeledBullet(text) {
  const m = /^([^:]{3,60}):\s*(.*)$/s.exec(text);
  if (!m) return esc(text);
  return `<strong>${esc(m[1])}:</strong> ${esc(m[2])}`;
}

function renderSummary(summary) {
  return summary.map((s) => `<li>${renderLabeledBullet(s)}</li>`).join("\n");
}

function renderSkillsTable(skills) {
  return Object.entries(skills)
    .map(
      ([category, items]) => `
      <div class="skills-row">
        <div class="skills-cat">${esc(category)}</div>
        <div class="skills-list">${items.map(esc).join(", ")}</div>
      </div>`
    )
    .join("\n");
}

function renderExperience(experience) {
  return experience
    .map((job) => {
      const dates = job.dateNote ? esc(job.dateNote) : `${esc(job.start)} - ${esc(job.end)}`;
      return `
      <div class="job">
        <div class="job-header">
          <span class="job-title">${esc(title(job))}</span>
          <span class="job-dates">${dates}</span>
        </div>
        <div class="job-company">${esc(job.company)}</div>
        <ul>
          ${job.bullets.map((b) => `<li>${renderLabeledBullet(b)}</li>`).join("\n          ")}
        </ul>
      </div>`;
    })
    .join("\n");
}

function renderEducation(education) {
  return education
    .map(
      (e) => `<li><strong>${esc(e.degree)}</strong> — ${esc(e.institution)} (${esc(e.detail)}, ${esc(e.year)})</li>`
    )
    .join("\n");
}

function renderList(items) {
  return items.map((i) => `<li>${esc(i)}</li>`).join("\n");
}

const contact = resume.profile.contact;
const photo = resume.profile.photo;

const contactLine = [
  contact.email ? `<a href="mailto:${esc(contact.email)}">${esc(contact.email)}</a>` : null,
  contact.phone ? esc(contact.phone) : null,
  `${esc(resume.profile.location.city)}, ${esc(resume.profile.location.country)}`,
  contact.sapId ? `SAP ID: ${esc(contact.sapId)}` : null,
]
  .filter(Boolean)
  .join(" | ");

// GitHub (short) first, then LinkedIn (long URL) last, on their own line --
// keeps the long URL from wrapping mid-URL when crammed in after other
// contact info on one line.
const linksLine = [
  contact.github ? `<a href="${esc(contact.github)}" target="_blank" rel="noopener">${esc(contact.github.replace(/^https?:\/\//, ""))}</a>` : null,
  contact.linkedin ? `<a href="${esc(contact.linkedin)}" target="_blank" rel="noopener">${esc(contact.linkedin.replace(/^https?:\/\//, ""))}</a>` : null,
]
  .filter(Boolean)
  .join(" | ");

const html = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(resume.profile.name)} - ${esc(title(resume.profile))}</title>
<style>
  :root {
    --text: #111111;
    --muted: #5a5a5a;
    --rule: #d8d8d8;
    --rule-strong: #222222;
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; }
  body {
    font-family: -apple-system, "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    color: var(--text);
    line-height: 1.35;
    font-size: 12.5px;
  }
  .page {
    max-width: 840px;
    margin: 0 auto;
    padding: 36px 40px 30px;
  }
  .toolbar {
    max-width: 840px;
    margin: 0 auto;
    padding: 16px 40px 0;
    text-align: right;
    display: flex;
    justify-content: flex-end;
    gap: 8px;
  }
  .toolbar button {
    font-family: inherit;
    background: var(--rule-strong);
    color: #fff;
    border: none;
    padding: 8px 16px;
    border-radius: 4px;
    cursor: pointer;
    font-size: 13px;
  }
  .toolbar button.secondary {
    background: #fff;
    color: var(--rule-strong);
    border: 1px solid var(--rule-strong);
  }

  /* Header */
  header.page-header {
    display: flex;
    gap: 18px;
    align-items: flex-start;
    padding-bottom: 18px;
    border-bottom: 2px solid var(--rule-strong);
  }
  header.page-header img.photo {
    width: 92px;
    height: 92px;
    object-fit: cover;
    border-radius: 6px;
    flex: none;
  }
  header.page-header .who { flex: 1 1 auto; min-width: 0; }
  header.page-header h1 {
    font-family: Georgia, "Times New Roman", Times, serif;
    font-size: 26px;
    margin: 2px 0 4px;
    font-weight: normal;
  }
  header.page-header .headline {
    font-size: 11.5px;
    font-weight: bold;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--text);
    margin-bottom: 8px;
  }
  header.page-header .contact-line,
  header.page-header .links-line {
    font-size: 12px;
    color: var(--muted);
  }
  header.page-header .links-line { margin-top: 3px; }
  header.page-header .contact-line a,
  header.page-header .links-line a {
    color: var(--muted);
    text-decoration: underline;
  }

  h2.section-title {
    font-size: 11.5px;
    font-weight: bold;
    text-transform: uppercase;
    letter-spacing: 0.18em;
    border-bottom: 1px solid var(--rule);
    padding-bottom: 4px;
    margin: 20px 0 8px;
  }
  h2.section-title:first-of-type { margin-top: 24px; }

  ul { margin: 0; padding-left: 18px; }
  li { margin-bottom: 5px; }

  .skills-row {
    display: flex;
    gap: 16px;
    padding: 3px 0;
    border-bottom: 1px solid #f0f0f0;
  }
  .skills-row:last-child { border-bottom: none; }
  .skills-cat {
    flex: 0 0 190px;
    font-weight: bold;
    font-size: 12.5px;
  }
  .skills-list {
    flex: 1 1 auto;
    color: var(--muted);
    font-size: 12.5px;
  }

  .job { margin-bottom: 12px; }
  .job-header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 12px;
  }
  .job-title { font-weight: bold; font-size: 14px; }
  .job-dates { color: var(--muted); font-size: 12px; white-space: nowrap; }
  .job-company { color: var(--muted); font-size: 12.5px; margin-bottom: 6px; }

  @media (max-width: 600px) {
    .page { padding: 24px 20px 48px; }
    header.page-header { flex-direction: column; align-items: center; text-align: center; }
    header.page-header .contact-line { text-align: center; }
    .skills-row { flex-direction: column; gap: 2px; }
    .skills-cat { flex-basis: auto; }
  }
  @media print {
    .toolbar { display: none; }
    .page { max-width: none; }
  }
</style>
</head>
<body>
<div class="toolbar">
  <a href="resume.pdf" download><button type="button">Download PDF</button></a>
  <a href="resume.docx" download><button type="button" class="secondary">Download DOCX</button></a>
</div>
<div class="page">
  <header class="page-header">
    ${photo ? `<img class="photo" src="${esc(photo)}" alt="${esc(resume.profile.name)}">` : ""}
    <div class="who">
      <h1>${esc(resume.profile.name)}</h1>
      <div class="headline">${esc(title(resume.profile))}</div>
      <div class="contact-line">${contactLine}</div>
      ${linksLine ? `<div class="links-line">${linksLine}</div>` : ""}
    </div>
  </header>

  <h2 class="section-title">Professional Summary</h2>
  <ul>
  ${renderSummary(resume.summary)}
  </ul>

  <h2 class="section-title">Core Skills</h2>
  ${renderSkillsTable(resume.skills)}

  <h2 class="section-title">Professional Experience</h2>
  ${renderExperience(resume.experience)}

  <h2 class="section-title">Education</h2>
  <ul>${renderEducation(resume.education)}</ul>

  <h2 class="section-title">Courses</h2>
  <ul>${renderList(resume.courses)}</ul>

  <h2 class="section-title">Awards</h2>
  <ul>${renderList(resume.awards)}</ul>
</div>
</body>
</html>
`;

fs.mkdirSync(siteDir, { recursive: true });

if (photo) {
  const srcPhoto = path.resolve(ROOT, photo);
  const destPhoto = path.join(siteDir, photo);
  fs.mkdirSync(path.dirname(destPhoto), { recursive: true });
  fs.copyFileSync(srcPhoto, destPhoto);
}

const htmlPath = path.join(siteDir, "index.html");
fs.writeFileSync(htmlPath, html);
console.log(`Wrote ${path.relative(ROOT, htmlPath)}`);

// --- Render to PDF via headless Chrome, so the PDF is a literal snapshot of the HTML ---
const chromeCandidates = [
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  "/Applications/Chromium.app/Contents/MacOS/Chromium",
];
const chrome = chromeCandidates.find((p) => fs.existsSync(p));
if (!chrome) {
  console.warn("No Chrome/Chromium found -- skipping PDF generation.");
  process.exit(0);
}

const pdfPath = path.join(siteDir, "resume.pdf");
execFileSync(chrome, [
  "--headless=new",
  "--disable-gpu",
  "--no-pdf-header-footer",
  `--print-to-pdf=${pdfPath}`,
  "--no-margins",
  `file://${htmlPath}`,
], { stdio: "inherit" });
console.log(`Wrote ${path.relative(ROOT, pdfPath)}`);

// --- Render to DOCX via the python-docx build script ---
const docxScript = path.join(__dirname, "build_docx.py");
const docxPath = path.join(siteDir, "resume.docx");
execFileSync("python3", [docxScript, dataPath, docxPath], { stdio: "inherit" });
console.log(`Wrote ${path.relative(ROOT, docxPath)}`);
