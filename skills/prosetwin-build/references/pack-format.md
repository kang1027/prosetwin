<!-- 이 파일은 docs/pack-format.md의 복사본이다. 고칠 때는 원본을 고치고 tools/sync_shared.py를 돌린다. -->
# 팩 형식 (format 1)

팩은 사용자 컴퓨터의 폴더 하나다. prosetwin은 팩을 읽고, `prosetwin-learn`과 `prosetwin-blind`만 `edits/`, `blind/`에 새 파일을 쓴다. 가이드와 규칙은 사용자가 승인했을 때만 바뀐다.

```
pack.json
corpus/<레지스터>/*.md
registers/<레지스터>.md
registers/<레지스터>.rules.json
exemplars/<레지스터>-<이름>.md
edits/<날짜>-<이름>.md
blind/<날짜>-<레지스터>.md
facts/*.md
```

## pack.json

```json
{"format": 1, "name": "윤하린", "language": "ko",
 "registers": {"blog": {"style": "plain"}, "apply": {"style": "formal"}},
 "facts": ["facts"]}
```

`facts`는 쓰기·검토가 사실을 찾는 폴더 목록이다(팩 기준 상대 경로).

## corpus

사용자가 직접 쓴 글만. 파일 하나에 글 하나. 마크다운 그대로 두면 제목, 코드 블록, 표, 인용은 측정에서 빠진다.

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
