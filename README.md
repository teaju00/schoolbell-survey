# schoolbell-survey: 학교종이 설문 JSON 만들기

학교종이(hiclass) 설문 편집 화면의 **불러오기**에 넣을 JSON 파일을 만드는 AI 스킬입니다. Gemini, ChatGPT, Claude에 스킬로 올려 두고 평소 말투로 부탁하면 됩니다.

- 새 설문 만들기: 원하는 설문을 말로 설명합니다.
- 설문지 옮기기: 한글(hwpx), 워드, PDF, 엑셀로 된 설문지를 그대로 옮깁니다.
- 온라인 설문 옮기기: 구글 폼, 네이버 폼을 학교종이 설문으로 옮깁니다.
- 기존 설문 고치기: 학교종이에서 내보낸 설문 파일을 고쳐 다시 만듭니다.

**처음이면 [사용 가이드(PDF)](docs/schoolbell-survey-guide.pdf)를 먼저 보세요.** 스킬 넣기, 요청하는 법, 학교종이에 불러오는 화면 순서, 불러온 뒤 확인할 것을 담았습니다.

> 학교종이 공식 도구가 아닙니다. 학교종이에서 내보낸 실제 파일과 불러오기 결과(2026-11-30)를 바탕으로 만들었습니다. 확인된 범위는 [형식 문서](skills/schoolbell-survey/references/hakgyojong-format.md)의 '검증 상태'에 있습니다.

## 1. 내 AI에 스킬 넣기

