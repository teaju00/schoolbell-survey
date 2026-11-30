#!/usr/bin/env python3
"""구글 폼 -> 설문 명세(JSON).

사용법:
    python google_form.py "https://docs.google.com/forms/d/e/.../viewform" 명세.json
    python google_form.py 저장한_폼.html 명세.json

- 응답 화면 링크(viewform)를 그대로 넣는다. 로그인해야 열리는 폼은 브라우저에서
  '다른 이름으로 저장(웹페이지, HTML만)' 한 파일을 넣는다.
- 폼 페이지 안의 FB_PUBLIC_LOAD_DATA_ 를 읽는다. 응답 데이터는 읽지 않는다.
- 학교종이에 없는 형식(날짜, 시간, 파일 업로드, 체크박스 표 등)은 가장 가까운 형식으로 바꾸고
  명세의 "note" 와 화면 출력으로 알린다.
"""
import json
import re
import sys
import urllib.request

TYPE = {0: "short", 1: "paragraph", 2: "radio", 3: "dropdown", 4: "checkbox", 5: "scale",
        6: "info", 7: "grid", 8: "section", 9: "date", 10: "time", 11: "image", 12: "video",
        13: "file", 18: "rating"}


def load_html(src):
    if re.match(r"https?://", src):
        url = src.split("?")[0]
        url = re.sub(r"/(edit|formResponse|prefill)$", "/viewform", url)
        if not url.endswith("/viewform"):
            url = url.rstrip("/") + "/viewform"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "ko"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode("utf-8", errors="replace")
    with open(src, encoding="utf-8", errors="replace") as f:
        return f.read()


def load_data(html):
    m = re.search(r"FB_PUBLIC_LOAD_DATA_\s*=\s*(\[.*?\]);\s*</script>", html, re.S)
    if not m:
        raise SystemExit("폼 데이터를 찾지 못했습니다. 로그인이 필요한 폼이거나 응답 링크(viewform)가 아닙니다. "
                         "브라우저에서 폼을 열고 HTML 로 저장한 파일을 넣어 보세요.")
    return json.loads(m.group(1))


def _g(a, *idx, default=None):
    for i in idx:
        if not isinstance(a, list) or i >= len(a) or a[i] is None:
            return default
        a = a[i]
    return a


def _options(field):
    opts, other = [], False
    for o in _g(field, 1, default=[]) or []:
        text = _g(o, 0, default="")
        if _g(o, 4) or text == "":
            other = True
            continue
        opts.append(str(text))
    return opts, other


def convert(data):
    form = data[1]
    title = _g(form, 8) or _g(data, 3) or "구글 폼 설문"
    spec = {"title": title}
    if _g(form, 0):
        spec["description"] = _g(form, 0)
    out, notes = [], []
    section = ""
    for item in _g(form, 1, default=[]) or []:
        t = TYPE.get(_g(item, 3), f"unknown:{_g(item, 3)}")
        qtitle = (_g(item, 1) or "").strip()
        desc = (_g(item, 2) or "").strip()
        fields = _g(item, 4, default=[]) or []
        f0 = fields[0] if fields else []
        required = bool(_g(f0, 2))
        prefix = f"[{section}] " if section else ""
        q = {"title": prefix + qtitle, "required": required}
        if desc:
            q["description"] = desc
        if t == "section":
            section = qtitle
            continue
        if t in ("info", "image", "video"):
            if qtitle or desc:
                notes.append(f"안내문/그림 '{qtitle[:20]}' 는 문항이 아니라 건너뜀(필요하면 설명에 넣기)")
            continue
        if t in ("short", "paragraph"):
            q["type"] = "text"
        elif t in ("radio", "dropdown"):
            opts, other = _options(f0)
            q.update({"type": "single", "options": opts, "other": other})
        elif t == "checkbox":
            opts, other = _options(f0)
            q.update({"type": "multi", "options": opts, "other": other, "min": 1 if required else 0})
        elif t == "scale":
            nums = [str(_g(o, 0)) for o in (_g(f0, 1, default=[]) or [])]
            lo, hi = _g(f0, 3, 0, default=""), _g(f0, 3, 1, default="")
            labels = [n + (f" ({lo})" if i == 0 and lo else f" ({hi})" if i == len(nums) - 1 and hi else "")
                      for i, n in enumerate(nums)]
            q.update({"type": "single", "options": labels})
        elif t == "rating":
            nums = [str(_g(o, 0)) for o in (_g(f0, 1, default=[]) or [])] or ["1", "2", "3", "4", "5"]
            q.update({"type": "single", "options": nums, "note": "별점 문항을 단수 응답으로 바꿈"})
        elif t == "grid":
            cols = [str(_g(o, 0)) for o in (_g(f0, 1, default=[]) or [])]
            rows = [str(_g(f, 3, 0, default="")) for f in fields]
            is_checkbox = bool(_g(f0, 11, 0))
            if is_checkbox:
                for r in rows:
                    out.append({"type": "multi", "title": f"{prefix}{qtitle} - {r}", "options": cols,
                                "required": required, "min": 1 if required else 0,
                                "note": "체크박스 표를 행마다 복수 응답 문항으로 나눔"})
                notes.append(f"'{qtitle[:20]}': 체크박스 표는 학교종이에 없어 행마다 복수 응답으로 나눔")
                continue
            q.update({"type": "scale_table", "rows": rows, "columns": cols})
            q.pop("required")
        elif t in ("date", "time"):
            q["type"] = "text"
            example = "예: 2026-12-01" if t == "date" else "예: 14:30"
            q["description"] = (desc + "\n" if desc else "") + example
            q["note"] = f"{'날짜' if t == 'date' else '시간'} 문항을 주관식으로 바꿈"
            notes.append(f"'{qtitle[:20]}': {q['note']}")
        elif t == "file":
            q["type"] = "text"
            q["note"] = "파일 업로드는 학교종이 설문에 없어 주관식(링크 붙여넣기)으로 바꿈"
            q["description"] = (desc + "\n" if desc else "") + "파일 대신 링크를 붙여 넣어 주세요."
            notes.append(f"'{qtitle[:20]}': {q['note']}")
        else:
            q["type"] = "text"
            q["note"] = f"모르는 구글 폼 형식({t})을 주관식으로 바꿈"
            notes.append(f"'{qtitle[:20]}': {q['note']}")
        out.append(q)
        if t in ("radio", "dropdown", "checkbox") and any(_g(o, 2) for o in (_g(f0, 1, default=[]) or [])):
            notes.append(f"'{qtitle[:20]}': 답에 따라 섹션으로 이동하는 설정이 있습니다. 학교종이 조건부 문항(show_if)으로 직접 옮겨야 합니다.")
    spec["questions"] = out
    return spec, notes


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    spec, notes = convert(load_data(load_html(argv[0])))
    with open(argv[1], "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"완료: {argv[1]} (제목: {spec['title']}, 문항 {len(spec['questions'])}개)")
    for n in notes:
        print("  확인:", n)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
