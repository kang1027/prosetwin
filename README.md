# prosetwin

내가 직접 쓴 한국어 글로 말투 기준(가이드, 점검 규칙, 견본)을 만들고, AI가 그 기준대로 쓰게 하는 에이전트 스킬 묶음입니다. 쓴 글은 스크립트로 점검하고, 내가 고친 기록에서 규칙을 조금씩 늘려 갑니다.

[![validate](https://github.com/kang1027/prosetwin/actions/workflows/validate.yml/badge.svg)](https://github.com/kang1027/prosetwin/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

```bash
npx skills add kang1027/prosetwin
```

> v0.1은 한국어 전용이고, 스킬 형식은 [Agent Skills](https://agentskills.io/)를 따릅니다.

## Why

"AI 티 제거" 스킬은 대개 모두에게 같은 규칙을 적용하는데, AI 티가 안 나는 글과 **내가 쓴 것 같은 글**은 다릅니다. 문장을 "~했는데", "~했고,"로 길게 잇는 게 버릇인 사람의 글을 범용 규칙으로 고치면, 연결어미 뒤 쉼표를 지워 문장을 끊거나 의견 문장을 단정으로 바꾸기도 해서, 그 사람에게는 오히려 덜 자기 글처럼 읽힙니다.

prosetwin은 기준을 내 글에서 가져옵니다.

1. 내가 쓴 글(코퍼스)을 스크립트로 재서 문장 길이, 문장 잇기 비율, 말버릇 밀도를 숫자로 냅니다.
2. 그 숫자로 레지스터(블로그, 지원서, 메일처럼 글의 종류)마다 **가이드**와 **점검 규칙**을 만듭니다.
3. AI가 가이드와 내 견본을 읽고 쓰면, 스크립트가 규칙으로 점검하고, 초안을 쓰지 않은 별도 AI 호출이 사실과 말투를 검토합니다.
4. 내가 고친 자리는 **수정 기록**으로 남고, 거기서 다음 규칙 후보가 나옵니다.
5. 가끔 **블라인드 테스트**로 AI가 쓴 글과 내 글을 섞어 놓고, 내가 가려내는지 봅니다.

가이드에 적는 숫자와 점검기가 쓰는 숫자는 같은 측정 코드에서 나오게 했는데, 가이드에는 문장 잇기 비율을 "60~75%"라고 적어 놓고 점검기는 다른 방식으로 세서 숫자가 어긋난 적이 있었기 때문입니다.

## Example

가상 인물 윤하린의 팩(`examples/persona-pack`)으로 AI가 쓴 지원서 초안을 점검하면 이렇게 나옵니다.

> 저는 이용자 중심의 검색 경험에 깊이 공감합니다. 열정을 가지고 검색 품질 향상에 기여하겠습니다. 이를 통해 다양한 이용자가 원활한 검색을 할 수 있게 하겠습니다.

```text
$ python3 skills/prosetwin-check/scripts/check.py --pack examples/persona-pack --register apply draft.md
== draft.md: ERROR 2, WARN 3, 글자 91
ERROR    1 [cliche] '열정을 가지고': 지원서 상투어. 한 일과 숫자로 | 저는 이용자 중심의 검색 경험에 깊이 공감합니다. 열정을 가지고 검색 품질 향상에 기여하겠습니다. 이를 통해 다양한 이용자가 
ERROR    1 [cliche] '깊이 공감': 지원서 상투어. 한 일과 숫자로 | 저는 이용자 중심의 검색 경험에 깊이 공감합니다. 열정을 가지고 검색 품질 향상에 기여하겠습니다. 이를 통해 다양한 이용자가 
WARN     1 [not-mine] '이를 통해': 내 글에 한 번도 안 나온 표현 | 저는 이용자 중심의 검색 경험에 깊이 공감합니다. 열정을 가지고 검색 품질 향상에 기여하겠습니다. 이를 통해 다양한 이용자가 
WARN     1 [not-mine] '다양한': 내 글에 한 번도 안 나온 표현 | 저는 이용자 중심의 검색 경험에 깊이 공감합니다. 열정을 가지고 검색 품질 향상에 기여하겠습니다. 이를 통해 다양한 이용자가 
WARN     1 [not-mine] '원활한': 내 글에 한 번도 안 나온 표현 | 저는 이용자 중심의 검색 경험에 깊이 공감합니다. 열정을 가지고 검색 품질 향상에 기여하겠습니다. 이를 통해 다양한 이용자가 
```

`cliche`는 윤하린이 AI 초안을 고친 수정 기록에서 나온 규칙이고, `not-mine`은 윤하린의 코퍼스에 한 번도 나오지 않은 표현이라, 다른 사람의 팩에서는 같은 문장이 걸리지 않을 수 있습니다.

## How it works

처음 팩을 만들 때는 내 글을 종류별로 나누고, 내가 확인한 분류대로 숫자를 잽니다. 빨간 칸은 내가 고르거나 승인하는 곳입니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/build-flow-dark.svg">
  <img alt="팩 만들기 흐름: 소스를 가져와 본문과 문체 비율을 재고, 에이전트가 용도 분류안을 내면, 분석 페이지나 인터뷰로 확인해 corpus에 넣고, 측정한 가이드와 규칙을 승인하면 쓰기와 점검이 그 레지스터를 씁니다. 네 종류에 들지 않는 글은 보류함으로 갑니다." src="docs/images/build-flow-light.svg">
</picture>

1. **가져오기**: 파일·폴더 경로나 붙여 넣은 글에서 본문만 떼고, `intake.py`가 글마다 문장 수와 습니다체·해요체·~다체 비율을 잽니다. 메일은 답장 인용과 서명을 떼고 잽니다.
2. **분류안**: 지원서(`apply`), 업무 메일(`mail`), 지원 메시지(`message`), 블로그(`blog`) 중 어디에 넣을지는 에이전트가 판단합니다. 내 글이지만 지원하지 않는 글(반말 채팅, 음슴체, ~다체와 습니다체가 섞인 글)은 보류해서 `held.md`에 경로와 이유만 남기고, AI 초안이나 받은 메일처럼 내 글이 아닌 것은 아무 데도 남기지 않고 뺍니다.
3. **확인**: 페이지를 게시할 수 있는 에이전트(Claude 등)는 분석 페이지로, 그렇지 않은 에이전트는 인터뷰로 분류안을 묻는데, 묻는 결정과 순서는 같습니다. 페이지에는 원문 없이 파일 이름, 숫자, 근거 한 줄만 올리고, 고른 결정은 복사해서 대화에 붙여 넣습니다. 승인한 글만 답장 인용과 서명을 뗀 본문으로 `corpus/<레지스터>/`에 들어갑니다.
4. **측정**: `measure.py`가 문장 길이와 문장 잇기 비율로 가이드와 규칙 초안을 만들면, 내 글이 그 규칙에 걸리지 않는지 점검기로 먼저 확인합니다. 그다음 숫자와 표현 후보, 견본을 같은 방식(페이지나 인터뷰)으로 보여 주고 승인을 받습니다.
5. **쓰기·점검**: 부탁한 글의 종류를 `pack.json`의 레지스터 설명(`about`, `use_for`)과 맞춰 레지스터를 고르고, "지원서(apply) 레지스터로 씁니다"처럼 한 줄로 알립니다. 다른 프로그램에서 부를 때는 레지스터를 직접 넘깁니다.

## Install

### Any agent (Skills CLI)

```bash
npx skills add kang1027/prosetwin                 # 이 프로젝트에만
npx skills add kang1027/prosetwin --global        # 모든 프로젝트에
npx skills add kang1027/prosetwin --skill prosetwin-check   # 스킬 하나만
```

Claude Code, Codex, Cursor 등 [Skills CLI](https://github.com/vercel-labs/skills)가 지원하는 에이전트에 설치됩니다.

### Claude Code plugin

```text
/plugin marketplace add kang1027/prosetwin
/plugin install prosetwin@prosetwin
```

### Manual copy

`skills/` 아래 폴더를 에이전트의 스킬 폴더(예: `~/.claude/skills/`)로 복사하면 되고, 스킬마다 필요한 스크립트는 그 폴더 안에 들어 있습니다.

### Requirements

- Python 3.9 이상. 스크립트는 표준 라이브러리만 쓰고 API 키가 필요 없습니다.
- 내가 직접 쓴 글. 레지스터마다 문장이 충분한 글이 세 편 이상이면 숫자가 덜 흔들립니다.

## Usage

에이전트에게 말로 부탁하면 맞는 스킬이 불립니다.

1. **팩 만들기**: "내 블로그 글 다섯 편으로 prosetwin 팩 만들어 줘" → `prosetwin-build`
2. **쓰기**: "이 지원서 문항, 내 말투로 500자 써 줘" → `prosetwin-write`
3. **점검**: "방금 쓴 거 내 규칙으로 점검해 줘" → `prosetwin-check`
4. **검토**: "사실이랑 말투 다른 눈으로 검토해 줘" → `prosetwin-review`
5. **배우기**: "초안을 이렇게 고쳤어, 기록하고 규칙 후보 뽑아 줘" → `prosetwin-learn`
6. **블라인드 테스트**: "AI가 나처럼 쓰는지 시험해 보자" → `prosetwin-blind`

팩은 `~/prosetwin`에 만들어지는데, 다른 곳에 두려면 환경 변수 `PROSETWIN_PACK`을 지정합니다.

| 스킬 | 하는 일 | 스크립트 | 상태 |
|---|---|---|---|
| `prosetwin-build` | 글 분류, 코퍼스 측정, 가이드·규칙 초안, 견본 고르기 | `intake.py`, `measure.py` | 스크립트는 테스트됨, 분류·확인 대화 흐름은 실험 |
| `prosetwin-write` | 팩대로 쓰기·고쳐 쓰기, 다른 프로그램용 JSON 모드 | 없음 | 예시 팩으로 확인함 |
| `prosetwin-check` | 규칙 파일로 점검 | `check.py` | 테스트됨 |
| `prosetwin-review` | 사실·심사 기준·말투 검토, 고치지 않음 | 없음 | 예시 팩으로 확인함 |
| `prosetwin-learn` | 초안↔최종본 수정 기록, 규칙 후보 | `edits.py` | 스크립트는 테스트됨, 대화 흐름은 실험 |
| `prosetwin-blind` | 내 글과 AI 글을 섞어 가려내기 | `blind.py` | 스크립트는 테스트됨, 대화 흐름은 실험 |

## Pack layout

팩은 내 컴퓨터의 폴더 하나이고, 저장소에는 들어가지 않습니다.

```text
~/prosetwin/
  pack.json                       레지스터 목록과 문체
  corpus/apply/*.md               내가 직접 쓴 글
  registers/apply.md              가이드 (사람과 AI가 읽음)
  registers/apply.rules.json      점검 규칙 (check.py가 읽음)
  exemplars/apply-*.md            견본. voice: own | edited | approved
  edits/                          수정 기록
  blind/                          블라인드 테스트 결과
  facts/                          사실 노트. 쓰기·검토가 숫자와 이름을 여기서만 가져옴
  held.md                         보류한 글의 경로와 이유. 원문은 넣지 않음
```

- 팩 형식: [docs/pack-format.md](docs/pack-format.md)
- 규칙 파일 형식: [docs/rules-format.md](docs/rules-format.md)
- 예시: [examples/persona-pack](examples/persona-pack) (가상 인물, 글과 숫자 모두 지어낸 것), 분류 단계 예시 소스 [examples/inbox](examples/inbox) (메일, 채팅, AI 초안)

## Principles

- **판단은 스킬, 숫자는 스크립트.** 측정·점검·수정률·블라인드 채점은 결정적인 스크립트가 합니다.
- **내 글이 내 규칙에 걸리면 규칙이 틀린 것입니다.** 규칙 초안의 기준선은 코퍼스의 최솟값·최댓값보다 여유를 두고 긋고, 테스트가 예시 팩 코퍼스로 이를 확인합니다.
- **승인 없이 바꾸지 않습니다.** 가이드와 규칙은 내가 승인할 때만 바뀝니다. learn은 후보만 냅니다.
- **없는 사실은 쓰지 않습니다.** 사실 노트에 없는 숫자와 이름은 `unknowns`로 돌려줍니다.
- **견본에도 등급이 있습니다.** 내가 직접 쓰거나(`own`) 문장 단위로 고친(`edited`) 글만 말투 기준이고, AI가 쓰고 내가 승인만 한 글(`approved`)은 구성만 참고합니다.

## Programmatic use

`prosetwin-write`와 `prosetwin-review`는 입력 JSON을 붙여 부르면 JSON 하나로 답하고, 파일은 읽기만 하므로 읽기 도구만 허용해 headless로 돌릴 수 있습니다.

```bash
claude -p '/prosetwin-write write 입력: {"pack": "/path/to/pack", "register": "apply", "guide": "registers/apply.md", "exemplars": ["exemplars/apply-a.md"], "sources": ["facts/경력.md"], "brief": "지원 동기 문항, 500자", "length": 500}' \
  --permission-mode dontAsk --allowedTools 'Read(//path/to/pack/**)' --add-dir /path/to/pack --disallowedTools Bash
```

점검은 Python에서 바로 부를 수 있습니다.

```python
import check  # skills/prosetwin-check/scripts/check.py
rules = check.load_rules("apply", pack="/path/to/pack")
issues = check.check_text(text, rules)   # [(등급, 줄, 코드, 설명, 문장 조각), ...]
```

[Kang Twin](https://github.com/kang1027/kangtwin)이 이 방식으로 prosetwin을 쓰는 첫 프로젝트인데, 대필 단계가 `prosetwin-write`·`prosetwin-review`를 headless로 부르고, 점검기를 Python에서 바로 불러 씁니다. prosetwin으로 옮기기 전에 Kang Twin의 기존 점검기와 같은 글에서 같은 결과가 나오는지 맞췄습니다.

## Limitations

- 한국어 전용입니다. 문체는 `plain`(~다체), `formal`(습니다체), `polite`(해요체) 셋을 지원하고, 반말·음슴체·채팅 글은 레지스터로 만들지 않고 분류 단계에서 보류합니다.
- 해요체 글의 반말 판정은 끝맺음 목록으로 하는 근사라서 WARN만 냅니다.
- 문장 잇기 판정은 연결어미 목록과 쉼표로 하는 근사입니다. 형태소 분석을 하지 않습니다.
- 코퍼스가 적으면 숫자가 흔들립니다. `measure.py`가 경고를 냅니다.

## Contributing

기여 방법은 [CONTRIBUTING.md](CONTRIBUTING.md)에 있고, 실제 사람의 글은 예시나 테스트에 넣지 않습니다.

## License

[MIT](LICENSE)