파일은 [Releases](https://github.com/teaju00/schoolbell-survey/releases)에서 받습니다.

| 쓰는 AI | 올리는 곳 | 받을 파일 |
|---|---|---|
| Gemini | 맞춤설정 > 스킬 > 만들기 > 업로드 | `schoolbell-survey-gemini.zip` |
| ChatGPT 앱 | 플러그인 > 마켓플레이스 추가 | 저장소 주소 `teaju00/schoolbell-survey` |
| ChatGPT | 플러그인 > 스킬 > 추가 > 컴퓨터에서 업로드 | `schoolbell-survey.zip` |
| ChatGPT(스킬 메뉴가 없을 때) | 프로젝트 만들기 | `schoolbell-survey-chatgpt-project.zip` |
| Claude | 설정 > 기능 > 스킬 | `schoolbell-survey.zip` |
| Claude Code | 플러그인 설치하기 | 파일 없이 명령어 두 줄 |
| Gemini CLI | 스킬 폴더에 풀기 | `schoolbell-survey-gemini.zip` |

### Gemini에 넣기

1. `schoolbell-survey-gemini.zip` 을 받습니다. 압축은 풀지 않습니다.
2. gemini.google.com 왼쪽 메뉴에서 맞춤설정을 누릅니다. 보이지 않으면 더보기를 먼저 누릅니다.
3. 위쪽의 스킬을 누르고 만들기 > 업로드를 고릅니다.
4. 받은 zip 파일을 고르고 내용을 확인한 뒤 만들기를 누릅니다.
5. 대화창에 / 를 입력해 schoolbell-survey 를 고릅니다. 고르지 않아도 알맞은 요청이면 Gemini가 스스로 씁니다.

스킬은 웹(gemini.google.com)과 Mac 앱에서 올릴 수 있고 만 18세 이상만 쓸 수 있습니다. 학교 계정에서는 메뉴가 보이지 않을 수 있으니 개인 구글 계정으로 씁니다. Gemini 스킬 안의 프로그램은 인터넷에 접속하지 못하므로, 구글 폼을 옮길 때는 폼을 HTML 로 저장한 파일을 올립니다. ([Gemini 도움말](https://support.google.com/gemini/answer/17094296))

### ChatGPT에 넣기

ChatGPT 앱에서는 마켓플레이스로 바로 추가할 수 있습니다. 플러그인 화면에서 마켓플레이스를 추가하고 저장소 주소 `teaju00/schoolbell-survey`(또는 `https://github.com/teaju00/schoolbell-survey`)를 넣은 뒤, 목록에 나온 schoolbell-survey 를 설치합니다. Codex CLI 에서는 `codex plugin marketplace add teaju00/schoolbell-survey` 로 추가합니다. 저장소에는 Codex 형식(`.agents/plugins/marketplace.json`, 루트 `plugin.json`)과 Claude 형식(`.claude-plugin/`) 목록이 함께 있습니다.

zip 파일로 올리려면 아래 순서를 따릅니다.

1. `schoolbell-survey.zip` 을 받습니다. 압축은 풀지 않습니다.
2. 왼쪽 메뉴에서 플러그인을 누르고 스킬 탭을 엽니다.
3. 추가 > 컴퓨터에서 업로드를 고르고 받은 zip 파일을 올립니다.
4. 검사가 끝나면 바로 쓸 수 있습니다. '검토 필요'가 뜨면 안내를 읽고 확인합니다.
5. 대화에서 요청하면 ChatGPT가 알맞을 때 스킬을 씁니다.

OpenAI 도움말에는 스킬을 쓸 수 있는 요금제가 Business, Enterprise, Edu 등으로 적혀 있습니다([ChatGPT 도움말](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)). 스킬 메뉴가 없으면 프로젝트로 씁니다. `schoolbell-survey-chatgpt-project.zip` 을 풀어 프로젝트 파일에 모두 올리고, 프로젝트 지침에 `지침.txt` 의 내용을 붙여 넣습니다. 화면 언어에 따라 메뉴 이름이 영어(Plugins, Skills)로 보일 수 있습니다.

### Claude, Claude Code

- Claude 앱, claude.ai: `schoolbell-survey.zip` 을 **설정 > 기능 > 스킬**에 올립니다. 코드 실행이 켜져 있어야 합니다.
- Claude Code:

  ```
  /plugin marketplace add teaju00/schoolbell-survey
  /plugin install schoolbell-survey@schoolbell-survey
  ```

AI는 프로그램을 실행해 JSON 파일을 만들고 검사합니다. 프로그램을 실행하지 못하는 환경이면 형식 문서대로 JSON을 직접 씁니다. 이때는 학교종이에 불러온 뒤 문항을 한 번 더 확인합니다.

## 2. AI에게 요청하기

평소 말투로 부탁하면 됩니다. 파일이 있으면 함께 첨부하고 온라인 설문은 응답 링크를 붙입니다.

- "학부모 상담 주간 신청 설문을 학교종이용으로 만들어 줘. 월요일과 수요일 15시, 16시, 시간마다 1명."
- "이 가정통신문(hwpx)의 회신 설문을 학교종이 설문으로 옮겨 줘."
- "이 구글 폼을 학교종이로 옮겨 줘." (뒤에 구글 폼 응답 링크를 붙여 넣기)
- "이 학교종이 설문에서 3번 보기에 '기타'를 넣어서 다시 만들어 줘." (내보낸 JSON 첨부)

AI가 문항 목록을 보여 주고 JSON 파일을 만들어 줍니다. 원본과 달라진 점(바꾼 형식, 뺀 문항)도 함께 알려 줍니다.

## 3. 학교종이에 불러오기

**① 글 쓰기 화면에서 '설문 첨부'를 누릅니다**

<img src="docs/guide/img/step1.png" alt="학교종이 글 쓰기 화면 아래쪽의 설문 첨부 단추" width="600">

**② 설문 목록에서 '새 설문 작성'을 누릅니다**

<img src="docs/guide/img/step2.png" alt="설문 목록 화면 왼쪽 위의 새 설문 작성 칸" width="600">

**③ 오른쪽 위 불러오기 단추(위쪽 화살표)를 누르고 받은 JSON 파일을 고릅니다**

<img src="docs/guide/img/step3.png" alt="설문 작성 화면 오른쪽 위의 불러오기 단추" width="600">

**④ 내용을 확인하고 '사용하기'를 누릅니다**

문항이 모두 들어왔는지 훑어본 뒤, 아래 항목을 확인하고 게시합니다.

## 4. 불러온 뒤 꼭 확인할 것

> 개시시간과 마감시간은 다시 맞춰야 합니다. 학교종이는 파일을 불러올 때 기간을 '지금부터 7일 뒤 18:00까지'로 새로 정하므로 파일에 적은 날짜는 쓰이지 않습니다.

- 대상과 익명 설문: 누구에게 보낼지, 익명으로 받을지 화면에서 고릅니다.
- 문항 번호: 학교종이가 번호를 스스로 붙입니다. 조건에 따라 나타나는 문항은 번호 없이 세므로, 번호가 원본과 달라지기도 합니다.
- 객관식 표: 표 형식 문항은 필수 응답으로 정할 수 없습니다. 꼭 답을 받아야 하면 AI에게 "표 대신 문항을 하나씩 나눠 줘"라고 요청합니다.
- 조건부 문항: 앞 답에 따라 숨겨진 문항은 필수여도 답하지 않고 제출할 수 있습니다. 정상 동작입니다.
- 방과후 수강신청: 학생 학년에 맞는 강좌만 보입니다. 교사 계정으로 미리보기를 하면 "선택지가 없습니다"가 뜨기도 합니다(정상).

## 5. 만들 수 있는 문항

| 학교종이 문항 | 쓰는 곳 |
|---|---|
| 단수 응답 | 하나만 고르기, 드롭다운, 1~5점 척도, '기타' 직접 입력 |
| 복수 응답 | 해당하는 것 모두 고르기, "2개까지" |
| 주관식 | 짧은 답, 긴 답, 날짜·시간·전화번호 |
| 서명 | 보호자 서명, 학생 서명 |
| 객관식 표 | 만족도 표처럼 여러 줄에 같은 보기 |
| 주관식 표 | 줄과 칸마다 짧게 적기 |
| 선착순 보기 | 보기마다 정원이 있는 신청 |
| 선착순 표 | 상담 시간, 면담 시간 신청 |
| 방과후 수강신청 | 강좌별 학년, 요일·시간, 정원, 비용 |
| 조건부 문항 | "예"를 고른 학생에게만 다음 문항 보이기 |

## 6. 원본별 도움말

- 한글 파일: hwpx 만 읽습니다. 옛 형식(hwp)은 한글에서 '다른 이름으로 저장 > hwpx' 로 저장해 주세요.
- 가정통신문: 인사말과 안내는 설문 안내문으로, 회신란만 문항으로 옮깁니다. '학년 반 번호 이름' 칸은 학교종이가 응답자를 알려 주므로 뺍니다.
- 구글 폼: 응답 화면 링크(viewform)를 주세요. 학교 계정으로만 열리는 폼은 브라우저에서 HTML 로 저장한 파일을 주면 됩니다.
- 네이버 폼: AI가 화면이나 PDF 로 저장한 파일을 읽어 옮깁니다. 응답 화면을 PDF 로 인쇄해 주면 가장 확실합니다.
- 학교종이에 없는 형식: 파일 업로드, 체크박스 표는 학교종이 설문에 없습니다. AI가 가장 가까운 형식으로 바꾸고 알려 줍니다.

## 7. 개인정보

이 도구는 설문 양식만 다룹니다. 응답 결과, 학생 명단, 연락처가 든 파일은 AI에게 주지 마세요. 원본에 응답이 섞여 있으면 AI가 그 부분을 빼고 알려 줍니다. 스크립트는 구글 폼 링크를 열 때 말고는 인터넷에 접속하지 않습니다.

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

## 개발

```
python -X utf8 -m unittest discover -s tests -v
python tools/build_release.py     # Release zip 세 개
python tools/build_guide.py       # docs/guide/guide.html(kami 서식) -> 사용 가이드 PDF
```

학교종이 형식에 대해 새로 확인한 사실은 이슈로 알려 주세요. 특히 '검증 상태' 표의 남은 항목을 확인해 주시면 큰 도움이 됩니다.

## 라이선스

MIT
