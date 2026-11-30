# 학교종이 설문 JSON 구조

학교종이 설문 편집 화면의 '내보내기'로 받은 실제 파일들을 보고 정리했다. 공식 문서가 아니라 관찰 기록이므로 '검증 상태'를 함께 적는다. 새 사실을 확인하면 이 문서와 `build_survey.py`, `check_survey.py`, `tests/` 를 함께 고친다.

## 설문(맨 위)

| 키 | 값 | 비고 |
|---|---|---|
| `type` | `"default,open_at"` + 필요하면 `,advanced`, `,afterschool` | 내보내기에서는 설문 설정에 따라 붙는다. 이 도구는 표, 선착순, 수강신청 문항이 있으면 `advanced`, 수강신청이 있으면 `afterschool` 을 붙인다 |
| `open_at`, `close_at` | 밀리초 유닉스 시각 | 한국 시각으로 계산 |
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
| radio, checkbox, text 불러오기, 필수, 설명, 기타 입력칸 | 확인(2026-11-30, 19문항 설문 불러오기) |
| 선택 응답 radio(`min_checked_option_cnt: 0`) | 확인 |
| 조건부 문항 구조 | 내보내기에서 확인. 이 도구로 만든 조건부 문항 불러오기는 검증 중 |
| 숨겨진 조건부 문항이 필수일 때 제출 가능 여부 | 검증 중 |
| table-radio, table-text, table-checkbox, signature, afterschool, 선착순 radio 불러오기 | 검증 중(구조는 내보내기에서 확인) |
| table-radio 행 필수(`radio.hidden` 에 `min_checked_option_cnt`) | 검증 중. 확인 전까지 명세 `required_rows` 는 실험용 |
| `dayIndex` 와 요일 대응(0=일요일?) | 검증 중 |
| `app_id` 없이 불러오기 | 검증 중 |

검증 방법: `tests/verify_spec.json` 으로 시험 설문을 만들어 학교종이에 불러오고, 편집 화면과 미리보기를 확인한 뒤 다시 내보내 원본과 비교한다.
