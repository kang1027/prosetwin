<!-- 이 파일은 docs/pack-format.md의 복사본이다. 고칠 때는 원본을 고치고 tools/sync_shared.py를 돌린다. -->
# 팩 형식 (format 1)

팩은 사용자 컴퓨터의 폴더 하나다. prosetwin은 팩을 읽고, `prosetwin-build`가 `corpus/`와 `held.md`에, `prosetwin-learn`과 `prosetwin-blind`가 `edits/`, `blind/`에 새 파일을 쓴다. 가이드와 규칙은 사용자가 승인했을 때만 바뀐다.

```
pack.json
corpus/<레지스터>/*.md
registers/<레지스터>.md
registers/<레지스터>.rules.json
exemplars/<레지스터>-<이름>.md
edits/<날짜>-<이름>.md
blind/<날짜>-<레지스터>.md
facts/*.md
held.md
```

## pack.json

```json
{"format": 1, "name": "윤하린", "language": "ko",
 "registers": {
   "apply": {"style": "formal", "about": "지원서·자기소개 문항. 습니다체.",
             "use_for": ["지원 동기", "자기소개서", "경험 문항", "커버레터"]},
   "blog": {"style": "plain", "about": "개인 블로그. ~다체.", "use_for": ["개발 회고", "블로그 글"]}},
 "facts": ["facts"]}
```

- `style`: `formal`(습니다체), `polite`(해요체), `plain`(~다체) 중 하나. `measure.py`와 `intake.py`가 읽는다.
- `about`: 레지스터 한 줄 설명. `use_for`: 이 레지스터로 쓰는 글의 예. 둘 다 사람과 에이전트가 읽는 값이고, 대화에서 부탁받은 글의 레지스터를 고를 때 쓴다. 스크립트는 읽지 않는다.
- `facts`는 쓰기·검토가 사실을 찾는 폴더 목록이다(팩 기준 상대 경로).

### 지원하는 레지스터

| 레지스터 | 글 | 문체 |
|---|---|---|
| `apply` | 지원서, 자기소개 | `formal` |
| `mail` | 업무 메일 | `formal`, `polite` |
| `message` | 지원 메시지, DM | `formal`, `polite` |
| `blog` | 블로그 | `plain`, `polite` |

문체는 사용자 글을 보고 레지스터마다 정한다. 이름은 바꿔도 되지만 문체는 셋 중 하나여야 한다. 같은 용도를 두 문체로 쓰면 `message`와 `message-polite`처럼 레지스터를 둘로 나누고, `about`·`use_for`로 언제 어느 쪽을 쓰는지 가른다. 반말, 음슴체, 채팅은 레지스터로 만들지 않고 보류한다.

## corpus

사용자가 직접 쓴 글만. 파일 하나에 글 하나. 마크다운 그대로 두면 제목, 코드 블록, 표, 인용은 측정에서 빠진다.

`intake.py add`로 넣으면 메일 답장 인용과 맨 끝 서명을 뗀 본문이 들어간다. 글의 문체가 레지스터 문체와 다르면 넣지 않는다. 한 문체가 80% 이상이면 그 문체이고, 해요체가 있고 해요체와 습니다체를 합쳐 80% 이상이면 `polite`다. 내 글이 내 규칙에 걸리지 않게 하기 위해서다.

## held.md

내가 쓴 글이지만 지원하지 않는 종류(반말, 음슴체, 채팅, ~다체와 습니다체가 섞인 글)라 코퍼스에 넣지 않은 글. `intake.py hold`가 쓴다. 원문은 옮기지 않고 경로와 이유만 적는다.

```markdown
- 2026-12-09 `~/Downloads/카톡-스터디방.txt`: 반말 채팅
```

AI 초안, 받은 메일, 남이 쓴 글처럼 내 글이 아닌 것은 보류가 아니라 빼기다. 팩 어디에도 남기지 않는다.

## exemplars

```markdown
---
register: apply
voice: own
source: corpus/apply/2026-04-지원동기.md
note: 왜 견본인가, 무엇을 가져올지
---

# 견본: 제목

## 원문

본문...
```

`voice`: `own`(직접 씀), `edited`(AI 초안을 문장 단위로 고침), `approved`(AI가 쓰고 승인만 함). 쓰기는 own·edited에서 말투를, approved에서 구성만 가져온다. 블라인드 테스트는 own·edited 문단만 '내 글'로 쓴다.

## edits

`edits.py record`가 만든다. frontmatter `type: edit`, `register`, `target`, `date`, `change_rate`. 본문은 바뀐 문장 목록과 `## 규칙 후보`.

## blind

`blind.py score --pack`이 만든다. frontmatter `type: blind-test`, `clone_as_me`, `me_as_me`, `passed`.
