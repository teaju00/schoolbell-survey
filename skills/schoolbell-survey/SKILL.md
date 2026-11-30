---
name: schoolbell-survey
description: 학교종이(hiclass) 설문 '불러오기'용 JSON 파일을 만드는 스킬. 새 설문을 말로 설계하거나, 한글(hwpx)·워드(docx)·PDF·엑셀(xlsx) 설문지, 구글 폼, 네이버 폼, 기존 학교종이 설문 JSON 을 학교종이 설문으로 그대로 옮긴다. 사용자가 "학교종이 설문 만들어줘", "학교종이 json", "이 설문지 학교종이로 옮겨줘", "구글 폼을 학교종이로", "네이버 폼 학교종이로", "가정통신문 설문 학교종이에 올리게" 등을 요청하면 실행한다.
---

# 학교종이 설문 JSON 만들기

학교종이 설문 편집 화면의 '불러오기'에 넣을 JSON 파일을 만든다. 모델은 설문 내용을 **명세(spec)** 로 정리하는 데만 집중하고, JSON 조립과 검사는 스크립트가 한다. 학교종이 JSON 을 손으로 쓰지 않는다.

```
원본(말, hwpx, docx, pdf, xlsx, 구글 폼, 네이버 폼, 학교종이 JSON)
  -> [글자 뽑기 또는 자동 변환]  scripts/extract_text.py, scripts/google_form.py, scripts/survey_to_spec.py
  -> 명세.json  (모델이 작성 또는 다듬기, 형식: references/spec.md)
  -> scripts/build_survey.py   -> 학교종이 설문.json
  -> scripts/check_survey.py   (검사, 문항 목록 출력)
```

스크립트 경로는 이 SKILL.md 가 있는 폴더 기준이다. 모두 표준 라이브러리만 쓴다(PDF 글자 추출만 pypdf 또는 PyMuPDF 가 있으면 쓴다). Windows 에서는 `python -X utf8` 로 실행한다.

## 절차

1. **원본 확인**
   - 말로 설계: 대상(학생, 학부모, 교직원), 목적, 문항 수, 필수 여부, 익명 여부, 기간을 묻지 말고 요청에서 읽는다. 정말 빠진 것만 한 번에 묻는다.
   - 파일: `python -X utf8 scripts/extract_text.py 원본파일 -o 원본.txt` 로 글자를 뽑아 읽는다. hwp(옛 형식)는 hwpx 로 다시 저장해 달라고 한다. PDF 는 추출이 안 되면 직접 읽는다.
   - 구글 폼: `python -X utf8 scripts/google_form.py "<응답 링크>" 명세.json`. 출력의 '확인' 줄을 사용자에게 알린다.
   - 네이버 폼, 그 밖의 웹 설문: references/sources.md 의 해당 절을 따른다.
   - 기존 학교종이 JSON 고치기: `python -X utf8 scripts/survey_to_spec.py 설문.json 명세.json`.
2. **명세 작성**: references/spec.md 의 형식대로 쓴다. 원본을 옮길 때는 references/sources.md 의 '옮기기 원칙'을 지킨다(문구를 바꾸지 않는다, 학교종이에 없는 형식은 가장 가까운 형식으로 바꾸고 알린다).
3. **조립**: `python -X utf8 scripts/build_survey.py 명세.json "결과.json"`. 명세 오류가 나오면 명세를 고쳐 다시 실행한다.
4. **검사**: `python -X utf8 scripts/check_survey.py "결과.json"`. 오류 0 이어야 넘긴다. 출력된 문항 목록으로 원본과 문항 수, 순서, 보기, 필수 여부를 대조한다.
5. **전달**: 결과 파일 경로와 함께 아래를 짧게 알린다.
   - 문항 수(화면에 보이는 수), 필수 문항 수, 조건부 문항
   - 원본과 달라진 점(형식 변환, 빠진 안내문 등)
   - 학교종이에서 할 일: 설문 만들기 > 불러오기 > 이 파일 선택, 그다음 대상, 시작·마감 시각, 익명 여부를 확인하고 게시

## 지킬 것

- **응답 데이터는 다루지 않는다.** 설문 '양식'만 옮긴다. 원본에 학생 이름, 연락처 같은 개인정보가 적힌 응답이 섞여 있으면 그 부분은 빼고 사용자에게 알린다.
- 원본 문구는 글자 그대로 옮긴다. 맞춤법이 틀려도 고치지 말고, 고칠 곳은 따로 알려 준다.
- 문항 번호는 학교종이가 붙인다(조건부 문항은 번호 없이). 제목에 번호를 쓰지 않는다. 원본 번호는 `build_survey.py` 가 떼어 낸다.
- 객관식 표(`scale_table`)는 필수 응답이 되지 않는다. 꼭 받아야 하는 척도는 행마다 `single` 로 만든다.
- 학교종이에 섹션(페이지) 개념이 없으므로 섹션 제목은 문항 제목 앞에 `[섹션 제목]` 으로 붙인다.
- 원본의 안내문(문항이 아닌 글)은 설문 설명(`description`)이나 가장 가까운 문항의 설명으로 옮긴다.
- 결과 파일 이름은 설문 제목으로 짓는다. 저장 위치는 원본 파일 옆, 원본이 웹이면 사용자의 다운로드 폴더.
- `app_id` 는 넣지 않는다. 사용자가 불러오기에 실패했다고 하면 자기 학교종이에서 내보낸 설문 JSON 의 `app_id` 를 받아 `--app-id=값` 으로 다시 만든다.

## 참고 문서

- references/spec.md: 명세 형식(문항 종류 8가지, 조건부 문항, 선착순, 수강신청)
- references/hakgyojong-format.md: 학교종이 JSON 구조와 검증 상태
- references/sources.md: 원본별 옮기는 방법과 형식 대응표(구글 폼, 네이버 폼, hwpx, pdf, xlsx)
