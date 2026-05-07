#!/usr/bin/env python3
"""
O'Reilly Book to PDF Converter
Fetches all chapters of "Salesforce Architect's Handbook" using session cookies
and converts them to a single merged PDF.
"""

import os
import sys
import time
import requests
from weasyprint import HTML, CSS
from PyPDF2 import PdfMerger

# ─── Session cookies from browser ───────────────────────────────────────────
COOKIES = {
    "orm-jwt": "eyJhbGciOiJSUzI1NiIsImtpZCI6ImI1ZjliMGU1YzM1ZDRiY2NjYjY1YzZkOGQxYzQ2MWI5In0.eyJhY2N0cyI6WyJmNDdhMTQ0Ny05MmZlLTQyZTgtYmRjMS0wOTNlZmJjOTkyYzAiXSwiZWlkcyI6eyJleGFjdHRhcmdldCI6InBsYXRmb3JtX3Byb2RfNzMxZGYzZDgtMzk0My00YjQ1LTg0ZTktZGJjN2MxNGUxYzBjIiwiaGVyb24iOiI3MzFkZjNkOC0zOTQzLTRiNDUtODRlOS1kYmM3YzE0ZTFjMGMifSwiZW52IjoicHJvZHVjdGlvbiIsImV4cCI6MTc3MTQzNzc3NiwiaW5kaXZpZHVhbCI6dHJ1ZSwicGVybXMiOnsiYWNhZG0iOiJ2IiwiYmFkZ2UiOiJwIiwiYmV0YSI6InYiLCJjbmZyYyI6InYiLCJjcHJleCI6InYiLCJjc3N0ZCI6InYiLCJlcHVicyI6InYiLCJnZW5haSI6InYiLCJscnB0aCI6InYiLCJsdnRyZyI6InYiLCJub3RlIjoiY2V2Iiwib3Jpb2wiOiJ2IiwicGx5bHMiOiJjZXYiLCJwcmNoIjoidiIsInNic2NwIjoiY2V2IiwidXNhZ2UiOiJjIiwidXNycGYiOiJldiIsInZpZGVvIjoidiJ9LCJzdWIiOiI3MzFkZjNkOC0zOTQzLTRiNDUtODRlOS1kYmM3YzE0ZTFjMGMifQ.tV1aoIGfC1qUOW6_yeboOP_rpMQ4QpCEULzfVzDDqHiMWncqFuELmWm8oEpF2JsmRF-4HSpqdNMdWBHt3rHYFoMjezSFkK9a-pk1j6hnXkc8UMDy8UWMuDD1Kqv5XUxczBtDMSKU9-zJf2Zm0Ch6a3H9nJ3HRpJrcyofFZGsFrk",
    "csrftoken": "7joq8gSuSOoBJxVnBwDOsPI13QYF1zHo",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://learning.oreilly.com/",
}

# ─── All chapter URLs ────────────────────────────────────────────────────────
BASE = "https://learning.oreilly.com/library/view/salesforce-architects-handbook/9781484266311/html/"

CHAPTERS = [
    ("00_Front_Matter",   BASE + "491343_1_En_BookFrontmatter_OnlinePDF.xhtml"),
    ("01_Chapter_1",      BASE + "491343_1_En_1_Chapter.xhtml"),
    ("02_Chapter_2",      BASE + "491343_1_En_2_Chapter.xhtml"),
    ("03_Chapter_3",      BASE + "491343_1_En_3_Chapter.xhtml"),
    ("04_Chapter_4",      BASE + "491343_1_En_4_Chapter.xhtml"),
    ("05_Chapter_5",      BASE + "491343_1_En_5_Chapter.xhtml"),
    ("06_Chapter_6",      BASE + "491343_1_En_6_Chapter.xhtml"),
    ("07_Chapter_7",      BASE + "491343_1_En_7_Chapter.xhtml"),
    ("08_Chapter_8",      BASE + "491343_1_En_8_Chapter.xhtml"),
    ("09_Chapter_9",      BASE + "491343_1_En_9_Chapter.xhtml"),
    ("10_Back_Matter",    BASE + "491343_1_En_BookBackmatter_OnlinePDF.xhtml"),
]

OUTPUT_DIR = "/Users/ravishankar/AI/Stock Analysis & Trading - Powered By AI/oreilly_pdfs"
FINAL_PDF  = "/Users/ravishankar/AI/Stock Analysis & Trading - Powered By AI/Salesforce_Architects_Handbook.pdf"

