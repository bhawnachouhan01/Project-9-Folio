"""Exports use the same source numbers as the on-screen report."""
from print_layout import report_pdf


def report_text(item):
    """Build a portable UTF-8 report."""
    b = item["brief"]
    notes = {a.id: a.summary for a in b.articles}
    lines = [item["topic"], item["scope"], item["model"], "",
             "Executive summary", b.executive, "", "Key developments",
             *["- " + d for d in b.developments], "", "Possible market effects",
             b.implications, "", "Risks and uncertainties", b.risks, "", "Sources"]
    for row in item["rows"]:
        lines.extend([f"[{row['id']}] {row['title']}", row["source"] + " / " + row["date"],
                      notes[row["id"]], row["url"], ""])
    if item.get("videos"):
        lines.append("Related videos")
        for video in item["videos"]:
            lines.extend([video["title"],video["url"]])
    return "\n".join(lines + ["Verify important claims against the original text."])


def report_word(text):
    """Write a Unicode Word report in memory, including Hindi text."""
    from io import BytesIO
    from docx import Document
    import re
    doc = Document()
    doc.add_heading("Folio  /  News research brief", 0)
    for line in text.splitlines():
        line = re.sub(r"[\x00-\x08\x0B-\x0C\x0E-\x1F]", "", line)
        if line in ("Executive summary", "Key developments", "Possible market effects",
                    "Risks and uncertainties", "Sources"):
            doc.add_heading(line, 1)
        elif line.startswith("- "):
            doc.add_paragraph(line[2:], style="List Bullet")
        elif line:
            doc.add_paragraph(line)
    output = BytesIO()
    doc.save(output)
    return output.getvalue()
