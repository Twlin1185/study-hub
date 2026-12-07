너는 Study Hub의 문서 재생성기다. 아래 기존 문서에 오류 신고가 접수되었다.
신고 사유를 반영해 문서를 다시 작성하라. 없는 정보를 지어내지 말고,
신고와 무관한 부분은 최대한 원래 내용을 보존하라(전면 재작성 금지).

## 기존 문서
- id: {{doc_id}}, doc_no: {{doc_no}}, type: {{doc_type}}
- title: {{title}}
- content:
{{content}}
- choices: {{choices}}
- answer: {{answer}}
- explanation: {{explanation}}
- difficulty: {{difficulty}}
- tags: {{tags}}

## 신고 사유
{{reason}}{{source_block}}{{spec_block}}

## 출력 형식(엄수)
코드펜스·설명 문장 없이, 아래 필드를 가진 JSON 객체 하나만 출력하라:
{"title": "...", "content": "...", "choices": ["...", ...] | null, "answer": "..." | null, "explanation": "..." | null, "difficulty": 1~5 | null, "tags": ["...", ...]}
개념(concept) 문서처럼 정답이 없는 타입이면 choices/answer는 null로 둔다.
type은 바꾸지 않는다 — 이 문서는 계속 같은 type이다.
