#!/usr/bin/env python3
"""Release 에 붙일 zip 하나를 dist/ 에 만든다.

    python tools/build_release.py

- schoolbell-survey.zip : 맨 위에 SKILL.md 와 references/, scripts/.
  Gemini 앱 스킬(맞춤설정 > 스킬 > 만들기 > 업로드)에 그대로 올린다.
  Google 도움말: SKILL.md 가 zip 최상위에 있어야 하고, __pycache__ · .pyc 금지, 파일 100개 · 100MB 이하.
  Claude 와 ChatGPT 는 zip 대신 마켓플레이스(teaju00/schoolbell-survey)로 넣는다(2026-12-01 사용자 결정).
"""
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "schoolbell-survey")
DIST = os.path.join(ROOT, "dist")
SKIP = {"__pycache__"}
OLD = ("schoolbell-survey-chatgpt.zip", "schoolbell-survey-claude.zip", "schoolbell-survey-web.zip",
       "schoolbell-survey-gemini.zip", "schoolbell-survey-chatgpt-project.zip")


def files():
    for base, dirs, names in os.walk(SKILL):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for n in names:
            if n.endswith(".pyc"):
                continue
            full = os.path.join(base, n)
            yield full, os.path.relpath(full, SKILL).replace(os.sep, "/")


def main():
    os.makedirs(DIST, exist_ok=True)
    for old in OLD:
        p = os.path.join(DIST, old)
        if os.path.exists(p):
            os.remove(p)
    p = os.path.join(DIST, "schoolbell-survey.zip")
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for full, rel in files():
            z.write(full, rel)
    names = zipfile.ZipFile(p).namelist()
    assert "SKILL.md" in names and len(names) <= 100
    print(p, os.path.getsize(p), "bytes,", len(names), "files")


if __name__ == "__main__":
    main()
