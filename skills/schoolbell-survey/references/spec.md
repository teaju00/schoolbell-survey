# 설문 명세(spec) 형식

`build_survey.py` 가 읽는 JSON 이다. 사람과 모델이 읽고 쓰기 쉽게 학교종이 JSON 의 id, priority, 표 좌표 같은 세부는 모두 스크립트가 채운다.

## 설문

```json
{
  "title": "2026학년도 2학기 방과후학교 수요 조사",
  "description": "설문 위에 보이는 안내문. 줄바꿈은 \\n",
  "open_at": "2026-12-01 09:00",
  "close_at": "2026-12-08 18:00",
  "anonymous": false,
  "questions": [ ... ]
}
```

| 키 | 필수 | 설명 |
|---|---|---|
| `title` | 예 | 설문 제목 |
| `description` | | 설문 안내문 |
| `open_at`, `close_at` | | 한국 시각 `YYYY-MM-DD HH:MM`. 빼면 지금 ~ 7일 뒤 18:00 |
| `anonymous` | | `true` 면 익명 설문 |
| `private` | | 기본 `true`(학교종이 내보내기의 기본값) |

## 문항 공통 키

| 키 | 설명 |
|---|---|
| `type` | 아래 8가지 중 하나 |
| `title` | 문항 제목(질문) |
| `description` | 문항 설명. 예시, 안내, 문장 틀을 넣는다 |
| `required` | 기본 `true`. 선택 응답이면 `false` |
| `key` | 다른 문항의 `show_if` 가 가리킬 이름. 없으면 문항 번호(1부터)로 가리킨다 |
| `show_if` | 조건부 문항. `{"question": "q1", "options": ["예"]}` 앞 문항에서 이 보기 중 하나라도 고르면 나타난다 |
| `note` | 모델이 남기는 메모. 결과 JSON 에는 들어가지 않는다 |

`show_if` 는 단수 응답(`single`)과 복수 응답(`multi`) 문항만 가리킬 수 있고, 가리키는 문항이 앞에 있어야 한다.

## 문항 종류 8가지

### single: 단수 응답(객관식 하나)
```json
{"type": "single", "title": "희망 분야", "options": ["인문", "사회", "자연"], "other": true}
```
- `other: true` 면 마지막에 '기타' 보기와 직접 입력칸이 붙는다. 이름을 바꾸려면 `"other_label": "직접 입력"`.
- 선착순: 보기를 `{"text": "A반", "quota": 20}` 로 쓰면 보기마다 정원이 생긴다.
- 드롭다운, 선형 배율(1~5점), 별점은 모두 `single` 로 옮긴다.

### multi: 복수 응답
```json
{"type": "multi", "title": "가능한 요일을 모두 고르세요", "options": ["월", "화", "수"], "min": 1, "max": 2}
```
- `min` 기본값: 필수면 1, 선택이면 0. `max` 기본값: 보기 수.

### text: 주관식
```json
{"type": "text", "title": "건의 사항", "required": false, "description": "자유롭게 적어 주세요."}
```
날짜, 시간, 전화번호 같은 입력도 `text` 로 받고 `description` 에 예시를 적는다.

### signature: 서명
```json
{"type": "signature", "title": "보호자 서명"}
```

### scale_table: 객관식 표(만족도 표, 척도 표)
```json
{"type": "scale_table", "title": "급식 만족도",
 "columns": ["매우 만족", "만족", "보통", "불만족"],
 "rows": ["맛", "양", "위생"]}
```
행마다 하나씩 고르는 표. 같은 보기를 쓰는 객관식 문항이 3개 이상 이어지면 이 표로 묶을지 사용자에게 제안한다(원본을 그대로 옮기는 작업이면 묶지 않는다). 필수 설정은 아직 검증 전이라 넣지 않는다(references/hakgyojong-format.md).

### text_table: 주관식 표
```json
{"type": "text_table", "title": "학기별 목표", "columns": ["목표", "실천 방법"], "rows": ["1학기", "2학기"]}
```
휴대폰 화면에서는 칸이 좁으므로 칸이 많으면 주관식 여러 개로 나누는 편이 낫다.

### quota_table: 선착순 표(상담 시간 신청 등)
```json
{"type": "quota_table", "title": "상담 시간 신청", "columns": ["월", "수"], "rows": ["15:00", "16:00"], "quota": 1, "max": 1}
```
칸마다 정원 `quota`, 한 사람이 고를 수 있는 칸 수 `max`.

### afterschool: 방과후 수강신청
```json
{"type": "afterschool", "title": "수강할 강좌를 고르세요", "max": 2,
 "courses": [
   {"name": "로봇 코딩", "grades": ["1학년", "2학년"], "fees": {"수강료": 30000, "재료비": 10000},
    "quota": 20, "waitlist": 0,
    "times": [{"day": "화", "start": "15:30", "end": "17:00"}]}
 ]}
```
`day` 는 "월" 같은 요일 글자나 0~6 숫자(0=일요일로 추정, 검증 전). `grades` 는 수강 가능 학년 태그.

## 예시

`examples/` 폴더의 명세와 결과 JSON 을 본다.
