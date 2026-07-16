---
name: tailor-resume
description: Use when the user pastes or references a job description and wants Divya Kodukula's resume tailored/optimized to match it. Produces a JD-specific resume.json, HTML page, PDF, and DOCX without touching the published site until approved.
---

# Tailor Divya's resume to a job description

This project lives at `~/Documents/My Articles/Divya-Resume/`. It manages one
person's resume (Divya Kodukula) across two career framings: DevOps/Automation
and Program Management.

## Source of truth — content and style are two separate references

- **Content reference**: `data/resume.json` is the master, fact-checked
  content. It already merges the two original resumes (a DevOps-framed one
  and a Program-Manager-framed one), taking the best/most complete version
  where they overlapped. The two original documents are **not** in this
  repo (they had visible DOB/home-address text and this repo is public) —
  they exist only locally at
  `~/Documents/My Articles/Divya-Resume/reference/` outside git, gitignored.
  `reference/Divya_Kodukula_Photo.png` (the headshot, safe to publish) is
  the one original-derived file that IS tracked. Treat all of `reference/`
  as read-only — never edit it.
- **Style reference**: `reference/style-reference-resume.pdf` (Ravi Kiran
  Achalla's own resume) is the *only* source for visual design — layout,
  typography, spacing, color. Never pull content, wording, or facts from it;
  it belongs to a different person. See "Style constraints" below for what
  it specifies.
- `scripts/build.js` is the only thing that should ever write into `site/` or
  any tailored output folder. It calls `scripts/build_docx.py` internally, so
  one `node scripts/build.js` run produces HTML, PDF, and DOCX together.
  Never hand-edit generated output — `python-docx` must be installed
  (`pip3 install python-docx`) for the DOCX step to work.

## When the user gives you a job description

1. **Read** `data/resume.json` in full, and skim `reference/` originals only
   if you need more raw detail than the JSON captures.
2. **Never fabricate** — don't add skills, tools, titles, or achievements
   that aren't already present somewhere in `data/resume.json` or the
   original reference docs. Tailoring means re-emphasizing and rewording
   truthful content, not inventing qualifications.
3. Create a copy of the JSON at `data/tailored/<slug>-resume.json` (slug =
   company name or role, e.g. `acme-devops-resume.json`). Adjust it:
   - Pick or write a `profile.titleVariants.default` and headline that
     mirrors the JD's language, staying accurate to her actual roles.
   - Reorder `summary` bullets so the most JD-relevant points lead.
   - Reorder/trim `skills` categories so JD-matching skills surface first;
     do not delete a skill just because it's not in the JD unless space is
     genuinely tight.
   - Reorder or lightly reword `experience[].bullets` per role to foreground
     JD-relevant impact — same underlying facts, sharper emphasis. Keep all
     three roles; don't drop the employment history.
   - Leave `links`, `education`, `courses`, `awards` structurally intact.
   - Never add a `profile.private` block or any DOB/home-address field back
     in — those were deliberately removed project-wide since this repo is
     public.
   - Never use `divya.kodukula@hcltech.com` or a `contact.sapId` field here
     — those belong only to the separate, gitignored HCL-internal resume
     workflow (see the `hcl-internal-resume` skill if present). This
     public-facing content always uses her personal gmail and no SAP ID.
     `scripts/build.js` and `scripts/build_docx.py` will actually refuse to
     build if they detect HCL-internal contact info outside `hcl-internal/`
     — that's a hard guardrail, not just this note.
4. **Build a preview, not the live site**: run
   ```
   node scripts/build.js data/tailored/<slug>-resume.json tailored/<slug>
   ```
   This writes `tailored/<slug>/index.html`, `resume.pdf`, and `resume.docx`
   without touching the published `site/`. Show the user the result (open the
   PDF pages, and also the DOCX — not just the PDF) before doing anything
   further. Both build.js and build_docx.py are shared, single-source
   renderers used for every variant, so styling itself is already consistent
   across default/tailored builds — but always sanity-check a **freshly
   built tailored output**, not just the default one, since path-relative
   logic can behave differently one level deeper under `data/tailored/`
   (e.g. a photo silently missing in one output format only). Don't assume a
   fix verified on the default build also holds for a tailored build.
5. **Only if the user confirms they want to publish this version**, rerun
   pointing at the live folder:
   ```
   node scripts/build.js data/tailored/<slug>-resume.json site
   ```
   and let them know `site/` has changed and will need to be pushed to the
   git repo (see README.md) to go live on GitHub Pages. Do not push to git
   yourself unless explicitly asked — pushing is a shared/external action
   that needs confirmation each time, same as any other git push.

## Style constraints

Keep the visual design as-is: single column (no sidebar), a small ~90px
square photo next to the name at the top, name set in a serif font
(Georgia) with everything else in sans-serif, an all-caps letter-spaced
headline under the name, a strong horizontal rule under the header, and
uppercase letter-spaced section titles with a hairline rule beneath each.
Core Skills renders as a two-column table (bold category | comma-separated
list), not bulleted sub-lists. Each experience entry shows the title bold
with the date range right-aligned on the same line, company/client on the
line below in muted gray, then bullets. Palette is grayscale only — no
accent color (`#111` text, `#5a5a5a` muted gray, `#d8d8d8`/`#222` hairline
and strong rules). No footer / "generated from" notice or repo link on the
page or PDF.

This mirrors `reference/style-reference-resume.pdf` — check the actual
rendered PDF pages (not raw text/CSS extraction) before changing anything
style-related; a shallow text/CSS scan missed real layout details once
already on this project. Don't restyle unless the user asks, and if they
provide a new style reference, replace this section (and the reference file)
accordingly rather than blending old and new styles.

## Formatting rules (content, not just style)

- No semicolons anywhere in resume content — the user considers them
  "AI-generated"-looking. Write two full sentences instead of joining
  clauses with `;`. This applies to every field: summary bullets,
  experience bullets, date notes, everything.
- Keep `totalExperienceYears` (currently 8.6) and every bullet mentioning a
  total-years figure in sync — if one changes, grep all three JSON files
  (`data/resume.json` and everything under `data/tailored/`) for the old
  number and update every occurrence.
