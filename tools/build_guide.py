#!/usr/bin/env python3
"""사용 가이드 kami HTML -> PDF.

    python tools/build_guide.py

docs/guide/guide.html(kami 장문 서식, 흰 바탕)을 Chrome 또는 Edge 헤드리스로 인쇄해
docs/schoolbell-survey-guide.pdf 를 만든다. 한글 경로에서 인쇄가 조용히 실패한 적이 있어
영문 임시 폴더에 HTML 과 그림을 복사해 인쇄한다.

글꼴: kami 한국어 서식은 Source Han Serif K 를 먼저 찾고, 없으면 Noto Serif KR 로 넘어간다.
글꼴 파일은 저장소에 넣지 않는다(설치된 글꼴을 쓴다).
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "guide" / "guide.html"
OUT = ROOT / "docs" / "schoolbell-survey-guide.pdf"
BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "google-chrome", "chromium", "chromium-browser"]


def browser():
    for b in BROWSERS:
        if Path(b).is_file() or shutil.which(b):
            return b
    return None


def main():
    b = browser()
    if not b:
        print("Chrome 이나 Edge 를 찾지 못했습니다.")
        return 1
    page = SRC.read_text(encoding="utf-8")
    if chr(0x2014) in page:
        print("경고: 가이드에 줄표(U+2014)가 있습니다.")
    tmp = Path(tempfile.mkdtemp(prefix="sbguide_"))
    try:
        shutil.copy(SRC, tmp / "guide.html")
        shutil.copytree(SRC.parent / "img", tmp / "img")
        pdf = tmp / "guide.pdf"
        subprocess.run([b, "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer",
                        f"--user-data-dir={tmp / 'u'}", f"--print-to-pdf={pdf}", (tmp / "guide.html").as_uri()],
                       capture_output=True, timeout=180)
        if not pdf.exists():
            print("PDF 가 만들어지지 않았습니다.")
            return 1
        shutil.copy(pdf, OUT)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"완료: {OUT} ({OUT.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
