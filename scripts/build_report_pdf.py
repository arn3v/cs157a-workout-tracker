"""Convert docs/final-report.md into a compact, print-ready docs/final-report.pdf."""

from __future__ import annotations

import pathlib
import subprocess

import markdown
from pypdf import PdfReader

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
MD_PATH = REPO_ROOT / "docs" / "final-report.md"
PDF_PATH = REPO_ROOT / "docs" / "final-report.pdf"
HTML_PATH = REPO_ROOT / "docs" / "_report_build.html"

CSS = """
@page {
  size: letter;
  margin: 0.55in 0.6in 0.58in 0.6in;
}
body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  font-size: 9.2pt;
  line-height: 1.38;
  color: #111827;
}
h1 {
  font-size: 16pt;
  color: #0f2942;
  border-bottom: 2px solid #0f2942;
  padding-bottom: 4px;
  margin: 0 0 8px 0;
}
h2 {
  font-size: 11.5pt;
  color: #0f2942;
  border-bottom: 1px solid #cbd5e1;
  padding-bottom: 2px;
  margin: 12px 0 6px 0;
  page-break-after: avoid;
}
h3 {
  font-size: 10pt;
  color: #1e3a8a;
  margin: 8px 0 4px 0;
  page-break-after: avoid;
}
p, ul, ol { margin: 0 0 6px 0; }
li { margin-bottom: 2px; }
table {
  width: 100%;
  border-collapse: collapse;
  margin: 6px 0 10px 0;
  font-size: 8.2pt;
}
th, td {
  border: 1px solid #cbd5e1;
  padding: 3.5px 5px;
  text-align: left;
  vertical-align: top;
}
th {
  background-color: #eef2f7;
  color: #0f2942;
  font-weight: 700;
}
tr { page-break-inside: avoid; }
img {
  display: block;
  max-width: 100%;
  max-height: 3.25in;
  margin: 6px auto 8px auto;
  border: 1px solid #e2e8f0;
  border-radius: 4px;
}
code {
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 8.2pt;
  background-color: #f1f5f9;
  padding: 1px 3px;
  border-radius: 3px;
}
pre {
  background-color: #f8fafc;
  border: 1px solid #cbd5e1;
  border-radius: 4px;
  padding: 6px 8px;
  font-size: 7.7pt;
  line-height: 1.3;
  white-space: pre-wrap;
  page-break-inside: avoid;
  margin: 5px 0 8px 0;
}
pre code { background: none; padding: 0; }
hr { border: none; border-top: 1px solid #cbd5e1; margin: 8px 0; }
"""


def build_pdf() -> int:
    md_text = MD_PATH.read_text(encoding="utf-8")
    body_html = markdown.markdown(md_text, extensions=["tables", "fenced_code"])
    full_html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>{CSS}</style>
</head>
<body>
{body_html}
</body>
</html>
"""
    HTML_PATH.write_text(full_html, encoding="utf-8")
    try:
        subprocess.run(
            [
                CHROME,
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--print-to-pdf={PDF_PATH}",
                HTML_PATH.as_uri(),
            ],
            check=True,
        )
    finally:
        if HTML_PATH.exists():
            HTML_PATH.unlink()

    page_count = len(PdfReader(str(PDF_PATH)).pages)
    print(f"Generated {PDF_PATH} ({page_count} pages)")
    if page_count > 10:
        raise SystemExit(f"ERROR: Report exceeds 10-page limit ({page_count} pages)")
    return page_count


if __name__ == "__main__":
    build_pdf()
