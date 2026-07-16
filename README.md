# Divya Kodukula — Resume Project

Manages Divya's resume as structured data, styled from a separate style
reference (single column, small photo next to name, grayscale editorial
layout), published to GitHub Pages with downloadable PDF and DOCX versions.

## Structure

Content and style come from two different, deliberately separate sources —
see `reference/`:

```
Divya-Resume/
├── reference/          Read-only source material.
│   ├── Divya_Kodukula_Photo.png              <- headshot, extracted from the docx
│   └── style-reference-resume.pdf            <- STYLE ONLY (Ravi's own resume; layout/typography, not content)
├── assets/photo.jpg      Web-optimized copy of the headshot, used by the build.
├── data/
│   ├── resume.json     Master content — source of truth for everything on the resume.
│   └── tailored/        JD-specific variants (created by the tailor-resume skill).
├── scripts/
│   ├── build.js          Renders resume.json -> index.html + resume.pdf + resume.docx.
│   └── build_docx.py     DOCX renderer, called by build.js. Needs `pip install python-docx`.
├── site/                 Published output — push this to the git repo root (or /docs) for GitHub Pages.
│   ├── index.html
│   ├── resume.pdf
│   ├── resume.docx
│   └── assets/photo.jpg
├── tailored/             Preview builds of JD-tailored resumes (gitignored, not published).
└── .claude/skills/tailor-resume/SKILL.md   Skill: paste a JD, get a tailored resume.
```

## How content was built

The original resumes (a DevOps-framed one and a Program-Manager-framed one,
both Divya's) described the same person and mostly-overlapping work history,
framed differently. They were merged into `data/resume.json` by taking the
more complete/accurate version of each overlapping fact (e.g., the Program
Manager resume's bullets on the current HCLTech role were fuller than the
DevOps one's, so those won; skills lists were unioned across both).

**The original source documents are intentionally not committed to this
repo.** They contained visible date-of-birth and home-street-address text
that isn't present anywhere in the public-facing resume — this repo is
public, so those two originals stay local-only rather than being published.
Only the already-extracted, safe-to-publish material (the headshot, and all
factual content merged into `data/resume.json`) is tracked here.

Content rules: no semicolons anywhere (write two sentences instead — a
single semicolon reads as "AI-generated" to Divya); `totalExperienceYears`
is 8.6 and is kept in sync with every bullet that states a total-years
figure, across all three JSON files (`data/resume.json` +
`data/tailored/*.json`).

## How the style was chosen

The visual design does **not** come from Divya's own original resumes —
those only provided content. The layout, typography, and color palette are
pulled entirely from `reference/style-reference-resume.pdf`, a different
person's resume (Ravi's) used purely as a style template at his request.
Single column, small photo next to the name, serif name / sans-serif body,
grayscale palette, hairline rules, skills as a two-column table — see
`.claude/skills/tailor-resume/SKILL.md` for the full spec.

## Regenerating the site

```
cd "Divya-Resume"
node scripts/build.js                # data/resume.json -> site/{index.html, resume.pdf, resume.docx}
```

`resume.json` is the only thing you should ever hand-edit. Never edit
`site/index.html`, `site/resume.pdf`, or `site/resume.docx` directly — all
three are always regenerated from the JSON together, so they can't drift out
of sync with each other.

## Tailoring to a job description

See `.claude/skills/tailor-resume/SKILL.md` — in a Claude Code session
rooted in this folder, just paste a job description and ask for a tailored
resume. It writes `data/tailored/<slug>-resume.json` and a preview build
under `tailored/<slug>/` without touching the live `site/` until you approve
publishing it.

## Two repos, two purposes

- **[divyakodu/divya_resume](https://github.com/divyakodu/divya_resume)** —
  this project: reference docs, `resume.json`, build script, the
  `tailor-resume` skill, this README. The working project, not the published
  page.
- **[divyakodu/divyakodu.github.io](https://github.com/divyakodu/divyakodu.github.io)** —
  GitHub Pages user site. Only ever receives the *contents* of `site/`
  (`index.html`, `resume.pdf`, `resume.docx`, `assets/`) at its repo root, so
  it serves at `https://divyakodu.github.io/`. Nothing else from this
  project goes there.

## Publishing an update

```
cd "Divya-Resume"
node scripts/build.js                          # regenerate site/{index.html, resume.pdf, resume.docx}
cp -r site/. /path/to/divyakodu.github.io/
cd /path/to/divyakodu.github.io && git add -A && git commit -m "Update resume" && git push
```

The page has "Download PDF" and "Download DOCX" buttons linking to files
sitting alongside `index.html` in the same repo — no extra hosting needed.
GitHub Pages auto-deploys from the default branch of `divyakodu.github.io`
on every push.
