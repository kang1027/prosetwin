---
name: prosetwin-check
description: 한국어 글을 사용자의 prosetwin 팩에 있는 레지스터별 규칙 파일로 점검한다. 종결 어미, 문장 잇기, 문장 길이, 말버릇 밀도, 사용자가 막은 표현을 스크립트로 보고 ERROR와 WARN을 낸다. "내 말투 규칙으로 점검해 줘", "이 초안 check 돌려 줘"라고 하거나 다른 prosetwin 스킬이 쓴 글을 확인할 때 쓴다. API 키 없이 돈다.
license: MIT
metadata:
  version: "0.3.0"
---

# prosetwin 점검

판단은 하지 않고 숫자와 목록만 본다. 무엇을 볼지는 전부 팩의 규칙 파일에 있다.

## 실행

```bash
python3 scripts/check.py --register apply 초안.md
python3 scripts/check.py --pack ~/prosetwin --register blog --section "본문" 글.md
python3 scripts/check.py --rules 규칙.json --json 초안.md
```

- `scripts/`는 이 스킬 폴더 기준이다. Python 3.9 이상, 표준 라이브러리만 쓴다.
- 팩은 `--pack`, 없으면 `PROSETWIN_PACK`, 없으면 `~/prosetwin`.
- `--section 제목`이면 그 제목 아래만 본다.
- `--json`이면 기계가 읽을 결과를 낸다.
- 종료 코드: ERROR가 있으면 1, 없으면 0, 사용법이나 규칙 파일이 틀리면 2.

다른 Python 프로그램은 `check.check_text(text, rules)`를 불러 `(등급, 줄, 코드, 설명, 문장 조각)` 목록을 받을 수 있다.

## 레지스터 고르기

사용자가 레지스터를 말하지 않았으면 글의 끝맺음과 내용을 `pack.json`의 레지스터마다 적힌 `style`, `about`, `use_for`와 맞춰 고르고, "지원서(apply) 규칙으로 점검합니다"처럼 한 줄로 알린다. 글의 문체와 레지스터의 `style`이 맞아야 한다. 습니다체 글을 `plain`으로, ~다체 글을 `formal`·`polite`로, 해요체 글을 `formal`로 점검하지 않는다. 맞는 레지스터가 없거나 둘 이상이면 묻는다. 다른 프로그램이 부를 때는 `--register`나 `--rules`를 그대로 쓴다.

## 결과 읽기

- **ERROR**는 고친다. 고칠 때는 ERROR가 난 문장만 고치고 나머지는 글자 그대로 둔다.
- **WARN**은 읽고 판단한다. 사용자가 일부러 쓴 표현이면 그대로 둔다.
- 줄 번호가 `-`인 항목은 글 전체에 대한 것(문장 평균 길이, 문장 잇기 비율, 말버릇 밀도)이다.
- 메시지의 "내 글은 ~"은 사용자의 코퍼스를 같은 코드로 잰 보통 범위다.

## 규칙이 틀려 보일 때

사용자의 글이 자기 규칙에 걸리면 규칙이 틀린 것이다. 고치자고 바로 규칙 파일을 바꾸지 말고, 어떤 글의 어떤 문장이 어떤 규칙에 걸렸는지 보여 주고 사용자가 정하게 한다. 규칙 파일 형식은 `references/rules-format.md`에 있다.
