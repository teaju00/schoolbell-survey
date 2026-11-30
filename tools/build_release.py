#!/usr/bin/env python3
"""Release 에 붙일 zip 세 개를 dist/ 에 만든다.

    python tools/build_release.py

- schoolbell-survey.zip                 : 맨 위에 schoolbell-survey/ 폴더 하나.
                                          ChatGPT 스킬(플러그인 > 스킬 > 추가 > 컴퓨터에서 업로드), Claude 스킬 업로드용.
                                          (OpenAI 문서: zip 안에 최상위 폴더 하나, 그 안에 SKILL.md)
- schoolbell-survey-gemini.zip          : 맨 위에 SKILL.md. Gemini 앱 스킬(맞춤설정 > 스킬 > 만들기 > 업로드),
                                          Gemini CLI 용. (Google 도움말: SKILL.md 가 zip 최상위에 있어야 함,
                                          __pycache__ · .pyc 금지, 파일 100개 · 100MB 이하)
- schoolbell-survey-chatgpt-project.zip : 스킬 메뉴가 없는 ChatGPT 요금제용. 파일을 평평하게 두고
                                          '지침.txt'(프로젝트 지침에 붙여 넣을 글)와 '먼저 읽어 주세요.md' 를 더한다
(2026-12-01 각 도움말 확인)
"""
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "schoolbell-survey")
DIST = os.path.join(ROOT, "dist")
SKIP = {"__pycache__"}

INSTRUCTIONS = """학교종이 설문을 만들거나 다른 설문지·구글 폼·네이버 폼을 학교종이 설문으로 옮겨 달라는 요청을 받으면, 올려 둔 SKILL.md 를 먼저 읽고 그 절차를 따르세요.
파일이 모두 한 곳에 있으니 SKILL.md 의 scripts/, references/ 경로는 파일 이름만 보면 됩니다.
코드를 실행할 수 있으면 build_survey.py 로 JSON 을 만들고 check_survey.py 로 검사한 뒤 파일로 주세요.
코드를 실행할 수 없으면 SKILL.md 의 '코드를 실행할 수 없을 때' 절차대로 hakgyojong-format.md 의 구조에 맞춰 JSON 을 직접 쓰세요.
파일을 주기 전에 문항 목록(번호, 종류, 필수 여부, 조건)을 표로 보여 주세요.
응답 결과나 학생 개인정보는 다루지 않습니다. 사용자에게는 존댓말을 씁니다.
"""

README_WEB = """# 먼저 읽어 주세요

ChatGPT 에 스킬 메뉴(플러그인 > 스킬)가 없을 때 프로젝트로 쓰는 묶음입니다.
스킬 메뉴가 있으면 이 묶음 대신 schoolbell-survey.zip 을 스킬로 올리세요.

1. ChatGPT 왼쪽 메뉴에서 새 프로젝트를 만듭니다.
2. 프로젝트 파일에 이 폴더의 파일을 모두 올립니다.
3. 프로젝트 지침에 '지침.txt' 의 내용을 붙여 넣습니다.
4. 그 프로젝트 안에서 새 대화를 열고 요청합니다.

AI 가 프로그램을 실행하지 못하면 형식 문서대로 JSON 을 직접 씁니다. 그때는 학교종이에 불러온 뒤 문항을 한 번 더 확인합니다.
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
    for old in ("schoolbell-survey-chatgpt.zip", "schoolbell-survey-claude.zip", "schoolbell-survey-web.zip"):
        p = os.path.join(DIST, old)
        if os.path.exists(p):
            os.remove(p)
    made = []
    p = os.path.join(DIST, "schoolbell-survey.zip")
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for full, rel in files():
            z.write(full, "schoolbell-survey/" + rel)
    made.append(p)
    p = os.path.join(DIST, "schoolbell-survey-gemini.zip")
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for full, rel in files():
            z.write(full, rel)
    made.append(p)
    p = os.path.join(DIST, "schoolbell-survey-chatgpt-project.zip")
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for full, rel in files():
            z.write(full, rel.split("/")[-1])   # 웹 파일 업로드는 폴더를 유지하지 않으므로 평평하게
        z.writestr("지침.txt", INSTRUCTIONS)
        z.writestr("먼저 읽어 주세요.md", README_WEB)
    made.append(p)
    for m in made:
        print(m, os.path.getsize(m), "bytes")


if __name__ == "__main__":
    main()
