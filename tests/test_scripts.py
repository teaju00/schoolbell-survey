"""schoolbell-survey 스크립트 회귀 시험.

실행: python -X utf8 -m unittest discover -s tests -v   (저장소 맨 위에서)
"""
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "schoolbell-survey", "scripts")
sys.path.insert(0, SCRIPTS)

import build_survey  # noqa: E402
import check_survey  # noqa: E402
import extract_text  # noqa: E402
import google_form  # noqa: E402
import survey_to_spec  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures")


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def shape(survey):
    """id 를 뺀 비교용 모양: (type, 제목, 보기 글자들, 필수) 목록."""
    out = []
    for q in sorted(survey["questions"].values(), key=lambda q: q["priority"]):
        opts = [o["text"] for o in sorted(q["options"].values(), key=lambda o: o["priority"])]
        out.append((q["type"], q["text"], tuple(opts), q.get("min_checked_option_cnt", 0) > 0,
                    json.dumps(q.get("table"), ensure_ascii=False, sort_keys=True)))
    return out


class BuildTest(unittest.TestCase):
    def test_verify_spec_builds_and_passes_check(self):
        s = build_survey.build(load(os.path.join(ROOT, "tests", "verify_spec.json")))
        err, _ = check_survey.check(s)
        self.assertEqual(err, [])
        self.assertEqual(s["type"], "default,open_at,advanced,afterschool")
        self.assertNotIn("app_id", s)
        types = [q["type"] for q in s["questions"].values()]
        for t in ("radio", "checkbox", "text", "signature", "table-radio", "radio.hidden",
                  "table-text", "table-checkbox", "afterschool"):
            self.assertIn(t, types)

    def test_examples_build(self):
        ex = os.path.join(ROOT, "examples")
        for name in os.listdir(ex):
            if name.endswith(".spec.json"):
                s = build_survey.build(load(os.path.join(ex, name)))
                self.assertEqual(check_survey.check(s)[0], [], name)

    def test_dependency_points_to_option_ids(self):
        s = build_survey.build({"title": "t", "questions": [
            {"key": "a", "type": "single", "title": "A", "options": ["예", "아니오"]},
            {"type": "text", "title": "B", "show_if": {"question": "a", "options": ["예"]}}]})
        qs = sorted(s["questions"].values(), key=lambda q: q["priority"])
        yes = next(k for k, o in qs[0]["options"].items() if o["text"] == "예")
        self.assertEqual(qs[1]["dependency"], {"id": qs[0]["id"], "conditions": [{yes: True}]})

    def test_show_if_by_number(self):
        s = build_survey.build({"title": "t", "questions": [
            {"type": "single", "title": "A", "options": ["예", "아니오"]},
            {"type": "text", "title": "B", "show_if": {"question": 1, "options": ["아니오"]}}]})
        self.assertEqual(check_survey.check(s)[0], [])

    def test_spec_errors(self):
        bad = [
            {"title": "t", "questions": []},
            {"title": "t", "questions": [{"type": "single", "title": "A", "options": []}]},
            {"title": "t", "questions": [{"type": "nope", "title": "A"}]},
            {"title": "t", "questions": [{"type": "multi", "title": "A", "options": ["x"], "max": 3}]},
            {"title": "t", "questions": [{"type": "text", "title": "B", "show_if": {"question": "zz", "options": ["예"]}}]},
            {"title": "t", "open_at": "2026-12-02 09:00", "close_at": "2026-12-01 09:00",
             "questions": [{"type": "text", "title": "A"}]},
        ]
        for spec in bad:
            with self.assertRaises(build_survey.SpecError):
                build_survey.build(spec)

    def test_quota_table_layout(self):
        s = build_survey.build({"title": "t", "questions": [
            {"type": "quota_table", "title": "상담", "columns": ["월", "수"], "rows": ["1교시", "2교시"], "quota": 2}]})
        q = next(iter(s["questions"].values()))
        self.assertEqual(sorted(q["options"]), ["1x1", "1x2", "2x1", "2x2"])
        self.assertEqual(q["options"]["2x1"]["text"], "수 1교시")
        self.assertEqual(q["options"]["1x2"]["priority"], 2)
        self.assertEqual(q["table"]["x"], 3)

    def test_leading_numbers_removed(self):
        spec = {"title": "t", "questions": [
            {"type": "text", "title": t} for t in ("1. 이름", "2) 학년", "① 반", "(4) 번호", "Q5. 메모", "2026학년도 계획")]}
        titles = [q["text"] for q in sorted(build_survey.build(spec)["questions"].values(), key=lambda q: q["priority"])]
        self.assertEqual(titles, ["이름", "학년", "반", "번호", "메모", "2026학년도 계획"])
        spec["keep_numbers"] = True
        kept = [q["text"] for q in sorted(build_survey.build(spec)["questions"].values(), key=lambda q: q["priority"])]
        self.assertEqual(kept[0], "1. 이름")

    def test_weekday_letters(self):
        s = build_survey.build({"title": "t", "questions": [{"type": "afterschool", "title": "강좌", "courses": [
            {"name": "A", "times": [{"day": "일", "start": "09:00", "end": "10:00"},
                                    {"day": "월요일", "start": "09:00", "end": "10:00"},
                                    {"day": "토", "start": "09:00", "end": "10:00"}]}]}]})
        o = next(iter(next(iter(s["questions"].values()))["options"].values()))
        self.assertEqual([h["dayIndex"] for h in o["hours"]], [0, 1, 6])   # 학교종이 화면: 일, 월, 토

    def test_kst_time(self):
        s = build_survey.build({"title": "t", "open_at": "2026-11-30 16:32", "close_at": "2026-12-07 18:00",
                                "questions": [{"type": "text", "title": "A"}]})
        self.assertEqual(s["open_at"], 1796023920000)   # 학교종이 내보내기 값과 같음
        self.assertEqual(s["close_at"], 1796634000000)


