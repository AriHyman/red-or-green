"""Turn the Markdown papers into Word files, and build the investor spreadsheet.
Run: python build_docs.py     needs python-docx and openpyxl. Edit the .md file, never the .docx: the next run replaces it."""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.text.run import Run

HERE = Path(__file__).resolve().parent
INK, GREEN = RGBColor(0x0B, 0x2A, 0x33), RGBColor(0x0B, 0x6B, 0x43)
TOKEN = re.compile(r'\*\*(.+?)\*\*|\[([^\]]+)\]\((https?://[^)]+(?:\([^)]*\))?[^)]*)\)|`([^`]+)`')


def shade(cell, color):
    x = OxmlElement('w:shd')
    for k, v in (('val', 'clear'), ('color', 'auto'), ('fill', color)):
        x.set(qn('w:' + k), v)
    cell._tc.get_or_add_tcPr().append(x)


def link(p, text, url):
    h = OxmlElement('w:hyperlink')
    h.set(qn('r:id'), p.part.relate_to(url, RT.HYPERLINK, is_external=True))
    r = p.add_run(text)
    r.font.color.rgb, r.font.underline = GREEN, True
    h.append(r._r)
    p._p.append(h)


def inline(p, text, bold=False):
    at = 0
    for m in TOKEN.finditer(text):
        p.add_run(text[at:m.start()]).bold = bold or None
        if m[1]:
            inline(p, m[1], True)
        elif m[2]:
            link(p, m[2], m[3])
        else:
            p.add_run(m[4]).font.name = 'Consolas'
        at = m.end()
    p.add_run(text[at:]).bold = bold or None


def table(d, rows):
    rows = [[c.strip() for c in r.strip().strip('|').split('|')] for r in rows]
    rows.pop(1)
    n, wide = len(rows[0]), 6.5
    size = [max(13 if n < 7 else 6, min(60, max(len(TOKEN.sub(lambda m: m[1] or m[2] or m[4], r[i])) for r in rows))) for i in range(n)]
    word = [max(len(w) for r in rows for w in TOKEN.sub(lambda m: m[1] or m[2] or m[4], r[i]).split() or ['']) for i in range(n)]
    size = [max(s, w + 7 if w > 2 else 0) ** .7 for s, w in zip(size, word)]  # no word may break across lines
    t = d.add_table(len(rows), n, style='Table Grid')
    t.autofit = False
    for i, r in enumerate(rows):
        for j, text in enumerate(r):
            c = t.cell(i, j)
            c.width = Inches(wide * size[j] / sum(size))
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.space_before = Pt(2)
            inline(p, text, i == 0)
            for run in p._p.iter(qn('w:r')):                          # links too
                Run(run, p).font.size = Pt(9.5)
            if i == 0:
                shade(c, 'D9ECEC')
        pr = t.rows[i]._tr.get_or_add_trPr()
        pr.append(OxmlElement('w:cantSplit'))
        if i == 0:
            pr.append(OxmlElement('w:tblHeader'))
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def number(p):
    for kind in ('begin', 'PAGE', 'end'):
        r = p.add_run()
        if kind == 'PAGE':
            x = OxmlElement('w:instrText')
            x.text = kind
        else:
            x = OxmlElement('w:fldChar')
            x.set(qn('w:fldCharType'), kind)
        r._r.append(x)


def build(md):
    d = Document()
    s = d.sections[0]
    s.page_width, s.page_height = Inches(8.5), Inches(11)
    s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(1)
    base = d.styles['Normal']
    base.font.name, base.font.size = 'Calibri', Pt(11)
    base.paragraph_format.space_after = Pt(6)
    for name, size, before in (('Title', 24, 0), ('Heading 1', 15, 14), ('Heading 2', 12.5, 10)):
        st = d.styles[name]
        st.font.name, st.font.size, st.font.bold, st.font.color.rgb = 'Calibri', Pt(size), True, INK
        fonts = st.element.get_or_add_rPr().get_or_add_rFonts()
        for a in list(fonts.attrib):
            del fonts.attrib[a]
        for a in ('ascii', 'hAnsi', 'cs', 'eastAsia'):
            fonts.set(qn('w:' + a), 'Calibri')
        st.paragraph_format.space_before, st.paragraph_format.space_after, st.paragraph_format.keep_with_next = Pt(before), Pt(5), True
        for b in st.element.pPr.findall(qn('w:pBdr')):
            st.element.pPr.remove(b)
    lines = md.read_text(encoding='utf-8').splitlines()
    draft = any(x.startswith('DRAFT') for x in lines[:6])
    foot = s.footer.paragraphs[0]
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    foot.add_run(('Draft for attorney review. Not legal advice.   ' if draft else 'Red or Green   ') + 'Page ')
    number(foot)
    for r in foot.runs:
        r.font.size = Pt(9)
    i = 0
    while i < len(lines):
        x = lines[i]
        if x.startswith('|'):
            j = i
            while j < len(lines) and lines[j].startswith('|'):
                j += 1
            table(d, lines[i:j])
            i = j
            continue
        if x.startswith('# '):
            d.add_paragraph(x[2:], style='Title')
            d.core_properties.title, d.core_properties.author = x[2:], ''
        elif x.startswith('## '):
            d.add_heading(x[3:], 1)
        elif x.startswith('### '):
            d.add_heading(x[4:], 2)
        elif x.strip() == '>':
            pass
        elif x.startswith('>'):
            p = d.add_paragraph()
            p.paragraph_format.left_indent = Inches(.35)
            inline(p, x[1:].strip())
        elif m := re.match(r'- (\[ \] )?(.*)', x):
            p = d.add_paragraph(style='List Bullet' if not m[1] else None)
            inline(p, ('\u2610 ' if m[1] else '') + m[2])
            p.paragraph_format.space_after = Pt(3)
        elif re.match(r'\d+\. ', x):                                  # keep the written number: legal text refers to it
            p = d.add_paragraph()
            p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Inches(.3), Inches(-.3)
            inline(p, x)
        elif x.strip():
            p = d.add_paragraph()
            inline(p, x)
            if x.startswith('DRAFT'):
                for r in p.runs:
                    r.bold, r.font.color.rgb = True, RGBColor(0xB8, 0x33, 0x1E)
        i += 1
    out = md.with_suffix('.docx')
    d.save(out)
    return out


if __name__ == '__main__':
    for f in sorted([*(HERE / 'legal').glob('[01]*.md'), *(HERE / 'investor').glob('0*.md')]):
        print(build(f).relative_to(HERE))
    if '--sheet' in sys.argv:
        import investor_model
        investor_model.main()
