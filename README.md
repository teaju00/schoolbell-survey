# schoolbell-survey: 학교종이 설문 JSON 만들기

학교종이(hiclass) 설문 편집 화면의 **불러오기**에 넣을 JSON 파일을 만드는 AI 스킬입니다.

- 말로 설명한 설문을 학교종이 설문으로 만듭니다.
- 한글(hwpx), 워드(docx), PDF, 엑셀(xlsx) 설문지를 그대로 옮깁니다.
- 구글 폼, 네이버 폼을 학교종이 설문으로 옮깁니다.
- 이미 있는 학교종이 설문(내보낸 JSON)을 고쳐 다시 만듭니다.

학교종이 문항 형식 9가지(단수 응답, 복수 응답, 주관식, 서명, 객관식 표, 주관식 표, 선착순 표, 선착순 보기, 방과후 수강신청)와 조건부 문항을 다룹니다.

> 학교종이 공식 도구가 아닙니다. 학교종이에서 내보낸 실제 파일을 보고 형식을 정리했습니다. 확인된 범위는 [형식 문서](skills/schoolbell-survey/references/hakgyojong-format.md)의 '검증 상태'에 적어 두었습니다.

**처음이면 [사용 가이드(PDF, 4쪽)](docs/schoolbell-survey-guide.pdf)를 먼저 보세요.** 설치, 요청하는 법, 학교종이에 불러오는 화면 순서, 불러온 뒤 확인할 것을 담았습니다.

## 설치

### Claude Code (터미널, VS Code)

```
/plugin marketplace add teaju00/schoolbell-survey
/plugin install schoolbell-survey@schoolbell-survey
```

### Claude 앱, claude.ai

[Releases](https://github.com/teaju00/schoolbell-survey/releases)에서 `schoolbell-survey-claude.zip` 을 받아 **설정 > 기능 > 스킬**에서 올립니다. 코드 실행이 켜져 있어야 합니다.

### Gemini CLI, 그 밖의 스킬 지원 도구

`schoolbell-survey-gemini.zip` 을 받아 스킬 폴더(예: `~/.gemini/skills/schoolbell-survey/`)에 풉니다.

### ChatGPT

`schoolbell-survey-chatgpt.zip` 을 풀어 프로젝트 파일로 올리고, 안의 `먼저 읽어 주세요.md` 를 따릅니다.

## 쓰는 법

AI 에게 이렇게 말하면 됩니다.

- "학부모 상담 주간 신청 설문을 학교종이용으로 만들어 줘. 월·수 15시, 16시, 시간마다 1명."
- "이 가정통신문(hwpx) 회신 설문을 학교종이 설문으로 옮겨 줘."
- "이 구글 폼을 학교종이로 옮겨 줘: https://docs.google.com/forms/d/e/.../viewform"

결과 JSON 을 학교종이에서 **설문 만들기 > 불러오기**로 넣고, 대상과 익명 여부를 확인한 뒤 게시합니다. 시작·마감 시각은 불러올 때 학교종이가 '지금 ~ 7일 뒤 18:00' 으로 새로 정하므로 꼭 직접 맞춰 주세요.

## 스크립트만 쓰기

AI 없이도 쓸 수 있습니다. Python 3.9 이상, 표준 라이브러리만 씁니다.

```
cd skills/schoolbell-survey
python scripts/build_survey.py ../../examples/afterschool-demand.spec.json 결과.json   # 명세 -> 학교종이 JSON
python scripts/check_survey.py 결과.json                                               # 검사
python scripts/google_form.py "<구글 폼 링크>" 명세.json                                # 구글 폼 -> 명세
python scripts/extract_text.py 설문지.hwpx                                              # 설문지 글자 뽑기
python scripts/survey_to_spec.py 내보낸설문.json 명세.json                               # 학교종이 JSON -> 명세
```

명세 형식은 [spec.md](skills/schoolbell-survey/references/spec.md)를 봅니다. Windows 에서 한글이 깨지면 `python -X utf8 ...` 로 실행합니다.

## 개인정보

이 도구는 설문 **양식**만 다룹니다. 응답 결과나 학생 개인정보를 넣지 마세요. 스크립트는 구글 폼 링크를 열 때 말고는 인터넷에 접속하지 않습니다.

## 개발

```
python -X utf8 -m unittest discover -s tests -v
python tools/build_release.py
```

학교종이 형식에 대해 새로 확인한 사실은 이슈로 알려 주세요. 특히 '검증 상태' 표의 남은 항목을 확인해 주시면 큰 도움이 됩니다.

## 라이선스

MIT
