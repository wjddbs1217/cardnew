---
name: cardnew
description: 주제 하나로 검증된 카드뉴스 8장(1080×1080 PNG)을 자동 제작한다. card-researcher로 자료조사, 핵심 메시지 선정, 8장 문구 작성, card-factchecker로 사실 검증과 재검증, HTML·CSS 디자인, Playwright PNG 렌더링, 글자 잘림·이미지 누락 검사까지 순서대로 진행하고 주문별 폴더에 저장한다. "/cardnew 주제" 형식으로 실행한다.
argument-hint: <주제>
disable-model-invocation: true
---

# 카드뉴스 자동 제작: $ARGUMENTS

주제 **"$ARGUMENTS"**로 카드뉴스 8장을 만든다. 아래 단계를 순서대로 진행하고, 단계를 건너뛰지 않는다.

주제가 비어 있으면 작업을 시작하지 말고 `/cardnew <주제>` 형식으로 다시 실행하라고 안내한다.

## 절대 규칙

1. **검증되지 않은 내용을 사실로 표시하지 않는다.** 최종 카드에 들어가는 모든 사실·수치는 card-factchecker의 "✅ 통과" 판정을 받아야 한다. "수정 필요"나 "검증 불가" 항목은 고쳐서 다시 검증하거나, 카드에서 삭제하거나, 사실 주장이 아닌 문장으로 바꾼다. "~라는 주장도 있다"처럼 미확인 정보를 돌려 쓰지 않는다.
2. **이전 결과를 덮어쓰지 않는다.** 모든 파일은 이번 주문의 폴더 안에만 저장한다. 같은 이름의 폴더가 이미 있으면 뒤에 `-2`, `-3`을 붙여 새로 만든다.
3. **내 지식으로 사실을 보태지 않는다.** 문구에 쓰는 사실은 research.md에 출처와 함께 있는 내용뿐이다.
4. 서브 에이전트는 이 대화(메인 세션)에서 Agent 도구로 호출한다.

## 0단계. 주문 폴더 만들기

- 폴더 경로: `output/<YYYYMMDD-HHMMSS>-<주제 슬러그>/` (프로젝트 루트 기준)
  - 시각은 실행 시점의 현지 시각, 슬러그는 주제를 공백→`-`로 바꾸고 파일명에 못 쓰는 문자(`\/:*?"<>|`)를 뺀 30자 이내 문자열
- 하위 폴더: `images/`, `design/`, `drafts/`
- 이 경로를 이후 모든 단계에서 `ORDER`라고 부른다. 모든 경로는 절대 경로로 서브 에이전트에 넘긴다.

최종 폴더 구성:
```
ORDER/
├── research.md          # 1단계 자료조사
├── message.md           # 2단계 핵심 메시지
├── drafts/cards-v1.md   # 3단계 초안 (수정할 때마다 v2, v3…)
├── drafts/factcheck-1.md  # 4~5단계 검증 회차별 결과
├── cards.md             # 최종 검증 통과 문구
├── factcheck.md         # 최종 검증 결과 (마지막 회차 사본)
├── sources.md           # 카드에 쓰인 출처 목록
├── design/cards.html, design/style.css
├── images/card-01.png … card-08.png
├── render-report.json   # 7단계 렌더링 검사 결과
└── README.md            # 주문 요약
```

## 1단계. 자료조사 (card-researcher)

Agent 도구로 `card-researcher`를 호출한다. 프롬프트에 다음을 넣는다.
- 주제: "$ARGUMENTS"
- 저장 경로: `ORDER/research.md` (절대 경로)
- 카드뉴스 8장 분량에 쓸 핵심 사실, 통계, 논문을 조사하라는 요청

완료 후 research.md를 읽는다. 출처가 확인된 핵심 사실이 5개 미만이면 부족한 하위 질문을 지정해 card-researcher를 한 번 더 호출한다(같은 파일에 보강). 그래도 부족하면 작업을 멈추고 사용자에게 자료가 부족하다고 알린다.

## 2단계. 핵심 메시지 1개 선정

research.md의 확인된 사실만 근거로 카드뉴스 전체를 관통하는 **핵심 메시지 1개**를 정한다.
- 한 문장, 40자 이내
- 이를 뒷받침하는 research.md 항목 번호와 출처 번호를 함께 적는다
- 후보 2~3개와 선정 이유도 짧게 적는다

