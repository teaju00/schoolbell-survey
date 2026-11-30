#!/usr/bin/env python3
"""학교종이 설문 JSON -> 설문 명세(JSON). 이미 있는 학교종이 설문을 고칠 때 쓴다.

사용법:
    python survey_to_spec.py 학교종이설문.json 명세.json

명세를 고친 뒤 build_survey.py 로 다시 만들면 된다(문항 id 는 새로 매겨진다).
"""
import json
import sys
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))


def _when(ms):
    return datetime.fromtimestamp(ms / 1000, KST).strftime("%Y-%m-%d %H:%M")


def _sorted(d):
    return sorted(d.values(), key=lambda o: o.get("priority", 0))


def _table(q):
    data = q["table"]["data"]
    cols = [data[f"{x}x0"]["val"] for x in range(1, q["table"]["x"]) if f"{x}x0" in data]
    rows = [data[f"0x{y}"]["val"] for y in range(1, q["table"]["y"]) if f"0x{y}" in data]
    return rows, cols


def to_spec(d):
    qs = d["questions"]
    ordered = [q for q in _sorted(qs) if q["type"] != "radio.hidden"]
    keys = {q["id"]: f"q{i}" for i, q in enumerate(ordered, 1)}
    spec = {"title": d.get("title", ""), "open_at": _when(d["open_at"]), "close_at": _when(d["close_at"])}
    if d.get("description"):
        spec["description"] = d["description"]
    if d.get("anonymous"):
        spec["anonymous"] = True
    if d.get("private") is False:
        spec["private"] = False
    out = []
    for q in ordered:
        t = q["type"]
        s = {"key": keys[q["id"]], "title": q.get("text", "")}
        if q.get("description"):
            s["description"] = q["description"]
        req = q.get("min_checked_option_cnt", 0) > 0
        if t in ("radio", "checkbox"):
            s["type"] = "single" if t == "radio" else "multi"
            opts = []
            for o in _sorted(q["options"]):
                if o["type"] == "text":
                    s["other"] = True
                    if o["text"] != "기타":
                        s["other_label"] = o["text"]
                elif o.get("quota"):
                    opts.append({"text": o["text"], "quota": o["quota"]})
                else:
                    opts.append(o["text"])
            s["options"] = opts
            if t == "checkbox":
                s["min"] = q.get("min_checked_option_cnt", 0)
                s["max"] = q.get("max_checked_option_cnt", len(q["options"]))
        elif t in ("text", "signature"):
            s["type"] = t
        elif t == "table-radio":
            s["type"] = "scale_table"
            s["rows"], s["columns"] = _table(q)
        elif t == "table-text":
            s["type"] = "text_table"
            s["rows"], s["columns"] = _table(q)
        elif t == "table-checkbox":
            s["type"] = "quota_table"
            s["rows"], s["columns"] = _table(q)
            quotas = {o.get("quota") for o in q["options"].values()}
            s["quota"] = quotas.pop() if len(quotas) == 1 else 1
            s["max"] = q.get("max_checked_option_cnt", 1)
        elif t == "afterschool":
            s["type"] = "afterschool"
            s["courses"] = [{"name": o["text"], "grades": o.get("tags", []), "fees": o.get("score", {}),
                             "quota": o.get("quota") or 0, "waitlist": o.get("waitlist", 0),
                             "times": [{"day": h["dayIndex"], "start": h["start"], "end": h["end"]}
                                       for h in o.get("hours", [])]}
                            for o in _sorted(q["options"])]
            s["min"] = q.get("min_checked_option_cnt", 0)
            s["max"] = q.get("max_checked_option_cnt", len(q["options"]))
        else:
            s["type"] = "text"
            s["note"] = f"모르는 문항 type {t!r} 를 주관식으로 바꿨습니다."
        if t not in ("table-radio", "table-text"):
            s["required"] = req
        dep = q.get("dependency")
        if dep and dep.get("conditions"):
            parent = qs.get(dep["id"])
            if parent:
                labels = [parent["options"][oid]["text"] for c in dep["conditions"] for oid in c
                          if oid in parent["options"]]
                s["show_if"] = {"question": keys.get(dep["id"]), "options": labels}
        out.append(s)
    spec["questions"] = out
    return spec


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    with open(argv[0], encoding="utf-8-sig") as f:
        spec = to_spec(json.load(f))
    with open(argv[1], "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
    print(f"완료: {argv[1]} (문항 {len(spec['questions'])}개)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
