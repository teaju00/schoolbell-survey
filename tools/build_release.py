#!/usr/bin/env python3
"""Release 에 붙일 zip 세 개를 dist/ 에 만든다.

    python tools/build_release.py

- schoolbell-survey-claude.zip : 맨 위에 schoolbell-survey/ 폴더(claude.ai 스킬 업로드용)
- schoolbell-survey-gemini.zip : 맨 위에 SKILL.md(Gemini CLI 등 스킬 폴더에 바로 풀기)
- schoolbell-survey-chatgpt.zip: 지침 md + 스크립트 + '먼저 읽어 주세요.md'(ChatGPT 프로젝트·GPT 파일 업로드용)
"""
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "schoolbell-survey")
DIST = os.path.join(ROOT, "dist")
SKIP = {"__pycache__"}

CHATGPT_README = """# 먼저 읽어 주세요

이 파일들은 학교종이 설문 불러오기용 JSON 을 만드는 지침과 스크립트입니다.

1. ChatGPT 프로젝트(또는 GPT 만들기)의 '파일'에 이 zip 의 파일을 모두 올립니다.
2. 지침(Instructions)에 다음 한 줄을 넣습니다.
   "학교종이 설문 요청을 받으면 SKILL.md 를 먼저 읽고 그 절차대로 하세요. 스크립트는 코드 실행 도구로 실행하세요.
    파일이 모두 한 폴더에 있으니 SKILL.md 의 scripts/, references/ 경로는 파일 이름만 보면 됩니다."
3. 대화에서 "이 설문지를 학교종이 설문으로 옮겨 줘" 처럼 요청하고 설문 파일이나 구글 폼 링크를 줍니다.

코드 실행 도구가 꺼져 있으면 JSON 을 만들 수 없습니다. 구글 폼 링크 읽기는 ChatGPT 의 인터넷 접근 설정에 따라 안 될 수 있으니,
그때는 폼을 HTML 로 저장해 올립니다.
"""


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
    made = []
    p = os.path.join(DIST, "schoolbell-survey-claude.zip")
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for full, rel in files():
            z.write(full, "schoolbell-survey/" + rel)
    made.append(p)
    p = os.path.join(DIST, "schoolbell-survey-gemini.zip")
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for full, rel in files():
            z.write(full, rel)
    made.append(p)
    p = os.path.join(DIST, "schoolbell-survey-chatgpt.zip")
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for full, rel in files():
            z.write(full, rel.split("/")[-1])   # ChatGPT 파일 업로드는 폴더를 유지하지 않으므로 평평하게
        z.writestr("먼저 읽어 주세요.md", CHATGPT_README)
    made.append(p)
    for m in made:
        print(m, os.path.getsize(m), "bytes")


if __name__ == "__main__":
    main()
