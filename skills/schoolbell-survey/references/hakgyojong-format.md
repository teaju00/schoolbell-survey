# 학교종이 설문 JSON 구조

학교종이 설문 편집 화면의 '내보내기'로 받은 실제 파일들을 보고 정리했다. 공식 문서가 아니라 관찰 기록이므로 '검증 상태'를 함께 적는다. 새 사실을 확인하면 이 문서와 `build_survey.py`, `check_survey.py`, `tests/` 를 함께 고친다.

## 설문(맨 위)

| 키 | 값 | 비고 |
|---|---|---|
| `type` | `"default,open_at"` + 필요하면 `,advanced`, `,afterschool` | 이 도구는 표, 선착순, 수강신청 문항이 있으면 `advanced`, 수강신청이 있으면 `afterschool` 을 붙인다. 불러온 뒤 다시 내보내면 `"default,open_at"` 만 남는다(문항은 그대로 동작) |
| `open_at`, `close_at` | 밀리초 유닉스 시각 | **불러오기 때 무시된다.** 학교종이가 불러온 시각 ~ 7일 뒤 18:00 으로 새로 정한다. 게시 전에 직접 맞춘다 |
| `title` | 문자열 | |
| `description`, `showDescription` | 문자열, `true` | 설문 안내문 |
| `anonymous` | `true` | 익명 설문일 때만 있다 |
| `private` | `true` | 내보내기마다 `true` |
| `timestamp` | 밀리초 | 만든 시각 |
| `app_id`, `uid`, `version`, `id`, `as` | 계정·설문 식별값 | 내보내기에만 있다. 이 도구는 넣지 않는다 |
| `questions` | `{문항 id: 문항}` | 화면 순서는 `priority` 순 |
| `afterschool_possible_tags` | `["1학년", ...]` | 수강신청 학년 태그 목록 |
| `priority_list_to_draw` | `[]` | 항상 빈 목록 |

## 문항

공통: `id`(uuid, 키와 같음), `text`(제목), `type`, `priority`(0부터), `options`(`{보기 id: 보기}`), 선택: `showDescription` + `description`, `dependency`.

| 문항 `type` | 화면 | 보기 `type` | 주요 키 |
|---|---|---|---|
| `radio` | 단수 응답 | `number`, 기타는 `text` | `max_checked_option_cnt: 1`, `min_checked_option_cnt`(1이면 필수) |
| `checkbox` | 복수 응답 | `number`, 기타는 `text` | `min_checked_option_cnt`, `max_checked_option_cnt`, `canHaveQuotaOptions`, `canHaveDrawOptions` |
| `text` | 주관식 | 빈 `text` 보기 1개 | `min_checked_option_cnt`(1이면 필수) |
| `signature` | 서명 | 빈 `signature` 보기 1개 | |
| `table-radio` | 객관식 표 | 보기 없음 | `table`, 행마다 `radio.hidden` 문항이 따로 붙음 |
| `radio.hidden` | (표의 한 행) | 표 열 머리와 같은 `number` 보기 | `dependency: {"id": 표 문항 id, "conditions": []}` |
| `table-text` | 주관식 표 | 빈 `text` 보기 1개 | `table` |
| `table-checkbox` | 선착순 표 | 보기 id 가 `"열x행"`(예 `"2x1"`) | `quota`, `accept`, `disabled: false`, `max_checked_option_cnt` |
| `afterschool` | 방과후 수강신청 | `afterschool` | 보기마다 `score`(세목: 금액), `hours`(`dayIndex`, `start`, `end`), `tags`(학년), `quota`, `accept`, `waitlist` |

- 보기 공통 키: `id`, `text`, `type`, `priority`, `quota`(정원 없으면 `null`).
- 선착순 보기: `canHaveQuotaOptions: true` 이고 보기에 `quota` = `accept` = 정원, `waitlist`.
- 표 `table`: `{"data": {"1x0": {"val": 열 머리}, "0x1": {"val": 행 머리}}, "x": 열 수 + 1, "y": 행 수 + 1}`. 좌표는 `열x행`, 0번 열과 0번 행이 머리.
- 선착순 표의 보기 `text` 는 `"열 머리 행 머리"`, `priority` 는 행 우선 순서.

## 조건부 문항(dependency)

```json
"dependency": {"id": "<앞 문항 id>", "conditions": [{"<보기 id>": true}, {"<보기 id>": true}]}
```
앞 문항에서 나열한 보기 중 하나라도 고르면 이 문항이 나타난다(늘봄 수요 조사 내보내기에서 확인). 표의 숨은 행은 `conditions: []`.

## 검증 상태

| 항목 | 상태 |
|---|---|
| radio, checkbox, text 불러오기, 필수, 설명, 기타 입력칸 | 확인(2026-11-30) |
| 선택 응답 radio, text(`min_checked_option_cnt: 0`) | 확인 |
| 이 도구로 만든 조건부 문항(dependency) 불러오기 | 확인(2026-11-30) |
| signature, table-radio, table-text, table-checkbox, afterschool, 선착순 radio 불러오기 | 확인(2026-11-30, `tests/verify_spec.json`) |
| `app_id` 없이 불러오기 | 확인: 없어도 된다 |
| 문항 번호 | 학교종이가 스스로 붙인다. 조건부 문항은 번호 없이 센다. 제목에 번호를 넣으면 겹친다 |
| table-checkbox(선착순 표) 필수(`min_checked_option_cnt: 1`) | 확인: 필수로 표시된다 |
| table-radio 필수 | 안 된다: 숨은 행에 `min_checked_option_cnt` 를 넣어도 필수 표시가 없다 |
| `dayIndex` | 확인: 0=일, 1=월, 6=토 |
| afterschool `score` | 세목 금액을 더해 총비용으로 보여 준다 |
| afterschool 미리보기 | 교사 계정에는 학년이 없어 "선택지가 없습니다" 가 뜬다(정상) |
| ChatGPT 앱에서 마켓플레이스로 설치한 스킬로 설문 만들기 | 확인(2026-12-01, 사용자 보고) |
| Gemini 앱 zip 업로드, 코드 실행 없이 JSON 직접 쓰기 | 검증 중 |
| 숨겨진 조건부 문항이 필수일 때 | 확인: 숨겨져 있으면 답하지 않아도 제출된다. 조건부 문항을 필수로 둬도 된다 |
| 불러온 뒤 다시 내보내기 | 확인: 문항, 보기, 조건, id 가 글자 그대로 남는다. 바뀌는 것은 맨 위 `type`, `open_at`, `close_at`, 그리고 `afterschool_possible_tags` 가 빠지는 것뿐 |

검증 방법: `tests/verify_spec.json` 으로 시험 설문을 만들어 학교종이에 불러오고, 편집 화면과 미리보기를 확인한 뒤 다시 내보내 원본과 비교한다(2026-11-30 결과: `tests/fixtures/verify_reexport.json`).
