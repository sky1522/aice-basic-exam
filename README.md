# AICE BASIC 실전 모의고사

AIDU 화면을 브라우저로 옮긴 60분 실전 연습 환경입니다(연습용, 비공식).

- 실행: `python -m http.server` 후 http://localhost:8000
- 테스트: `node --test tests/js/core.test.js tests/js/grade.test.js`, `python -X utf8 -I -m pytest tests/py`

## 회차 구성

회차 하나가 `tools/exams/rNN.py` 파일 하나이고, 파일 이름의 NN이 곧 회차 번호(`rounds/roundN/`)입니다.

| 회차 | 그룹 | 내용 |
|---|---|---|
| 1–2 | 자체 제작 | CNC 고장(분류), 가공 시간(회귀) |
| 3–7 | 교재 실전형 A | 스캔 교재 실전 모의고사 1~5회의 출제 구조를 재구성 |
| 8–12 | 교재 실전형 B | 이패스 교재 실전 모의고사 1~5회의 출제 구조를 재구성 |

교재형 회차는 **출제 구조·평가 기능·함정만 참고**했습니다. 데이터는 시드를 고정해 새로 생성했고, 문장은 새로 썼습니다. 리포가 공개 상태라 교재 문항 원문이나 수치는 옮기지 않습니다.

회차 모듈에 들어가는 것:
- `INFO`: 라벨, 그룹, 출처
- `META`: 제목, 유형, 타깃, 파일, 상황, 컬럼 설명
- `TRAIN`: 가공 순서(`process_ops`), 머신러닝 설정(`ml`), 딥러닝 설정(`dl`), 재학습 변형(`dl_extra`), 시뮬레이션 입력(`sims`)
- `gen()`: 데이터 생성
- `questions(ctx)`: 문항 정의. 정답은 data.csv와 사전계산된 학습 결과에서 자동으로 계산합니다.

## 데이터 재생성

```
python -X utf8 -I tools/gen_data.py [회차...]      # data.csv · meta.json · train.json · rounds/index.json
python -X utf8 -I tools/precompute.py [회차...]    # ml.json · dl.json · tests/fixtures/keys_rN.json
python -X utf8 -I tools/answer_key.py [회차...]    # questions.json
python -X utf8 -I tools/export_fixtures.py         # JS↔pandas 일치 테스트용 픽스처
```

회차 번호를 생략하면 등록된 전체 회차를 처리합니다. `-I`를 붙이면 PYTHONIOENCODING이 무시되므로 `-X utf8`을 함께 씁니다.
