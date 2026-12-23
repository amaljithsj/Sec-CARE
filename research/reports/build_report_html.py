"""Minimal Markdown -> print-ready HTML for the CARE-LG / Sec-CARE report (headings, paragraphs,
bold/italic/code, nested bullets, blockquote, one pipe table, SVG image inlined)."""
import html, os, re, sys

src, out = sys.argv[1], sys.argv[2]
base = os.path.dirname(src)
lines = open(src, encoding="utf-8").read().splitlines()


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    return t


body, i = [], 0
while i < len(lines):
    ln = lines[i]
    if not ln.strip():
        i += 1; continue
    if ln.startswith("# "):
        body.append(f"<h1>{inline(ln[2:]).replace('Sec-CARE', '<span style=\"white-space:nowrap\">Sec-CARE</span>')}</h1>"); i += 1; continue
    if ln.startswith("## "):
        body.append(f"<h2>{inline(ln[3:])}</h2>"); i += 1; continue
    m = re.match(r"!\[(.*?)\]\((.*?)\)", ln)
    if m:
        svg = open(os.path.join(base, m.group(2)), encoding="utf-8").read()
        body.append(f'<figure>{svg}<figcaption>Figure 1. {inline(m.group(1))}.</figcaption></figure>')
        i += 1; continue
    if ln.startswith(">"):
        buf = []
        while i < len(lines) and lines[i].startswith(">"):
            buf.append(lines[i].lstrip("> ").rstrip()); i += 1
        body.append(f'<div class="note">{inline(" ".join(buf))}</div>'); continue
    if ln.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"):
            rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
        head, data = rows[0], [r for r in rows[1:] if not set("".join(r)) <= set("-: ")]
        h = "".join(f"<th>{inline(c)}</th>" for c in head)
        d = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in data)
        body.append(f"<table><thead><tr>{h}</tr></thead><tbody>{d}</tbody></table>"); continue
    if re.match(r"\s*- ", ln):
        items = []  # (level, text)
        while i < len(lines) and re.match(r"\s*- ", lines[i]):
            lvl = (len(lines[i]) - len(lines[i].lstrip())) // 2
            items.append((lvl, lines[i].strip()[2:])); i += 1
        res, cur = [], -1
        for lvl, t in items:
            if lvl > cur:
                res.append("<ul>" * (lvl - cur)); cur = lvl
            elif lvl < cur:
                res.append("</li>" + "</ul></li>" * (cur - lvl)); cur = lvl
            else:
                res.append("</li>")
            res.append(f"<li>{inline(t)}")
        res.append("</li>" + "</ul></li>" * cur + "</ul>")
        body.append("".join(res).replace("<ul></li>", "<ul>", 0)); continue
    buf = []
    while i < len(lines) and lines[i].strip() and not re.match(r"(#|\||>|!\[|\s*- )", lines[i]):
        buf.append(lines[i].strip()); i += 1
    txt = " ".join(buf)
    cls = ' class="subtitle"' if txt.startswith("*") and txt.endswith("*") and body and body[-1].startswith("<h1") else ""
    body.append(f"<p{cls}>{inline(txt)}</p>")

css = """
@page { size: A4; margin: 20mm 20mm 18mm 20mm; }
body { font-family: Georgia, 'Times New Roman', serif; font-size: 10.6pt; line-height: 1.42; color: #1a1a1a; }
h1 { font-family: Helvetica, Arial, sans-serif; font-size: 18pt; margin: 0 0 4px; color: #16324f; }
p.subtitle { margin-top: 0; color: #555; font-size: 10pt; }
h2 { font-family: Helvetica, Arial, sans-serif; font-size: 13pt; color: #16324f; border-bottom: 1px solid #c8d3df;
     padding-bottom: 2px; margin: 16px 0 6px; page-break-after: avoid; }
p { margin: 5px 0; text-align: left; }
ul { margin: 3px 0 6px; padding-left: 20px; } li { margin: 1.5px 0; }
code { font-family: Consolas, monospace; font-size: 9.2pt; background: #f3f3f3; padding: 0 2px; }
.note { border-left: 3px solid #c49a2c; background: #fbf7ec; padding: 6px 10px; margin: 8px 0 10px; font-size: 9.8pt; }
table { border-collapse: collapse; width: 100%; font-size: 9.2pt; margin: 6px 0; page-break-inside: avoid; }
th, td { border: 1px solid #b9c4cf; padding: 4px 6px; vertical-align: top; text-align: left; }
th { background: #e9eef4; font-family: Helvetica, Arial, sans-serif; }
tbody tr:nth-child(even) td { background: #f8fafc; }
figure { margin: 10px 0 12px; text-align: center; page-break-inside: avoid; }
figure svg { width: 100%; max-width: 165mm; height: auto; }
figcaption { font-size: 9.2pt; color: #444; margin-top: 2px; }
"""
title = re.sub("<[^>]+>", "", body[0])
doc = (f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title><style>{css}</style></head>"
       f"<body>{''.join(body)}</body></html>")
open(out, "w", encoding="utf-8").write(doc)
print("html written", len(doc))