`ORDER/message.md`에 저장한다.

## 3단계. 8장 문구 작성

`ORDER/drafts/cards-v1.md`에 아래 형식으로 작성한다.

| 장 | 역할 |
|---|---|
| 1 | 표지: 제목 + 부제 (핵심 메시지를 끌어내는 질문이나 수치) |
| 2 | 문제 제기 / 현황 |
| 3~6 | 근거: 장당 핵심 사실 또는 통계 1개 |
| 7 | 정리: 핵심 메시지 |
| 8 | 출처 카드: 주요 출처 기관명·자료명·연도 |

카드마다 다음 항목을 쓴다.
```markdown
## 카드 N
- 제목: (20자 이내)
- 본문: (80자 이내, 최대 3문장)
- 강조 수치: (있으면, 단위·기준 시점 포함)
- 출처 표기: (카드 하단에 들어갈 짧은 출처, 예: "통계청, 2025")
- 근거: research.md 항목 번호 / 출처 번호
```

작성 규칙:
- 사실·수치에는 모두 근거를 단다. 근거가 없는 문장은 의견·감성 문구로 분명히 쓰거나 뺀다.
- 수치는 research.md의 표기(단위, 기준 시점, 대상) 그대로 쓴다. 반올림 등으로 바꿨다면 근거란에 밝힌다.
- 글자 수 제한을 지킨다. 디자인 단계에서 잘림을 막기 위해서다.

## 4단계. 사실관계 검증 (card-factchecker)

Agent 도구로 `card-factchecker`를 호출한다. 프롬프트에 다음을 넣는다.
- 검증할 원고: `ORDER/drafts/cards-vN.md` (절대 경로)
- 원본 자료: `ORDER/research.md`
- 저장 경로: `ORDER/drafts/factcheck-N.md` (N = 검증 회차)
- 카드 8장의 모든 사실 주장을 검증하라는 요청

## 5단계. 수정과 재검증

factcheck-N.md를 읽고 판정에 따라 처리한다.
- **✏️ 수정 필요**: factchecker의 근거 인용과 수정 제안을 바탕으로 문구를 고친다. 새로운 사실을 쓰려면 research.md에 있어야 하며, 없으면 card-researcher로 보강하거나 그 문장을 뺀다.
- **❓ 검증 불가**: 해당 문장을 삭제하거나 사실 주장이 아닌 표현으로 바꾼다. 카드의 빈자리는 이미 통과한 사실로 채운다.

고친 원고를 `drafts/cards-v(N+1).md`로 새로 저장하고 4단계를 다시 실행한다. 재검증 때는 바뀐 문장만이 아니라 원고 전체를 검증한다.

- 반복은 **최대 3회차**까지 한다.
- 모든 사실 주장이 "✅ 통과"(나머지는 "검증 대상 아님")가 되면 6단계로 넘어간다.
- 3회차 후에도 통과하지 못한 항목이 남으면 그 문장을 모두 삭제한 원고로 마지막 검증을 한 번 더 받는다. 그래도 남으면 작업을 멈추고 사용자에게 남은 항목을 보고한다.

통과하면 최종 원고를 `ORDER/cards.md`, 마지막 검증 결과를 `ORDER/factcheck.md`로 복사한다.

## 6단계. HTML·CSS 디자인

`ORDER/design/cards.html`과 `ORDER/design/style.css`를 만든다. 문구는 `cards.md`의 내용을 **한 글자도 바꾸지 않고** 옮긴다. 문구를 바꿔야 하면 5단계로 돌아가 재검증한다.

HTML 구조 (렌더링 스크립트가 이 구조에 의존한다):
```html
<!DOCTYPE html>
<html lang="ko">
<head><meta charset="utf-8"><link rel="stylesheet" href="style.css"></head>
<body>
  <section class="card" id="card-1"> ... </section>
  ...
  <section class="card" id="card-8"> ... </section>
</body>
</html>
```

