## 출력 형식(엄수)
코드펜스·설명 문장 없이, 아래 형식의 JSON 객체 하나만 출력하라:
{"items": [{"content": "...", "choices": ["...", "...", "...", "..."], "answer": "1", "explanation": "...", "basis": ["DOC-0012"], "topic": "..."}, ...]}
- content: 문항 지문.
- choices: 보기 4개(배열 길이 정확히 4).
- answer: 정답 보기 번호(1~4, 1부터 시작하는 문자열).
- explanation: 해설.
- basis: 근거로 삼은 문서의 doc_no 목록.
- topic: 이 문항이 다루는 개념 한 마디(30자 이하 · 정답·보기 문구 금지).
