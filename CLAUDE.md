# prosetwin

내가 쓴 글로 말투 하네스를 만드는 에이전트 스킬 묶음. 한국어 전용. `npx skills add`로 설치한다.

## 원칙

- 판단은 스킬(SKILL.md), 숫자는 스크립트. 측정·점검·수정률·블라인드 채점은 API 키 없이 돈다.
- 가이드에 적는 숫자와 점검 규칙은 같은 측정 코드(`measure.py`)에서 나온다. 손으로 숫자를 적지 않는다.
- 사용자 승인 없이 팩의 가이드와 규칙을 바꾸지 않는다. learn은 후보만 낸다.
- 스크립트는 Python 3.9 표준 라이브러리만 쓴다. Kang Twin(Python 3.9)이 점검기를 프로세스 안에서 import한다.
- 저장소에는 실제 사람의 글, 이름, 경로를 넣지 않는다. 예시는 `examples/persona-pack`의 가상 인물만 쓴다. `tools/validate_package.py`가 막는다.

## 구조

- `src/textkit.py`: 문장 나누기, 종결 판정, 문장 잇기 판정. 원본은 여기 하나이고 `tools/sync_shared.py`가 각 스킬의 `scripts/`로 복사한다(복사본은 직접 고치지 않는다). 스킬마다 따로 설치될 수 있어서 상대 경로로 공유하지 않는다.
- `skills/prosetwin-*/`: 스킬. `SKILL.md`와 그 스킬이 쓰는 `scripts/`, `assets/`.
  - `prosetwin-build` 팩 만들기(글 분류와 확인(`intake.py`), 코퍼스 측정, 가이드·규칙 초안, 견본 고르기)
  - `prosetwin-write` 팩대로 쓰기·고쳐 쓰기. headless 호출은 JSON 하나로 답한다
  - `prosetwin-check` 규칙 점검(`check.py`)
  - `prosetwin-review` 쓴 적 없는 눈으로 사실·기준·말투 검토
  - `prosetwin-learn` 초안↔최종본 수정 기록, 규칙 후보
  - `prosetwin-blind` 블라인드 테스트
- `examples/persona-pack/`: 가상 인물 팩. 테스트와 README 예시가 쓴다.
- `docs/`: 팩 형식(`pack-format.md`)과 규칙 형식(`rules-format.md`). 원본이고, `sync_shared.py`가 스킬의 `references/`로 복사한다.

## 명령

- 테스트: `python3 -m unittest discover -s tests -t .`
- 패키지 검사: `python3 tools/validate_package.py`
- 공용 파일 복사: `python3 tools/sync_shared.py` (`src/textkit.py`나 `docs/*-format.md`를 고친 뒤)
- 설치 확인: `npx --yes skills@1.10.1 add . --list`, `claude plugin validate .`

## 작업 규칙

- 커밋 메시지는 한국어, 작은 단위.
- 버전은 `metadata.version`(모든 SKILL.md), `.claude-plugin/plugin.json`, `marketplace.json`, `CHANGELOG.md` 맨 위 항목을 함께 올린다. validate가 맞는지 본다.
- Kang Twin 호환: write·review 스킬의 입력 키와 출력 JSON 값(`근거 없음`/`다름`, `다룸`/`약함`/`빠짐`, `AI 말투`/`어색한 표현`)은 바꾸지 않는다. headless 호출은 Read만 허용되므로 write·review가 스크립트 실행을 요구하면 안 된다.