디자인 규칙:
- `.card`: `width: 1080px; height: 1080px; box-sizing: border-box; overflow: hidden; position: relative;` 카드 사이 여백은 두되, 카드 자체 크기는 정확히 1080×1080.
- 여백(안쪽 패딩) 최소 80px. 제목 64~88px, 본문 36~44px, 출처 표기 22~26px. `line-height` 1.3~1.5, 한국어는 `word-break: keep-all`.
- 글꼴: `"Pretendard", "Malgun Gothic", "Apple SD Gothic Neo", "Noto Sans KR", sans-serif`. 외부 웹폰트·CDN은 쓰지 않는다(오프라인 렌더링에서 누락되므로). 시스템 글꼴만 쓴다.
- 이미지·아이콘은 인라인 SVG나 `design/` 폴더 안의 로컬 파일만 쓴다. 외부 URL 이미지는 쓰지 않는다.
- 8장 모두 같은 색상·서체·레이아웃 체계를 쓰고, 페이지 번호(예: `3/8`)를 넣는다.
- 3~6장에는 강조 수치를 크게 보여 주고, 카드 하단에 출처 표기를 넣는다.
- 8장(출처 카드)에는 카드에 쓰인 출처를 모두 넣는다. 이미지만 따로 공유될 수 있으므로 "sources.md 참조"로 대신하지 않는다. 출처가 많으면 기관명·자료명·연도로 짧게 줄이되, 글자 크기는 22px 아래로 내리지 않는다.
- `text-overflow: ellipsis`, `-webkit-line-clamp`로 글자를 숨기지 않는다.

## 7단계. Playwright로 PNG 저장 및 검사

먼저 Playwright가 있는지 확인한다.
```bash
py -c "import playwright" 
```
없으면 사용자에게 설치 여부를 묻고, 승인하면 설치한다.
```bash
py -m pip install playwright
py -m playwright install chromium
```

렌더링 스크립트를 실행한다 (프로젝트 루트에서).
```bash
py .claude/skills/cardnew/scripts/render_cards.py "ORDER/design/cards.html" "ORDER/images" --count 8
```

스크립트가 하는 일:
- 카드(`section.card`)마다 1080×1080 PNG를 `images/card-01.png`~`card-08.png`로 저장
- 카드 수가 8장인지, 카드 크기가 1080×1080인지 검사
- **글자 잘림**: 넘쳐서 잘린 요소, 말줄임 처리된 요소, 카드 밖으로 나간 텍스트를 찾아냄
- **이미지 누락**: 로드되지 않은 `<img>`·배경 이미지, 실패한 리소스 요청, PNG 파일 누락, 크기 불일치, 빈 이미지 의심을 찾아냄
- 결과를 `ORDER/render-report.json`에 저장. 종료 코드 0 = 문제 없음, 1 = 문제 발견

문제가 있으면 CSS나 레이아웃을 고쳐서 다시 실행한다(문구는 바꾸지 않는다. 문구를 줄여야만 해결되면 5단계로 돌아가 재검증한다). 최대 3회 고쳐도 해결되지 않으면 남은 문제를 보고한다.

스크립트 검사에 더해, 저장된 PNG 8장을 Read 도구로 직접 열어 눈으로 확인한다: 글자 겹침, 잘림, 빈 카드, 깨진 글꼴(□ 표시), 문구가 cards.md와 같은지.

## 8단계. 결과 저장

1. **sources.md**: 카드에 실제로 쓰인 출처만 모아서 정리한다. 형식:
   ```markdown
   # 출처 목록
   | # | 사용 카드 | 기관/저자 | 자료명 | 발행일 | URL | 접속일 |
   ```
   URL과 날짜는 research.md·factcheck.md에 있는 그대로 옮긴다.
2. **README.md**: 주문 요약
   - 주제, 실행 일시, 핵심 메시지
   - 카드별 제목 목록
   - 검증 요약: 회차 수, 최종 판정 건수, 삭제하거나 바꾼 문장과 이유
   - 렌더링 검사 결과 (render-report.json 요약)
   - 파일 목록
3. 최종 확인: `images/`에 PNG 8장, `sources.md`, `factcheck.md`, `cards.md`가 모두 있는지 확인한다.

## 완료 보고

사용자에게 다음을 짧게 알린다.
- 주문 폴더 경로
- 핵심 메시지
- 검증 결과: 회차 수, 통과 건수, 삭제·수정한 항목 수
- 렌더링 검사 결과: 글자 잘림·이미지 누락 여부
- 남은 문제가 있으면 그 내용 (없으면 생략)
