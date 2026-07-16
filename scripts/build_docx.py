#!/usr/bin/env python3
"""Renders a resume.json -> resume.docx, mirroring the HTML/PDF editorial layout.
Usage: build_docx.py <path/to/resume.json> <path/to/output.docx>
Called by build.js -- don't hand-edit the generated .docx.

Style reference: reference/style-reference-resume.pdf (layout/typography only).
Content reference: reference/Divya_Kodukula_*.{docx,pdf} + data/resume.json.
Single column, small photo next to name, serif name / sans-serif body,
grayscale palette, hairline rules, skills as a two-column table.

ATS-friendliness: the "header" (photo + name/title/contact) is a plain
in-body table, NOT a real Word header/footer section -- many ATS parsers
skip actual header/footer content entirely, so keeping it in the body
ensures it's always read. Single column, standard fonts (Calibri/Georgia),
no text boxes, no images-of-text, only two small non-nested tables total.
"""

import json
import sys
import re
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

MUTED_COLOR = RGBColor(0x5A, 0x5A, 0x5A)
RULE_COLOR = "D8D8D8"
RULE_STRONG = "222222"

# CT_TcPrBase child order per ECMA-376 -- Word enforces this strictly even
# though lenient renderers (Quick Look, LibreOffice) don't, so elements must
# be inserted at the right position rather than blindly appended or Word
# mis-renders the cell (seen once already as a solid black fill).
TCPR_ORDER = [
    "cnfStyle", "tcW", "gridSpan", "hMerge", "vMerge", "tcBorders", "shd",
    "noWrap", "tcMar", "textDirection", "tcFitText", "vAlign", "hideMark",
    "headers",
]


def insert_in_tcpr_order(tcPr, new_elem, tag):
    idx = TCPR_ORDER.index(tag)
    for existing in tcPr:
        existing_tag = existing.tag.split("}")[-1]
        if existing_tag in TCPR_ORDER and TCPR_ORDER.index(existing_tag) > idx:
            existing.addprevious(new_elem)
            return
    tcPr.append(new_elem)


def set_cell_background(cell, hex_color):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    insert_in_tcpr_order(cell._tc.get_or_add_tcPr(), shd, "shd")


def set_cell_margins(cell, top=100, start=150, bottom=100, end=150):
    tcPr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for tag, val in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = OxmlElement(f"w:{tag}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        mar.append(node)
    insert_in_tcpr_order(tcPr, mar, "tcMar")


def set_cell_bottom_border(cell, color=None, size=4):
    borders = OxmlElement("w:tcBorders")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), "0")
    bottom.set(qn("w:color"), color or RULE_COLOR)
    borders.append(bottom)
    insert_in_tcpr_order(cell._tc.get_or_add_tcPr(), borders, "tcBorders")


def set_cell_box_border(cell, color=None, size=6):
    borders = OxmlElement("w:tcBorders")
    for side in ("top", "left", "bottom", "right"):
        edge = OxmlElement(f"w:{side}")
        edge.set(qn("w:val"), "single")
        edge.set(qn("w:sz"), str(size))
        edge.set(qn("w:space"), "0")
        edge.set(qn("w:color"), color or RULE_COLOR)
        borders.append(edge)
    insert_in_tcpr_order(cell._tc.get_or_add_tcPr(), borders, "tcBorders")


def set_letter_spacing(run, twentieths_of_a_point):
    rPr = run._element.get_or_add_rPr()
    spacing = OxmlElement("w:spacing")
    spacing.set(qn("w:val"), str(twentieths_of_a_point))
    rPr.append(spacing)


def apply_hanging_indent(paragraph, indent_inches=0.2):
    pf = paragraph.paragraph_format
    pf.left_indent = Inches(indent_inches)
    pf.first_line_indent = Inches(-indent_inches)


def add_bottom_rule(paragraph, color=RULE_COLOR, size=6):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color)
    pBdr.append(bottom)
    pPr.append(pBdr)


