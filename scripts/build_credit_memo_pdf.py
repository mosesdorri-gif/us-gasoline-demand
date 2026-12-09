"""Render reports/credit_memo.md to reports/credit_memo.pdf (US Letter, two pages).

Needs pandoc and a Chrome/Chromium binary:  python scripts/build_credit_memo_pdf.py [path-to-chrome]
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPORTS = Path(__file__).resolve().parent.parent / "reports"
chrome = sys.argv[1] if len(sys.argv) > 1 else next(
    p for p in ["google-chrome", "chromium", "chromium-browser"] if shutil.which(p))

html = REPORTS / "_credit_memo.html"  # beside the memo so the relative figure path resolves
subprocess.run(["pandoc", "credit_memo.md", "-s", "--metadata", "title= ", "-c", "credit_memo.css", "-o", html.name],
               cwd=REPORTS, check=True)
html.write_text(re.sub(r'<header id="title-block-header">.*?</header>', "", html.read_text(), flags=re.S))
try:
    subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={REPORTS / 'credit_memo.pdf'}", html.as_uri()], check=True, capture_output=True)
finally:
    html.unlink()
print("wrote", REPORTS / "credit_memo.pdf")
