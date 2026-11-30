#!/usr/bin/env python3
"""설문 원본에서 글자를 뽑는다: hwpx, docx, xlsx, pdf, txt/md, 학교종이 JSON.

사용법:
    python extract_text.py 원본파일 [-o 결과.txt]

- 표는 한 행을 한 줄로, 칸을 ' | ' 로 이어 보여 준다(설문 표를 알아보기 쉽게).
- hwpx/docx/xlsx 는 표준 라이브러리만으로 읽는다.
- pdf 는 pypdf 또는 PyMuPDF 가 깔려 있으면 쓴다. 없으면 안내만 하고 끝낸다
  (Claude 는 PDF 를 직접 읽을 수 있으니 그 방법을 쓴다).
- hwp(옛 한글 바이너리)는 한글에서 hwpx 로 다시 저장한 뒤 넣는다.
"""
import argparse
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET


def _local(tag):
    return tag.rsplit("}", 1)[-1]


# ---------------- hwpx ----------------
def _hwpx_par_text(p):
    return "".join(t.text or "" for t in p.iter() if _local(t.tag) == "t").strip()


def _hwpx_walk(node, out):
    for child in node:
        name = _local(child.tag)
        if name == "tbl":
            for tr in (c for c in child.iter() if _local(c.tag) == "tr"):
                cells = []
                for tc in (c for c in tr if _local(c.tag) == "tc"):
                    paras = [_hwpx_par_text(p) for p in tc.iter() if _local(p.tag) == "p"]
                    cells.append(" / ".join(x for x in paras if x))
                if any(cells):
                    out.append(" | ".join(cells))
            out.append("")
        elif name == "p":
            has_table = any(_local(c.tag) == "tbl" for c in child.iter())
            if has_table:
                _hwpx_walk(child, out)
            else:
                t = _hwpx_par_text(child)
                if t:
                    out.append(t)
        else:
            _hwpx_walk(child, out)


def hwpx(path):
    z = zipfile.ZipFile(path)
    names = sorted((n for n in z.namelist() if re.match(r"Contents/section\d+\.xml$", n)),
                   key=lambda n: int(re.findall(r"\d+", n)[-1]))
    out = []
    for n in names:
        _hwpx_walk(ET.fromstring(z.read(n)), out)
    return "\n".join(out)


# ---------------- docx ----------------
def docx(path):
    z = zipfile.ZipFile(path)
    body = ET.fromstring(z.read("word/document.xml"))
    out = []

    def ptext(p):
        return "".join(t.text or "" for t in p.iter() if _local(t.tag) == "t").strip()

    def walk(node):
        for el in node:
            name = _local(el.tag)
            if name == "p":
                t = ptext(el)
                if t:
                    out.append(t)
            elif name == "tbl":
                for tr in (c for c in el if _local(c.tag) == "tr"):
                    cells = [" / ".join(x for x in (ptext(p) for p in tc.iter() if _local(p.tag) == "p") if x)
                             for tc in tr if _local(tc.tag) == "tc"]
                    if any(cells):
                        out.append(" | ".join(cells))
                out.append("")
            else:
                walk(el)

    walk(body)
    return "\n".join(out)


# ---------------- xlsx ----------------
def _col_index(ref):
    letters = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def xlsx(path):
    z = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")):
            shared.append("".join(t.text or "" for t in si.iter() if _local(t.tag) == "t"))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = {r.get("Id"): r.get("Target") for r in rels}
    out = []
    for sh in (e for e in wb.iter() if _local(e.tag) == "sheet"):
        rid = next(v for k, v in sh.attrib.items() if k.endswith("}id"))
        t = target[rid].lstrip("/")
        t = t if t.startswith("xl/") else "xl/" + t
        out.append(f"### 시트: {sh.get('name')}")
        root = ET.fromstring(z.read(t))
        for row in (e for e in root.iter() if _local(e.tag) == "row"):
            cells = {}
            for c in (e for e in row if _local(e.tag) == "c"):
                kind = c.get("t")
                v = next((e.text for e in c if _local(e.tag) == "v"), None)
                if kind == "s" and v is not None:
                    v = shared[int(v)]
                elif kind == "inlineStr":
                    v = "".join(e.text or "" for e in c.iter() if _local(e.tag) == "t")
                if v not in (None, ""):
                    cells[_col_index(c.get("r"))] = v
            if cells:
                width = max(cells) + 1
                out.append(" | ".join(cells.get(i, "") for i in range(width)))
        out.append("")
    return "\n".join(out)


# ---------------- pdf ----------------
def pdf(path):
    try:
        import pypdf  # noqa
        r = pypdf.PdfReader(path)
        return "\n\n".join(f"### {i} 쪽\n{(p.extract_text() or '').strip()}" for i, p in enumerate(r.pages, 1))
    except ImportError:
        pass
    try:
        import fitz  # PyMuPDF
        d = fitz.open(path)
        return "\n\n".join(f"### {i} 쪽\n{p.get_text().strip()}" for i, p in enumerate(d, 1))
    except ImportError:
        raise SystemExit("PDF 글자 추출 도구(pypdf, PyMuPDF)가 없습니다. "
                         "Claude 에게 PDF 를 직접 읽게 하거나 `pip install pypdf` 뒤 다시 실행하세요.")


# ---------------- 학교종이 JSON ----------------
def hakgyojong(path):
    from survey_to_spec import to_spec  # 같은 폴더
    with open(path, encoding="utf-8-sig") as f:
        return json.dumps(to_spec(json.load(f)), ensure_ascii=False, indent=2)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source")
    ap.add_argument("-o", "--out")
    a = ap.parse_args(argv)
    ext = a.source.lower().rsplit(".", 1)[-1]
    if ext == "hwp":
        print("hwp(옛 한글 형식)는 바로 읽을 수 없습니다. 한글에서 '다른 이름으로 저장 > hwpx' 로 저장한 뒤 넣어 주세요.",
              file=sys.stderr)
        return 2
    readers = {"hwpx": hwpx, "docx": docx, "xlsx": xlsx, "xlsm": xlsx, "pdf": pdf, "json": hakgyojong}
    if ext in readers:
        text = readers[ext](a.source)
    elif ext in ("txt", "md", "csv", "tsv"):
        with open(a.source, encoding="utf-8-sig", errors="replace") as f:
            text = f.read()
    else:
        print(f"지원하지 않는 형식입니다: .{ext} (hwpx, docx, xlsx, pdf, txt, md, csv, 학교종이 json)", file=sys.stderr)
        return 2
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"완료: {a.out} ({len(text)}자)")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
