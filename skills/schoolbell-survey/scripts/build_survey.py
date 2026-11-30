#!/usr/bin/env python3
"""설문 명세(JSON) -> 학교종이 설문 불러오기 JSON.

사용법:
    python build_survey.py 명세.json 결과.json
    python build_survey.py 명세.json 결과.json --app-id=<내 학교종이 app_id>
    (app_id 는 '-' 로 시작하므로 반드시 '=' 로 붙여 쓴다)

명세 형식은 references/spec.md 를 본다. 표준 라이브러리만 쓴다.
"""
import argparse
import json
import re
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
DAYS = {"일": 0, "월": 1, "화": 2, "수": 3, "목": 4, "금": 5, "토": 6}
ANSWER_TYPES = {"single", "multi", "text", "signature", "scale_table", "text_table",
                "quota_table", "afterschool"}


class SpecError(ValueError):
    pass


# 학교종이는 문항 번호를 스스로 붙인다(조건부 문항은 번호 없이). 제목 앞 번호를 그대로 두면
# "10. 13. 수강신청" 처럼 겹쳐 보이므로 기본으로 떼어 낸다. (2026-11-30 불러오기 화면에서 확인)
LEADING_NUMBER = re.compile(r"^\s*(?:[Qq]?\d{1,3}\s*[.)]|\(\d{1,3}\)|[①-⑳]|[0-9]{1,3}번[.)]?)\s*")


def strip_number(title):
    return LEADING_NUMBER.sub("", title, count=1) or title


def _uid():
    return str(uuid.uuid4())


def _ms(value, default):
    if value in (None, ""):
        return default
    if isinstance(value, (int, float)):
        return int(value)
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(value, fmt).replace(tzinfo=KST)
            return int(dt.timestamp() * 1000)
        except ValueError:
            pass
    raise SpecError(f"날짜 형식을 읽을 수 없습니다: {value!r} (예: 2026-12-01 09:00)")


def _option(text, kind, priority, quota=None):
    oid = _uid()
    o = {"id": oid, "text": text, "type": kind, "priority": priority, "quota": None}
    if quota is not None:
        o.update({"accept": int(quota), "waitlist": 0, "quota": int(quota)})
    return oid, o


def _desc(q, src):
    d = src.get("description")
    if d:
        q["showDescription"] = True
        q["description"] = d


def _required(src, default=True):
    return bool(src.get("required", default))