# ─── CSS to clean up the page for PDF ───────────────────────────────────────
PRINT_CSS = CSS(string="""
    /* Hide navigation, sidebars, headers, footers */
    nav, header, footer, aside,
    [class*="nav"], [class*="sidebar"], [class*="header"], [class*="footer"],
    [class*="toolbar"], [class*="toc"], [class*="breadcrumb"],
    [class*="banner"], [class*="ad"], [class*="cookie"],
    [data-testid*="nav"], [data-testid*="header"], [data-testid*="sidebar"],
    .orm-Header, .orm-Footer, .orm-Sidebar, .orm-TOC,
    #sbo-toc-sidebar, .sbo-sidebar, .reader-toolbar,
    .chapter-nav, .book-nav, .navigation {
        display: none !important;
    }
    
    /* Main content styling */
    body {
        font-family: Georgia, 'Times New Roman', serif;
        font-size: 11pt;
        line-height: 1.6;
        color: #000;
        background: #fff;
        margin: 0;
        padding: 0;
    }
    
    /* Content area */
    #sbo-rt-content, .reader-content, main, article, .chapter-content {
        max-width: 100% !important;
        margin: 0 !important;
        padding: 20px !important;
    }
    
    /* Headings */
    h1 { font-size: 22pt; margin: 20pt 0 10pt; page-break-before: always; }
    h2 { font-size: 16pt; margin: 16pt 0 8pt; }
    h3 { font-size: 13pt; margin: 12pt 0 6pt; }
    h4, h5, h6 { font-size: 11pt; margin: 8pt 0 4pt; }
    
    /* Images */
    img { max-width: 100%; height: auto; display: block; margin: 10pt auto; }
    
    /* Tables */
    table { width: 100%; border-collapse: collapse; margin: 10pt 0; }
    th, td { border: 1px solid #ccc; padding: 6pt; text-align: left; }
    th { background: #f0f0f0; font-weight: bold; }
    
    /* Code blocks */
    pre, code { font-family: 'Courier New', monospace; font-size: 9pt; background: #f5f5f5; }
    pre { padding: 8pt; border: 1px solid #ddd; overflow: auto; white-space: pre-wrap; }
    
    /* Page breaks */
    @page { margin: 2cm; size: A4; }
    p { orphans: 3; widows: 3; }
    h1, h2, h3 { page-break-after: avoid; }
    figure, table, pre { page-break-inside: avoid; }
""")


def fetch_chapter(name, url, session):
    """Fetch a chapter HTML page using the authenticated session."""
    print(f"  Fetching: {name} ...")
    try:
        resp = session.get(url, timeout=30)
        resp.raise_for_status()
        print(f"    ✓ HTTP {resp.status_code} ({len(resp.content)} bytes)")
        return resp.text
    except Exception as e:
        print(f"    ✗ Error fetching {url}: {e}")
        return None


def html_to_pdf(html_content, output_path, base_url):
    """Convert HTML content to PDF using WeasyPrint."""
    try:
        doc = HTML(string=html_content, base_url=base_url)
        doc.write_pdf(output_path, stylesheets=[PRINT_CSS])
        size_kb = os.path.getsize(output_path) / 1024
        print(f"    ✓ PDF saved: {output_path} ({size_kb:.1f} KB)")
        return True
    except Exception as e:
        print(f"    ✗ Error converting to PDF: {e}")
        return False


def merge_pdfs(pdf_files, output_path):
    """Merge multiple PDF files into one."""
    print(f"\nMerging {len(pdf_files)} PDFs into final book...")
    merger = PdfMerger()
    for pdf_file in pdf_files:
        if os.path.exists(pdf_file):
            merger.append(pdf_file)
            print(f"  + {os.path.basename(pdf_file)}")
        else:
            print(f"  ✗ Missing: {pdf_file}")
    
    merger.write(output_path)
    merger.close()
    size_mb = os.path.getsize(output_path) / (1024 * 1024)
    print(f"\n✅ Final PDF: {output_path} ({size_mb:.1f} MB)")


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Set up session with cookies
    session = requests.Session()
    session.cookies.update(COOKIES)
    session.headers.update(HEADERS)
    
    pdf_files = []
    
    print("=" * 60)
    print("Salesforce Architect's Handbook - PDF Converter")
    print("=" * 60)
    
    for i, (name, url) in enumerate(CHAPTERS, 1):
        print(f"\n[{i}/{len(CHAPTERS)}] {name}")
        
        # Fetch HTML
        html = fetch_chapter(name, url, session)
        if not html:
            print(f"  Skipping {name} due to fetch error.")
            continue
        
        # Convert to PDF
        pdf_path = os.path.join(OUTPUT_DIR, f"{name}.pdf")
        success = html_to_pdf(html, pdf_path, url)
        if success:
            pdf_files.append(pdf_path)
        
        # Be polite - small delay between requests
        if i < len(CHAPTERS):
            time.sleep(1)
    
    # Merge all PDFs
    if pdf_files:
        merge_pdfs(pdf_files, FINAL_PDF)
        print(f"\n🎉 Done! Book saved to:\n   {FINAL_PDF}")
    else:
        print("\n❌ No PDFs were generated. Check the errors above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
