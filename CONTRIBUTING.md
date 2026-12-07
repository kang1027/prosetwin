# 기여하기

prosetwin에 관심 가져 주셔서 고맙습니다. 이슈와 PR 모두 환영합니다.

## 개발 환경

Python 3.9 이상만 있으면 됩니다. 외부 패키지를 쓰지 않습니다.

```bash
python3 -m unittest discover -s tests -t .   # 테스트
python3 tools/validate_package.py             # 패키지 검사
python3 tools/sync_shared.py                  # 공용 파일 복사 (아래 참고)
```

설치까지 확인하려면 Node와 Claude Code가 있을 때 아래도 돌립니다. CI가 같은 걸 돌립니다.

```bash
npx --yes skills@1.10.1 add . --list
claude plugin validate .
```

## 구조

- `skills/<이름>/`: 스킬 하나. `SKILL.md`와 그 스킬이 쓰는 `scripts/`, `references/`, `assets/`.
- `src/textkit.py`: 문장 나누기, 종결 판정, 문장 잇기 판정, 측정. **원본은 여기 하나**입니다. 스킬은 하나씩 따로 설치될 수 있어서, `tools/sync_shared.py`가 이 파일을 각 스킬의 `scripts/`로 복사합니다. 복사본을 직접 고치지 말고 원본을 고친 뒤 sync를 돌려 주세요.
- `docs/rules-format.md`, `docs/pack-format.md`: 형식 문서 원본. 역시 sync가 스킬의 `references/`로 복사합니다.
- `examples/persona-pack/`: 가상 인물 팩. 테스트가 이 팩을 씁니다.
- `tools/`: 패키지 검사와 복사 도구.

## 지켜 주세요

- **실제 사람의 글을 넣지 않습니다.** 예시, 테스트, 이슈에 본인이나 남의 실제 글, 이름, 회사, 경로를 넣지 말아 주세요. 예시가 필요하면 가상 인물 팩에 지어낸 글을 더합니다.
- **측정과 점검은 같은 코드로.** 가이드에 적힐 숫자를 바꾸는 변경은 `textkit.stats`를 고치고, `measure.py`와 `check.py`가 둘 다 그걸 쓰게 합니다.
- **예시 팩의 코퍼스는 자기 규칙을 통과해야 합니다.** `tests/test_check.py`가 확인합니다. 규칙을 바꿨는데 이 테스트가 깨지면 규칙이 틀린 것입니다.
- **스킬의 JSON 계약을 지킵니다.** `prosetwin-write`·`prosetwin-review`의 입력 키와 출력 값(`근거 없음`/`다름`, `다룸`/`약함`/`빠짐`, `AI 말투`/`어색한 표현`)은 다른 프로그램이 읽습니다. 바꾸려면 이슈로 먼저 이야기해 주세요.
- **스크립트는 표준 라이브러리만, Python 3.9 문법으로.**
- SKILL.md frontmatter 값에 `: `가 들어가면 YAML이 깨져 스킬이 설치되지 않습니다. `validate_package.py`가 잡습니다.

## 버전

모든 `SKILL.md`의 `metadata.version`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `CHANGELOG.md` 맨 위 항목을 함께 올립니다. `validate_package.py`가 맞는지 봅니다.

## 커밋과 PR

- 한 PR에 한 가지 변경. 테스트와 패키지 검사가 통과해야 합니다.
- 스킬 문구를 바꿨다면 예시 팩으로 한 번 돌려 본 결과를 PR에 적어 주세요.