class Builder:
    def __init__(self, spec):
        self.spec = spec
        self.questions = {}
        self.prio = 0
        self.by_key = {}        # 명세 key/번호 -> (질문 dict, {보기 글자: 보기 id})
        self.flags = {"default", "open_at"}
        self.tags = []

    # ---------- 공통 ----------
    def _add(self, q, key=None, option_ids=None):
        q["priority"] = self.prio
        self.prio += 1
        self.questions[q["id"]] = q
        if key is not None:
            self.by_key[str(key)] = (q, option_ids or {})
        return q

    def _choices(self, src, n):
        opts = src.get("options") or []
        if not opts and src.get("type") in ("single", "multi"):
            raise SpecError(f"{n}번 문항: 보기(options)가 없습니다.")
        options, ids = {}, {}
        has_quota = False
        for i, o in enumerate(opts):
            text, quota = (o, None) if isinstance(o, str) else (o["text"], o.get("quota"))
            if text in ids:
                raise SpecError(f"{n}번 문항: 보기 '{text}' 가 두 번 있습니다.")
            has_quota |= quota is not None
            oid, od = _option(text, "number", i, quota)
            options[oid] = od
            ids[text] = oid
        if src.get("other"):
            label = src.get("other_label", "기타")
            oid, od = _option(label, "text", len(options))
            options[oid] = od
            ids[label] = oid
        return options, ids, has_quota

    def _dependency(self, q, src, n):
        cond = src.get("show_if")
        if not cond:
            return
        ref = str(cond.get("question"))
        if ref not in self.by_key:
            raise SpecError(f"{n}번 문항: show_if 가 가리키는 문항 '{ref}' 이 앞에 없습니다.")
        parent, ids = self.by_key[ref]
        wanted = cond.get("options") or []
        if not wanted:
            raise SpecError(f"{n}번 문항: show_if.options 가 비었습니다.")
        miss = [w for w in wanted if w not in ids]
        if miss:
            raise SpecError(f"{n}번 문항: show_if 보기 {miss} 가 '{ref}' 문항에 없습니다.")
        q["dependency"] = {"id": parent["id"], "conditions": [{ids[w]: True} for w in wanted]}

    # ---------- 문항 종류 ----------
    def single(self, src, n):
        options, ids, quota = self._choices(src, n)
        q = {"id": _uid(), "text": src["title"], "type": "radio",
             "max_checked_option_cnt": 1, "min_checked_option_cnt": 1 if _required(src) else 0}
        if quota:
            q.update({"canHaveQuotaOptions": True, "canHaveDrawOptions": False})
            self.flags.add("advanced")
        _desc(q, src)
        q["options"] = options
        self._dependency(q, src, n)
        return q, ids

    def multi(self, src, n):
        options, ids, quota = self._choices(src, n)
        req = _required(src)
        mn = src.get("min", 1 if req else 0)
        mx = src.get("max", len(options))
        if mx < mn or mx > len(options):
            raise SpecError(f"{n}번 문항: min/max 가 보기 수와 맞지 않습니다.")
        q = {"id": _uid(), "text": src["title"], "type": "checkbox",
             "max_checked_option_cnt": mx, "min_checked_option_cnt": mn,
             "canHaveQuotaOptions": quota, "canHaveDrawOptions": False}
        if quota:
            self.flags.add("advanced")
        _desc(q, src)
        q["options"] = options
        self._dependency(q, src, n)
        return q, ids

    def _single_input(self, src, n, kind):
        oid, o = _option("", kind, 0)
        q = {"id": _uid(), "text": src["title"], "type": kind,
             "min_checked_option_cnt": 1 if _required(src) else 0,
             "canHaveQuotaOptions": False, "canHaveDrawOptions": False}
        _desc(q, src)
        q["options"] = {oid: o}
        self._dependency(q, src, n)
        return q, {}

    def text(self, src, n):
        return self._single_input(src, n, "text")

    def signature(self, src, n):
        return self._single_input(src, n, "signature")

    @staticmethod
    def _table(src, n):
        rows, cols = src.get("rows") or [], src.get("columns") or []
        if not rows or not cols:
            raise SpecError(f"{n}번 문항: 표 문항은 rows 와 columns 가 모두 있어야 합니다.")
        data = {f"{x}x0": {"val": c} for x, c in enumerate(cols, 1)}
        data.update({f"0x{y}": {"val": r} for y, r in enumerate(rows, 1)})
        return rows, cols, {"data": data, "x": len(cols) + 1, "y": len(rows) + 1}

    def scale_table(self, src, n):
        rows, cols, table = self._table(src, n)
        self.flags.add("advanced")
        q = {"id": _uid(), "text": src["title"], "type": "table-radio",
             "canHaveQuotaOptions": False, "canHaveDrawOptions": False}
        _desc(q, src)
        q.update({"options": {}, "table": table})
        self._dependency(q, src, n)
        hidden = []
        for r in rows:
            opts = {}
            for i, c in enumerate(cols):
                oid, o = _option(c, "number", i)
                opts[oid] = o
            h = {"id": _uid(), "text": r, "type": "radio.hidden",
                 "dependency": {"id": q["id"], "conditions": []},
                 "max_checked_option_cnt": 1}
            # 행마다 min_checked_option_cnt 를 넣어도 학교종이는 필수로 표시하지 않는다(2026-11-30 확인).
            # 그래서 객관식 표는 언제나 선택 응답이다.
            h["options"] = opts
            hidden.append(h)
        return q, {}, hidden

    def text_table(self, src, n):
        _, _, table = self._table(src, n)
        self.flags.add("advanced")
        oid, o = _option("", "text", 0)
        q = {"id": _uid(), "text": src["title"], "type": "table-text",
             "canHaveQuotaOptions": False, "canHaveDrawOptions": False}
        _desc(q, src)
        q.update({"options": {oid: o}, "table": table})
        self._dependency(q, src, n)
        return q, {}

    def quota_table(self, src, n):
        rows, cols, table = self._table(src, n)
        self.flags.add("advanced")
        cell_quota = int(src.get("quota", 1))
        options = {}
        for y, r in enumerate(rows, 1):
            for x, c in enumerate(cols, 1):
                key = f"{x}x{y}"
                options[key] = {"id": key, "text": f"{c} {r}", "type": "number",
                                "priority": (y - 1) * len(cols) + (x - 1),
                                "accept": cell_quota, "disabled": False, "quota": cell_quota}
        q = {"id": _uid(), "text": src["title"], "type": "table-checkbox",
             "max_checked_option_cnt": int(src.get("max", 1)), "canHaveQuotaOptions": True}
        if _required(src):
            q["min_checked_option_cnt"] = 1
        _desc(q, src)
        q.update({"options": options, "table": table})
        self._dependency(q, src, n)
        return q, {}

    def afterschool(self, src, n):
        courses = src.get("courses") or []
        if not courses:
            raise SpecError(f"{n}번 문항: 수강신청 문항에 강좌(courses)가 없습니다.")
        self.flags.update({"advanced", "afterschool"})
        options = {}
        for i, c in enumerate(courses):
            hours = []
            for t in c.get("times", []):
                day = t["day"]
                idx = DAYS[day[0]] if isinstance(day, str) else int(day)
                hours.append({"dayIndex": idx, "start": t["start"], "end": t["end"]})
            quota = int(c.get("quota", 0)) or None
            oid = _uid()
            o = {"id": oid, "text": c["name"], "type": "afterschool", "priority": i,
                 "score": dict(c.get("fees", {})),
                 "accept": quota or 0, "waitlist": int(c.get("waitlist", 0)), "quota": quota,
                 "hours": hours, "tags": list(c.get("grades", []))}
            for g in o["tags"]:
                if g not in self.tags:
                    self.tags.append(g)
            options[oid] = o
        req = _required(src)
        q = {"id": _uid(), "text": src["title"], "type": "afterschool",
             "max_checked_option_cnt": int(src.get("max", len(options))),
             "min_checked_option_cnt": int(src.get("min", 1 if req else 0)),
             "canHaveQuotaOptions": True, "canHaveDrawOptions": False}
        _desc(q, src)
        q["options"] = options
        self._dependency(q, src, n)
        return q, {}

    # ---------- 전체 ----------
    def build(self, app_id=None):
        s = self.spec
        if not s.get("title"):
            raise SpecError("설문 제목(title)이 없습니다.")
        qs = s.get("questions") or []
        if not qs:
            raise SpecError("문항(questions)이 없습니다.")
        for n, src in enumerate(qs, 1):
            kind = src.get("type")
            if kind not in ANSWER_TYPES:
                raise SpecError(f"{n}번 문항: 모르는 type {kind!r}. 가능한 값: {sorted(ANSWER_TYPES)}")
            if not src.get("title"):
                raise SpecError(f"{n}번 문항: title 이 없습니다.")
            if not s.get("keep_numbers"):
                src = dict(src, title=strip_number(src["title"]))
            made = getattr(self, kind)(src, n)
            q, ids = made[0], made[1]
            key = src.get("key", n)
            self._add(q, key, ids)
            if str(n) != str(key):
                self.by_key[str(n)] = self.by_key[str(key)]
            for h in (made[2] if len(made) > 2 else []):
                self._add(h)

        now = int(time.time() * 1000)
        open_default = now
        close_default = int((datetime.now(KST) + timedelta(days=7)).replace(
            hour=18, minute=0, second=0, microsecond=0).timestamp() * 1000)
        order = ["default", "open_at", "advanced", "afterschool"]
        out = {"type": ",".join(f for f in order if f in self.flags),
               "open_at": _ms(s.get("open_at"), open_default),
               "close_at": _ms(s.get("close_at"), close_default),
               "title": s["title"]}
        if s.get("anonymous"):
            out["anonymous"] = True
        out["private"] = bool(s.get("private", True))
        out["timestamp"] = now
        if app_id or s.get("app_id"):
            out["app_id"] = app_id or s["app_id"]
        if s.get("description"):
            out["showDescription"] = True
            out["description"] = s["description"]
        out["questions"] = self.questions
        if self.tags:
            out["afterschool_possible_tags"] = self.tags
        out["priority_list_to_draw"] = []
        if out["close_at"] <= out["open_at"]:
            raise SpecError("마감(close_at)이 시작(open_at)보다 빠릅니다.")
        return out


def build(spec, app_id=None):
    return Builder(spec).build(app_id)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("out")
    ap.add_argument("--app-id", help="학교종이에서 내보낸 내 설문 JSON의 app_id (필요할 때만)")
    a = ap.parse_args(argv)
    with open(a.spec, encoding="utf-8-sig") as f:
        spec = json.load(f)
    try:
        survey = build(spec, a.app_id)
    except SpecError as e:
        print(f"명세 오류: {e}", file=sys.stderr)
        return 1
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(survey, f, ensure_ascii=False, separators=(",", ":"))
    shown = sum(1 for q in survey["questions"].values() if q["type"] != "radio.hidden")
    print(f"완료: {a.out}  (화면 문항 {shown}개, type={survey['type']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
