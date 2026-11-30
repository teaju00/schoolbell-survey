#!/usr/bin/env python3
"""학교종이 설문 JSON 검사기.

사용법:
    python check_survey.py 설문.json [설문2.json ...]

학교종이에서 내보낸 JSON과 build_survey.py 가 만든 JSON 모두 검사한다.
오류가 있으면 종료 코드 1. 표준 라이브러리만 쓴다.
"""
import json
import re
import sys
from collections import Counter

QTYPES = {"radio", "checkbox", "text", "signature", "afterschool",
          "table-checkbox", "table-radio", "table-text", "radio.hidden"}
OTYPES = {"number", "text", "signature", "afterschool"}
TABLE_TYPES = {"table-checkbox", "table-radio", "table-text"}


def check(d):
    err, warn = [], []
    for k in ("type", "open_at", "close_at", "title", "questions"):
        if k not in d:
            err.append(f"설문에 '{k}' 키가 없습니다.")
    if err:
        return err, warn
    flags = set(d["type"].split(","))
    if not {"default", "open_at"} <= flags:
        warn.append(f"type 에 default,open_at 이 없습니다: {d['type']}")
    if d["close_at"] <= d["open_at"]:
        err.append("마감 시각이 시작 시각보다 빠르거나 같습니다.")
    qs = d["questions"]
    if not isinstance(qs, dict) or not qs:
        return err + ["questions 가 비었거나 객체가 아닙니다."], warn

    ids = Counter()
    for key, q in qs.items():
        if q.get("id") != key:
            err.append(f"문항 키와 id 가 다릅니다: {key}")
        ids[key] += 1
        for ok, o in q.get("options", {}).items():
            if q.get("type") != "table-checkbox":
                ids[ok] += 1
            if o.get("id") != ok:
                err.append(f"보기 키와 id 가 다릅니다: {q.get('text', '')[:20]} / {ok}")
    err += [f"id 가 겹칩니다: {k}" for k, v in ids.items() if v > 1]

    prios = sorted(q.get("priority", -1) for q in qs.values())
    if prios != list(range(len(qs))):
        warn.append("문항 priority 가 0부터 빈틈없이 이어지지 않습니다(학교종이는 priority 순으로 보여 줍니다).")

    numbered = [q for q in qs.values() if q.get("type") != "radio.hidden"
                and re.match(r"^\s*(?:[Qq]?\d{1,3}\s*[.)]|\(\d{1,3}\)|[①-⑳])", q.get("text", ""))]
    if numbered:
        warn.append(f"제목이 번호로 시작하는 문항이 {len(numbered)}개 있습니다. 학교종이가 번호를 붙이므로 "
                    "'3. 1. 질문' 처럼 겹쳐 보입니다.")
    for q in qs.values():
        name = f"[{q.get('priority')}] {q.get('text', '')[:30]}"
        t = q.get("type")
        if t == "radio.hidden" and q.get("min_checked_option_cnt"):
            warn.append(f"{name}: 객관식 표의 행에 필수를 넣어도 학교종이는 필수로 처리하지 않습니다.")
        if t not in QTYPES:
            err.append(f"{name}: 모르는 문항 type {t!r}")
            continue
        opts = q.get("options", {})
        for o in opts.values():
            if o.get("type") not in OTYPES:
                err.append(f"{name}: 모르는 보기 type {o.get('type')!r}")
        op = sorted(o.get("priority", -1) for o in opts.values())
        if t not in TABLE_TYPES and op != list(range(len(opts))):
            warn.append(f"{name}: 보기 priority 가 0부터 이어지지 않습니다.")
        if t in ("radio", "radio.hidden") and q.get("max_checked_option_cnt", 1) != 1:
            err.append(f"{name}: 단수 응답인데 max_checked_option_cnt 가 1이 아닙니다.")
        if t in ("radio", "checkbox", "radio.hidden") and not opts:
            err.append(f"{name}: 보기가 없습니다.")
        if t == "checkbox":
            mn, mx = q.get("min_checked_option_cnt", 0), q.get("max_checked_option_cnt", len(opts))
            if mx > len(opts) or mn > mx:
                err.append(f"{name}: min/max({mn}/{mx})가 보기 수({len(opts)})와 맞지 않습니다.")
        if t in ("text", "signature", "table-text") and len(opts) != 1:
            err.append(f"{name}: 입력 문항은 빈 보기가 정확히 하나여야 합니다.")
        if t in TABLE_TYPES:
            tb = q.get("table") or {}
            data, x, y = tb.get("data", {}), tb.get("x", 0), tb.get("y", 0)
            for cell in data:
                cx, cy = (int(v) for v in cell.split("x"))
                if not (0 <= cx < x and 0 <= cy < y):
                    err.append(f"{name}: 표 칸 {cell} 이 표 크기({x}x{y}) 밖입니다.")
            if t == "table-checkbox":
                for ok in opts:
                    cx, cy = (int(v) for v in ok.split("x"))
                    if not (1 <= cx < x and 1 <= cy < y):
                        err.append(f"{name}: 선착순 칸 {ok} 이 표 밖입니다.")
            if t == "table-radio":
                rows = [q2 for q2 in qs.values() if q2.get("type") == "radio.hidden"
                        and (q2.get("dependency") or {}).get("id") == q["id"]]
                if len(rows) != y - 1:
                    err.append(f"{name}: 표 행 {y - 1}개인데 숨은 행 문항이 {len(rows)}개입니다.")
        if t == "afterschool":
            if "afterschool" not in flags:
                warn.append(f"{name}: 수강신청 문항이 있는데 설문 type 에 afterschool 이 없습니다.")
            for o in opts.values():
                for h in o.get("hours", []):
                    if not 0 <= h.get("dayIndex", -1) <= 6:
                        err.append(f"{name}: dayIndex 가 0~6 밖입니다.")
        dep = q.get("dependency")
        if dep:
            parent = qs.get(dep.get("id"))
            if not parent:
                err.append(f"{name}: 조건(dependency)이 가리키는 문항이 없습니다.")
                continue
            if parent.get("priority", 0) >= q.get("priority", 0):
                err.append(f"{name}: 조건 문항이 이 문항보다 뒤에 있습니다.")
            for c in dep.get("conditions", []):
                for oid in c:
                    if oid not in parent.get("options", {}):
                        err.append(f"{name}: 조건 보기 {oid[:8]} 가 부모 문항에 없습니다.")
            if t == "radio.hidden" and parent.get("type") != "table-radio":
                err.append(f"{name}: radio.hidden 은 table-radio 문항에만 붙습니다.")
    return err, warn


def summary(d):
    qs = sorted(d["questions"].values(), key=lambda q: q.get("priority", 0))
    lines = []
    n = 0
    for q in qs:
        if q["type"] == "radio.hidden":
            lines.append(f"      - {q['text']}")
            continue
        n += 1
        req = "필수" if q.get("min_checked_option_cnt", 0) > 0 else "선택"
        dep = " 조건부" if q.get("dependency") else ""
        lines.append(f"  {n:>2}. ({q['type']}, {req}{dep}) {q['text']}")
    return "\n".join(lines)


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    bad = 0
    for p in argv:
        with open(p, encoding="utf-8-sig") as f:
            d = json.load(f)
        err, warn = check(d)
        print(f"== {p}\n  제목: {d.get('title')}  type: {d.get('type')}")
        if "questions" in d and not err:
            print(summary(d))
        for w in warn:
            print(f"  주의: {w}")
        for e in err:
            print(f"  오류: {e}")
        print("  결과:", "통과" if not err else f"오류 {len(err)}건")
        bad |= bool(err)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