def add_hyperlink(paragraph, url, text, color=MUTED_COLOR, underline=True, size=None):
    # Builds a raw w:hyperlink > w:r element. This run is NOT tracked by
    # python-docx's paragraph.runs (it only sees direct w:r children of
    # w:p, not ones nested inside w:hyperlink) -- so all formatting must be
    # set here at construction time. Do not rely on paragraph.runs[-1]
    # after calling this; it won't refer to the hyperlink's run.
    part = paragraph.part
    r_id = part.relate_to(
        url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    if color:
        c = OxmlElement("w:color")
        c.set(qn("w:val"), "%02X%02X%02X" % (color[0], color[1], color[2]))
        rPr.append(c)
    if underline:
        u = OxmlElement("w:u")
        u.set(qn("w:val"), "single")
        rPr.append(u)
    if size:
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), str(int(size.pt * 2)))
        rPr.append(sz)
    run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    run.append(t)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def title_of(entry):
    tv = entry.get("titleVariants")
    if tv and tv.get("default"):
        return tv["default"]
    return entry.get("title", "")


def add_section_heading(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text.upper())
    run.bold = True
    run.font.size = Pt(10)
    run.font.name = "Calibri"
    set_letter_spacing(run, 24)  # ~1.2pt tracking, matches the PDF's letter-spaced caps
    add_bottom_rule(p, color=RULE_COLOR, size=4)
    return p


def add_labeled_bullet(doc, text, size=10.5):
    m = re.match(r"^([^:]{3,60}):\s*(.*)$", text, re.S)
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(4)
    apply_hanging_indent(p)
    if m:
        r1 = p.add_run(m.group(1) + ":")
        r1.bold = True
        r1.font.size = Pt(size)
        r2 = p.add_run(" " + m.group(2))
        r2.font.size = Pt(size)
    else:
        r = p.add_run(text)
        r.font.size = Pt(size)
    return p


def add_plain_bullet(doc, text, size=10.5):
    p = doc.add_paragraph(text, style="List Bullet")
    apply_hanging_indent(p)
    for r in p.runs:
        r.font.size = Pt(size)
    p.paragraph_format.space_after = Pt(3)
    return p