class ExportFixtureTest(unittest.TestCase):
    """학교종이에서 실제로 내보낸 파일(모든 문항 형식)."""

    def setUp(self):
        self.export = load(os.path.join(FIX, "hakgyojong_all_types_export.json"))

    def test_real_export_passes_check(self):
        self.assertEqual(check_survey.check(self.export)[0], [])

    def test_roundtrip_keeps_shape(self):
        spec = survey_to_spec.to_spec(self.export)
        rebuilt = build_survey.build(spec)
        self.assertEqual(check_survey.check(rebuilt)[0], [])
        a, b = shape(self.export), shape(rebuilt)
        self.assertEqual([x[0] for x in a], [x[0] for x in b])
        self.assertEqual([x[1] for x in a], [x[1] for x in b])
        self.assertEqual([x[2] for x in a], [x[2] for x in b])
        self.assertEqual([x[4] for x in a], [x[4] for x in b])


class ReexportTest(unittest.TestCase):
    """verify_spec.json 으로 만든 설문을 학교종이에 불러온 뒤 다시 내보낸 파일(2026-11-30)."""

    def test_reexport_matches_build_shape(self):
        reexport = load(os.path.join(FIX, "verify_reexport.json"))
        self.assertEqual(check_survey.check(reexport)[0], [])
        spec = load(os.path.join(ROOT, "tests", "verify_spec.json"))
        spec["keep_numbers"] = True          # 시험 설문은 번호 붙은 제목으로 불러왔다
        built = build_survey.build(spec)
        a, b = shape(built), shape(reexport)
        self.assertEqual([x[:3] + x[4:] for x in a], [x[:3] + x[4:] for x in b])


class GoogleFormTest(unittest.TestCase):
    def test_convert_synthetic(self):
        with open(os.path.join(FIX, "google_form_sample.html"), encoding="utf-8") as f:
            html = f.read()
        spec, notes = google_form.convert(google_form.load_data(html))
        self.assertEqual(spec["title"], "시험 폼")
        kinds = [q["type"] for q in spec["questions"]]
        self.assertEqual(kinds, ["text", "single", "multi", "single", "scale_table", "text"])
        self.assertTrue(spec["questions"][1]["other"])
        self.assertTrue(spec["questions"][1]["title"].startswith("[둘째 섹션] "))
        self.assertTrue(any("날짜" in n for n in notes))
        self.assertEqual(check_survey.check(build_survey.build(spec))[0], [])


class ExtractTest(unittest.TestCase):
    def _zip(self, files):
        fd, p = tempfile.mkstemp(suffix=".zip")
        os.close(fd)
        with zipfile.ZipFile(p, "w") as z:
            for n, d in files.items():
                z.writestr(n, d)
        return p

    def test_hwpx_table_rows(self):
        hp = 'xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph" xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section"'
        sec = (f'<hs:sec {hp}><hp:p><hp:run><hp:t>1. 참여하나요?</hp:t></hp:run></hp:p>'
               '<hp:p><hp:run><hp:tbl><hp:tr><hp:tc><hp:subList><hp:p><hp:run><hp:t>예</hp:t></hp:run></hp:p></hp:subList></hp:tc>'
               '<hp:tc><hp:subList><hp:p><hp:run><hp:t>아니오</hp:t></hp:run></hp:p></hp:subList></hp:tc></hp:tr></hp:tbl></hp:run></hp:p></hs:sec>')
        p = self._zip({"Contents/section0.xml": sec})
        try:
            text = extract_text.hwpx(p)
        finally:
            os.remove(p)
        self.assertIn("1. 참여하나요?", text)
        self.assertIn("예 | 아니오", text)

    def test_xlsx_rows(self):
        ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
        p = self._zip({
            "xl/workbook.xml": f'<workbook {ns}><sheets><sheet name="설문" sheetId="1" r:id="rId1"/></sheets></workbook>',
            "xl/_rels/workbook.xml.rels": '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                          '<Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>',
            "xl/sharedStrings.xml": f'<sst {ns}><si><t>문항</t></si><si><t>보기1</t></si><si><t>좋아하는 과목</t></si></sst>',
            "xl/worksheets/sheet1.xml": f'<worksheet {ns}><sheetData>'
                                        '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
                                        '<row r="2"><c r="A2" t="s"><v>2</v></c><c r="C2"><v>3</v></c></row>'
                                        '</sheetData></worksheet>'})
        try:
            text = extract_text.xlsx(p)
        finally:
            os.remove(p)
        self.assertIn("문항 | 보기1", text)
        self.assertIn("좋아하는 과목 |  | 3", text)


class CliTest(unittest.TestCase):
    def test_build_cli_with_app_id(self):
        out = os.path.join(tempfile.mkdtemp(), "s.json")
        with redirect_stdout(io.StringIO()):
            rc = build_survey.main([os.path.join(ROOT, "examples", "afterschool-demand.spec.json"), out,
                                    "--app-id=-TESTAPPID"])
        self.assertEqual(rc, 0)
        self.assertEqual(load(out)["app_id"], "-TESTAPPID")


if __name__ == "__main__":
    unittest.main()
