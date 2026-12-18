"""Matching, printable Folio reports. Only safe HTTP(S) source lines become links."""
from pathlib import Path
from html import escape
from fpdf import FPDF
from urllib.parse import urlsplit

ROOT = Path(__file__).parent
CSS = (ROOT/"report.css").read_text(encoding="utf-8")
INK = (21,60,55)
RUST = (165,63,36)
PAPER = (251,250,246)
HEADINGS = {"Executive summary","Key developments","Possible market effects",
            "Risks and uncertainties","Sources","Selected sentences","Related videos"}


def fonts(pdf):
    """Bundle open fonts so the report also works on Windows without downloads."""
    for name, file in [("Body","NotoSans-Regular"),("Title","NotoSerif-Bold"),
                       ("Hindi","NotoSansDevanagari-Regular")]:
        pdf.add_font(name, fname=ROOT/"fonts"/(file+".ttf"))
    pdf.set_fallback_fonts(["Hindi","Body"],exact_match=False)
    pdf.set_text_shaping(True)


def blocks(text):
    for index, line in enumerate(text.splitlines()):
        line = line.strip()
        if not line:
            continue
        kind = "h1" if index==0 else "h2" if line in HEADINGS else "p"
        if line.startswith(("https://","http://")) and not any(c.isspace() for c in line):
            try:
                if urlsplit(line).hostname:
                    kind = "a"
            except ValueError:
                pass
        yield kind, line


def report_html(text):
    """Return a standalone page with the full stylesheet embedded."""
    parts = ['<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">',
             '<title>Folio | News research</title><style>'+CSS+'</style>',
             '<header>Folio<span>.</span><small>NEWS RESEARCH</small></header>']
    for tag, value in blocks(text):
        safe = escape(value)
        if tag=="a":
            parts.append(f'<a href="{safe}" rel="noopener noreferrer">{safe}</a>')
        else:
            parts.append(f"<{tag}>{safe}</{tag}>")
    return "\n".join(parts+["<footer>Folio · Bhawna Chouhan</footer>"])


class Report(FPDF):
    def header(self):
        self.set_fill_color(*PAPER)
        self.rect(0,0,self.w,self.h,"F")
        self.set_text_color(*INK)
        self.set_font("Title",size=24)
        self.set_xy(18,10)
        self.cell(80,13,"Folio.")
        self.set_font("Body",size=9)
        self.set_text_color(*RUST)
        self.cell(0,13,"N E W S   R E S E A R C H",align="R")
        self.set_draw_color(*INK)
        self.line(18,25,192,25)
        self.set_xy(18,31)

    def footer(self):
        self.set_y(-17)
        self.set_text_color(*INK)
        self.set_font("Body",size=9)
        self.cell(100,7,"Folio   /   Bhawna Chouhan")
        self.cell(0,7,f"Page {self.page_no()}",align="R")


def report_pdf(text):
    pdf = Report()
    pdf.set_margins(18,31,18)
    pdf.set_auto_page_break(True,22)
    fonts(pdf)
    pdf.add_page()
    for tag,line in blocks(text):
        heading = tag in ("h1","h2")
        if heading and pdf.will_page_break(26):
            pdf.add_page()
        if heading:
            pdf.ln(3)
        pdf.set_font("Title" if heading else "Body",size={"h1":19,"h2":14,"p":10.5,"a":9}[tag])
        pdf.set_text_color(*(RUST if tag in ("h2","a") else INK))
        pdf.multi_cell(0,10 if tag=="h1" else 8 if heading else 6,line,
                       link=line if tag=="a" else "",new_x="LMARGIN",new_y="NEXT")
        pdf.ln(1.5)
    return bytes(pdf.output())