def build(data_path, out_path):
    resume = json.loads(Path(data_path).read_text())
    profile = resume["profile"]
    contact = profile["contact"]

    # Safety guardrail: HCL-internal-tagged data (SAP ID or @hcltech.com
    # email) may only be built into hcl-internal/. Hard technical block,
    # not just a documentation rule -- mirrors the same check in build.js
    # in case this script is ever invoked directly.
    is_hcl_internal = bool(contact.get("sapId")) or str(contact.get("email", "")).lower().endswith("@hcltech.com")
    project_root = Path(__file__).resolve().parent.parent
    hcl_internal_root = project_root / "hcl-internal"
    out_resolved = Path(out_path).resolve()
    if is_hcl_internal and hcl_internal_root not in out_resolved.parents and out_resolved != hcl_internal_root:
        raise SystemExit(
            f"Refusing to build: {data_path} contains an internal SAP ID or @hcltech.com email, "
            f"but the output path ({out_path}) is outside hcl-internal/. "
            "HCL-internal resume data may only be built into hcl-internal/."
        )

    doc = Document()

    # Explicit page background -- guards against viewers (e.g. Word Dark
    # Mode) auto-inverting an unset/"default" page canvas to dark.
    background = OxmlElement("w:background")
    background.set(qn("w:color"), "FFFFFF")
    doc.element.insert(0, background)

    section = doc.sections[0]
    section.left_margin = section.right_margin = Inches(0.5)
    section.top_margin = section.bottom_margin = Inches(0.5)

    # Default body font: sans-serif, matching the HTML build.
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)

    # ---------------- Header: photo + name/title/contact ----------------
    photo = profile.get("photo")
    header_table = doc.add_table(rows=1, cols=2 if photo else 1)
    header_table.autofit = False
    # Content width is 7.5in (8.5in page - 0.5in side margins). Give the text
    # column as much of that as possible -- a too-narrow column here was
    # wrapping the headline/contact line onto extra lines that the HTML/PDF
    # (which has ~6.8in of flexible width) doesn't wrap onto.
    photo_col_width = Inches(1.15)
    text_col_width = Inches(6.25)
    if photo:
        photo_cell, text_cell = header_table.rows[0].cells
        photo_cell.width = photo_col_width
        text_cell.width = text_col_width
        # cell.width alone is unreliable in python-docx -- table.columns[i].width
        # must also be set, or Word falls back to its own autofit distribution.
        header_table.columns[0].width = photo_col_width
        header_table.columns[1].width = text_col_width
        set_cell_background(photo_cell, "FFFFFF")
        photo_cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(photo_cell, top=0, start=0, bottom=0, end=120)
    else:
        (text_cell,) = header_table.rows[0].cells
    set_cell_background(text_cell, "FFFFFF")
    text_cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    set_cell_margins(text_cell, top=0, start=180, bottom=0, end=0)

    if photo:
        project_root = Path(__file__).resolve().parent.parent
        photo_path = project_root / photo
        if not photo_path.exists():
            raise FileNotFoundError(f"profile.photo set to {photo!r} but not found at {photo_path}")
        photo_p = photo_cell.paragraphs[0]
        photo_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = photo_p.add_run()
        run.add_picture(str(photo_path), width=Inches(1.0))
        # No border: the cell is wider/taller than the photo itself (for
        # centering), so a cell-level border draws around empty space
        # rather than hugging the image -- looks like a floating box, not a
        # frame. The PDF reference has no photo border either.

    name_p = text_cell.paragraphs[0]
    name_p.paragraph_format.space_after = Pt(2)
    name_run = name_p.add_run(profile["name"])
    name_run.bold = False
    name_run.font.size = Pt(22)
    name_run.font.name = "Georgia"

    role_p = text_cell.add_paragraph()
    role_p.paragraph_format.space_after = Pt(6)
    role_run = role_p.add_run(title_of(profile).upper())
    role_run.bold = True
    role_run.font.size = Pt(9.5)
    set_letter_spacing(role_run, 8)  # ~0.4pt tracking, matches the PDF headline

    contact_parts = []
    if contact.get("email"):
        contact_parts.append(contact["email"])
    if contact.get("phone"):
        contact_parts.append(contact["phone"])
    loc = profile.get("location", {})
    if loc:
        contact_parts.append(f"{loc.get('city', '')}, {loc.get('country', '')}")
    if contact.get("sapId"):
        contact_parts.append(f"SAP ID: {contact['sapId']}")

    contact_p = text_cell.add_paragraph()
    contact_p.paragraph_format.space_after = Pt(1)
    for i, part in enumerate(contact_parts):
        if i:
            r = contact_p.add_run("  |  ")
            r.font.size = Pt(9.5)
            r.font.color.rgb = MUTED_COLOR
        r = contact_p.add_run(part)
        r.font.size = Pt(9.5)
        r.font.color.rgb = MUTED_COLOR

    # Links get their own line -- GitHub (short) first, then LinkedIn (long
    # URL) last, so the long URL has the whole line's width to itself
    # instead of wrapping mid-URL when crammed in after other contact info.
    links_p = text_cell.add_paragraph()
    first = True
    for url_key in ("github", "linkedin"):
        if contact.get(url_key):
            if not first:
                r = links_p.add_run("  |  ")
                r.font.size = Pt(9.5)
                r.font.color.rgb = MUTED_COLOR
            first = False
            display = re.sub(r"^https?://", "", contact[url_key])
            add_hyperlink(links_p, contact[url_key], display, size=Pt(9.5))

    # remove the docx's default empty leading paragraph before the table
    if doc.paragraphs and not doc.paragraphs[0].runs and doc.paragraphs[0]._p.getparent() is not None:
        first_p = doc.paragraphs[0]
        if first_p._p.getnext() is not None:
            first_p._p.getparent().remove(first_p._p)

    rule_p = doc.add_paragraph()
    rule_p.paragraph_format.space_before = Pt(6)
    rule_p.paragraph_format.space_after = Pt(2)
    add_bottom_rule(rule_p, color=RULE_STRONG, size=14)

    # ---------------- Professional Summary ----------------
    add_section_heading(doc, "Professional Summary")
    for s in resume.get("summary", []):
        add_labeled_bullet(doc, s)

    # ---------------- Core Skills (two-column table) ----------------
    add_section_heading(doc, "Core Skills")
    skills = resume.get("skills", {})
    skills_table = doc.add_table(rows=len(skills), cols=2)
    skills_table.autofit = False
    skills_table.columns[0].width = Inches(1.9)
    skills_table.columns[1].width = Inches(5.6)
    skills_rows = list(skills_table.rows)
    for i, (row, (category, items)) in enumerate(zip(skills_rows, skills.items())):
        cat_cell, list_cell = row.cells
        cat_cell.width = Inches(1.9)
        list_cell.width = Inches(5.6)
        set_cell_background(cat_cell, "FFFFFF")
        set_cell_background(list_cell, "FFFFFF")
        if i < len(skills_rows) - 1:
            set_cell_bottom_border(cat_cell)
            set_cell_bottom_border(list_cell)
        cp = cat_cell.paragraphs[0]
        cp.paragraph_format.space_after = Pt(4)
        cr = cp.add_run(category)
        cr.bold = True
        cr.font.size = Pt(9.5)
        lp = list_cell.paragraphs[0]
        lp.paragraph_format.space_after = Pt(4)
        lr = lp.add_run(", ".join(items))
        lr.font.size = Pt(9.5)
        lr.font.color.rgb = MUTED_COLOR

    # ---------------- Professional Experience ----------------
    add_section_heading(doc, "Professional Experience")
    for job in resume.get("experience", []):
        dates = job.get("dateNote") or f"{job.get('start', '')} - {job.get('end', '')}"
        jp = doc.add_paragraph()
        jp.paragraph_format.space_before = Pt(10)
        jp.paragraph_format.space_after = Pt(1)
        r = jp.add_run(title_of(job))
        r.bold = True
        r.font.size = Pt(11.5)
        tab_stops = jp.paragraph_format.tab_stops
        tab_stops.add_tab_stop(Inches(7.5), alignment=WD_TAB_ALIGNMENT.RIGHT)
        jp.add_run("\t")
        rd = jp.add_run(dates)
        rd.font.size = Pt(9.5)
        rd.font.color.rgb = MUTED_COLOR

        cp = doc.add_paragraph()
        cp.paragraph_format.space_after = Pt(4)
        cr = cp.add_run(job["company"])
        cr.font.size = Pt(9.5)
        cr.font.color.rgb = MUTED_COLOR

        for b in job.get("bullets", []):
            add_labeled_bullet(doc, b)

    # ---------------- Education / Courses / Awards ----------------
    add_section_heading(doc, "Education")
    for e in resume.get("education", []):
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(3)
        apply_hanging_indent(p)
        r = p.add_run(e["degree"])
        r.bold = True
        r.font.size = Pt(10.5)
        r2 = p.add_run(f" — {e['institution']} ({e['detail']}, {e['year']})")
        r2.font.size = Pt(10.5)

    add_section_heading(doc, "Courses")
    for c in resume.get("courses", []):
        add_plain_bullet(doc, c)

    add_section_heading(doc, "Awards")
    for a in resume.get("awards", []):
        add_plain_bullet(doc, a)

    doc.save(out_path)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
