---
name: prosetwin-build
description: 사용자가 직접 쓴 한국어 글을 모아 prosetwin 말투 팩을 만든다. 코퍼스를 스크립트로 재서 문장 길이·문장 잇기·말버릇 숫자를 내고, 그 숫자로 레지스터 가이드와 점검 규칙 초안을 쓰고, 견본을 고른다. "내 글로 말투 팩 만들어 줘", "prosetwin 시작", "새 레지스터 추가"라고 할 때 쓴다. 가이드와 규칙은 사용자가 승인해야 확정된다.
license: MIT
metadata:
  version: "0.1.0"
---

# prosetwin 팩 만들기

사용자가 쓴 글에서 말투 하네스를 만든다. 숫자는 `scripts/measure.py`가 재고, 너는 그 숫자와 글을 읽고 가이드를 쓴다. 가이드에 적는 숫자는 반드시 측정 결과에서 가져온다. 점검기가 같은 코드로 재기 때문에, 손으로 고친 숫자는 점검 결과와 어긋난다.

## 순서

1. **팩 위치와 레지스터를 정한다.** 팩은 `PROSETWIN_PACK` 또는 `~/prosetwin`. 레지스터는 글의 종류다(예: `blog`, `apply`, `mail`). 레지스터마다 문체를 정한다: `plain`(~다체) 또는 `formal`(습니다체). 해요체나 반말 레지스터는 아직 지원하지 않는다고 알린다.
2. **팩 뼈대를 만든다.** 없으면 아래 구조로 만들고 `pack.json`을 쓴다.

   ```
   pack.json
   corpus/<레지스터>/*.md     사용자가 직접 쓴 글. 한 파일에 글 하나
   registers/<레지스터>.md        가이드
   registers/<레지스터>.rules.json 점검 규칙
   exemplars/<레지스터>-*.md   견본
   edits/  blind/  facts/
   ```

   `pack.json` 모양: `{"format": 1, "name": "...", "language": "ko", "registers": {"apply": {"style": "formal"}}, "facts": ["facts"]}`
3. **코퍼스를 모은다.** 사용자가 가리킨 글을 `corpus/<레지스터>/`에 파일 하나에 글 하나로 넣는다. AI가 쓰고 사용자가 손대지 않은 글은 넣지 않는다. 그런 글이 섞였는지 모르겠으면 묻는다. 남이 쓴 인용은 따옴표로 남긴다(점검기가 따옴표 안은 보지 않는다).
4. **잰다.**

   ```bash
   python3 scripts/measure.py --pack <팩> --register <레지스터> --draft-rules /tmp/<레지스터>.rules.json
   ```

   `주의:`가 나오면 사용자에게 그대로 전한다. 문장이 충분한 글이 셋보다 적으면 숫자가 흔들린다.
5. **말버릇을 찾는다.** 코퍼스를 읽고 이 사람이 자주 쓰는 연결어, 첫마디, 괄호 혼잣말 같은 버릇을 2~6개 고른다. 정규식 하나로 묶어 `--signature`로 다시 재고, 1,000자당 숫자를 확인한다. 측정 결과의 `link_starters`가 단서다.
6. **규칙 초안을 다듬는다.** `--draft-rules` 결과에서 시작한다.
   - `not-mine`은 코퍼스에 한 번도 안 나온 AI 표현 후보다. 사용자에게 보여 주고 뺄 것을 고르게 한다.
   - 블로그처럼 끝맺음 소제목이 늘 같으면 `last_heading`을 넣는다.
   - 사용자가 싫어한다고 말한 표현은 `rules`에 `words`나 `regex`로 넣는다.
   - 형식은 `references/rules-format.md`에 있고, 팩 구조는 `references/pack-format.md`에 있다.
7. **가이드를 쓴다.** `assets/guide-template.md`를 채운다. 숫자는 측정 결과의 `typical`(사분위) 범위를 쓰고, "살릴 버릇"에는 코퍼스에서 실제 문장을 짧게 인용한다.
8. **견본을 고른다.** 코퍼스에서 그 레지스터를 가장 잘 보여 주는 글 2~5개를 `exemplars/<레지스터>-<이름>.md`로 옮긴다. frontmatter에 `voice`를 단다: `own`(직접 씀), `edited`(AI 초안을 문장 단위로 고침), `approved`(AI가 쓰고 승인만 함, 구성만 참고). 본문은 `## 원문` 아래에 둔다.
9. **자기 글로 확인한다.** 사용자의 코퍼스가 자기 규칙에 걸리면 안 된다.

   ```bash
   python3 ../prosetwin-check/scripts/check.py --pack <팩> --register <레지스터> <팩>/corpus/<레지스터>/*.md
   ```

   `prosetwin-check`가 따로 설치돼 있으면 그 경로를 쓴다. 걸리면 기준을 느슨하게 하자고 제안한다.
10. **승인받는다.** 가이드와 규칙 파일, 견본 목록을 보여 주고 사용자가 승인하면 `registers/`에 쓴다. 승인 전에는 임시 위치에 둔다.

## 하지 않는 것

- 코퍼스에 없는 버릇을 가이드에 적지 않는다.
- 사용자의 글을 팩 밖으로 복사하거나 보내지 않는다.
- 숫자를 반올림 말고는 고치지 않는다. 바꾸고 싶으면 규칙 파일의 기준선(`min`, `min_ratio`)을 바꾸고 `typical`은 그대로 둔다.
