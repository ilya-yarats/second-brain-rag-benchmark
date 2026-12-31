"""Typeset the six-page field report from its Markdown source with ReportLab."""
import argparse
import os
import re
from html import escape
from pathlib import Path

from nq_200 import ROOT, require

PAPER = ROOT / "ARTICLE-v2.md"
WIDTH, HEIGHT = 612, 792
L, R = 49, WIDTH - 49
NAVY, INK, SLATE = "#122F42", "#18384B", "#435C6B"
TEAL, CLAY, LINE = "#007266", "#B34328", "#D2DCDF"
SOFT, ACTIVE, BG = "#F4F7F7", "#E9F5F1", "#FFFFFF"
SANS, BOLD, SERIF = "Helvetica", "Helvetica-Bold", "Times-Roman"
TOPICS = ["SUMMARY", "DEVELOPMENT", "DESIGN", "RETRIEVAL", "TRANSFER", "INTERPRETATION"]


def markup(raw):
    """Small, deliberate subset used in this paper. Only external links are active."""
    s = escape(raw)
    def link(m):
        label, url = m.groups()
        if url.startswith("https://"):
            return f'<a href="{url}" color="{TEAL}"><u>{label}</u></a>'
        return f'<font color="{TEAL}">{label}</font>'
    s = re.sub(r"\[([^]]+)\]\(([^) ]+)\)", link, s)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)


class Page:
    def __init__(self, pdf, number):
        self.pdf, self.no = pdf, number
        self.y = HEIGHT-77
        self.rect(L, HEIGHT-45, 12, 12, TEAL)
        self.rect(L+4, HEIGHT-41, 4, 4, BG)
        self.label(L+20, HEIGHT-43, "SECOND BRAIN   /   RESEARCH", 9, BOLD, NAVY)
        self.label(R, HEIGHT-43, "0"+str(number)+"    /    "+TOPICS[number-1], 9, BOLD, TEAL, True)
        self.rect(L, HEIGHT-57, R-L, .8, LINE)
        self.rect(L, 47, R-L, .8, LINE)
        self.label(L, 30, "ILYA YARATS     /     NATURAL QUESTIONS     /     V2.0.0", 8.2, BOLD, SLATE)
        self.label(R, 30, f"{number}   /   6", 9, BOLD, SLATE, True)

    def rect(self, x, y, w, h, color):
        self.pdf.setFillColor(color)
        self.pdf.rect(x, y, w, h, fill=1, stroke=0)

    def label(self, x, y, text, size, font, color, right=False):
        self.pdf.setFillColor(color)
        self.pdf.setFont(font, size)
        draw = self.pdf.drawRightString if right else self.pdf.drawString
        draw(x, y, text)

    def paragraph(self, text, font=SERIF, size=12.4, leading=15.6, color=INK, after=9, inset=0, box=False):
        from reportlab.platypus import Paragraph
        from reportlab.lib.styles import ParagraphStyle
        para = Paragraph(markup(text), ParagraphStyle("body", fontName=font, fontSize=size,
                         leading=leading, textColor=color, spaceBefore=0, spaceAfter=0))
        width = R-L-2*inset
        _, height = para.wrap(width, HEIGHT)
        if box:
            self.rect(L, self.y-height-18, R-L, height+18, ACTIVE)
            self.rect(L, self.y-height-18, 3, height+18, TEAL)
            self.y -= 9
        self.y -= height
        para.drawOn(self.pdf, L+inset, self.y)
        self.y -= after + (9 if box else 0)

    def chart(self, block):
        """Paired small multiples. Bars start at zero with independent numeric scales."""
        cells = [[v.strip() for v in row.strip("|").split("|")] for row in block.splitlines()]
        header, _, *rows = cells
        n = len(header)-1
        colors = (TEAL, CLAY) if self.no in {1, 2, 5} else (SLATE, TEAL)
        require(n == len(colors) and all(len(r) == n+1 for r in rows), "Chart columns")
        left = 139
        w = (R-L-left)/n
        spans = [max(int(row[j+1]) for row in rows) for j in range(n)]
        self.y -= 4
        for i, title in enumerate(header):
            x = L + (left+w*(i-1) if i else 0)
            require(self.pdf.stringWidth(title, BOLD, 9.2) < (w if i else left)-4, "Header overflow")
            self.label(x, self.y-10, title, 9.2, BOLD, SLATE if not i else colors[i-1])
        self.y -= 18
        self.rect(L, self.y, R-L, .7, LINE)
        for i, row in enumerate(rows):
            self.y -= 24
            if i%2 == 0:
                self.rect(L, self.y, R-L, 23, SOFT)
            require(self.pdf.stringWidth(row[0], BOLD, 10) < left-8, "Label overflow")
            self.label(L+4, self.y+8, row[0], 10, BOLD, NAVY)
            for j, value in enumerate(row[1:]):
                width = (w-45)*int(value)/max(1, spans[j])
                x = L+left+w*j
                self.rect(x, self.y+9, width, 7, colors[j])
                self.label(x+width+5, self.y+8, value, 10, BOLD, colors[j])
        self.y -= 10

    def block(self, text):
        text = text.strip()
        if text.startswith("# "):
            self.paragraph(text[2:], "Times-Bold", 33, 35, NAVY, 12)
        elif text.startswith("## "):
            self.paragraph(text[3:], "Times-Bold", 25, 28, NAVY, 13)
        elif text.startswith("### "):
            self.y -= 3
            self.paragraph(text[4:], BOLD, 12.2, 15, NAVY, 4)
        elif text.startswith("> "):
            self.paragraph(text[2:], SANS, 11, 15, NAVY, 13, 12, True)
        elif text.startswith("*") and text.endswith("*") and not text.startswith("**"):
            self.paragraph(text[1:-1], SANS, 9.2, 12.8, SLATE, 11)
        elif text.startswith("|"):
            self.chart(text)
        else:
            self.paragraph(" ".join(text.splitlines()))


def build(dest):
    from reportlab import rl_config
    from reportlab.pdfgen.canvas import Canvas
    rl_config.useA85 = 0  # Store Flate streams directly as binary PDF data.
    pdf = Canvas(str(dest), pagesize=(WIDTH, HEIGHT), pageCompression=1, invariant=1)
    manuscript = PAPER.read_text(encoding="utf8").strip()
    require(all(ord(c)<128 or c in "·‘’“”–—×é" for c in manuscript), "Unexpected manuscript glyph")
    pages = manuscript.split("\n\n---\n\n")
    require(len(pages) == len(TOPICS), "Missing section")
    pdf.setTitle(pages[0].splitlines()[0][2:])
    pdf.setAuthor("Ilya Yarats")
    pdf.setCreator("Second Brain RAG Benchmark v2.0.0")
    pdf.setSubject("Seven local studies of retrieval, answer support and citation quality")
    for i, body in enumerate(pages, 1):
        page = Page(pdf, i)
        anchor = f"p{i}"
        pdf.bookmarkPage(anchor)
        pdf.addOutlineEntry(TOPICS[i-1].capitalize(), anchor)
        for block in body.split("\n\n"):
            page.block(block)
        print(i, "available points", round(page.y-53))
        require(page.y >= 53, "Page overflow")
        pdf.showPage()
    pdf.save()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    target = ap.parse_args().output
    require(not target.exists(), "Choose a fresh output path")
    # Use the archived decision timestamp (84698dc) as the reproducible build date.
    os.environ.setdefault("SOURCE_DATE_EPOCH", "1798747863")
    build(target)
