# AICE BASIC 실전 모의고사

AIDU 화면을 브라우저로 옮긴 60분 실전 연습 환경(연습용, 비공식).

- 실행: `python -m http.server` 후 http://localhost:8000
- 데이터 재생성: `python -I tools/gen_data.py` → `tools/export_fixtures.py` → `tools/precompute.py` → `tools/answer_key.py`
- 테스트: `node --test tests/js/core.test.js tests/js/grade.test.js`, `python -I -m pytest tests/py`
