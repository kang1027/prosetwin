<!-- 이 파일은 docs/rules-format.md의 복사본이다. 고칠 때는 원본을 고치고 tools/sync_shared.py를 돌린다. -->
# 규칙 파일 형식 (format 1)

`registers/<레지스터>.rules.json`. `prosetwin-check`의 `check.py`가 읽는다. 처음 초안은 `measure.py --draft-rules`가 만든다.

```json
{
  "format": 1,
  "register": "apply",
  "style": "formal",
  "rules": [ ... ],
  "limits": { ... },
  "measured": {"documents": 3, "sentences": 25}
}
```

- `style`: `plain`(~다체), `formal`(습니다체), `polite`(해요체). 종결 어미 판정과 문장을 세는 방식이 달라진다.
  - `formal`: 습니다체가 아닌 종결(~다, 해요체, ~함/~됨)이 ERROR. 목록 줄과 `기간: 3주` 같은 라벨 줄은 문장 길이·문장 잇기 비율에서 뺀다. 줄 전체가 괄호인 메모 줄은 건너뛴다.
  - `polite`: 해요체와 습니다체 종결을 둘 다 허용한다. ~다, ~함/~됨이 ERROR, 반말로 보이는 종결(~했어, ~거든, ~할게 등)이 WARN(코드 `banmal`). 문장을 세는 방식과 쓸 수 있는 `limits`는 `formal`과 같다.
  - `plain`: 습니다체와 해요체가 ERROR, 본문 문장이 ~함/~임/~됨으로 끝나면 WARN. `>` 인용 줄과 표는 건너뛴다.
- 두 문체 모두 제목, 코드 블록, frontmatter, 따옴표 안(남의 말)은 보지 않는다.

## rules: 표현 규칙

```json
{"code": "cliche", "level": "ERROR", "words": ["열정을 가지고", "깊이 공감"], "message": "'{match}': 지원서 상투어"}
{"code": "banned", "level": "ERROR", "words": {"필자": "1인칭은 '나'"}, "message": "'{match}' → {hint}"}
{"code": "meta", "level": "WARN", "regex": "(배울 수 있었습니다|깨달았습니다)$", "on": "sentence_end"}
{"code": "opener", "level": "WARN", "regex": "^(정리하면|요약하면)", "on": "sentence_start"}
{"code": "product-case", "level": "WARN", "case": {"github": "GitHub"}, "message": "'{match}' → '{hint}'"}
```

- `code`, `level`(`ERROR` 또는 `WARN`)은 꼭 있어야 한다. 같은 `code`를 여러 규칙이 써도 된다.
- 셋 중 하나만: `words`(목록 또는 {표현: 힌트}), `regex`(Python 정규식), `case`({틀린 표기: 맞는 표기}, 영단어 경계로 찾음).
- `on`: `line`(기본, 줄 전체), `sentence_end`(문장 끝 문장부호를 뗀 문장에 search), `sentence_start`(문장 처음에 match).
- `message`: `{match}`는 찾은 표현, `{hint}`는 힌트로 바뀐다.
- `words`는 한 줄에 표현마다 한 번, `regex`는 한 줄(또는 한 문장)에 한 번, `case`는 찾을 때마다 한 번 걸린다.

## limits: 숫자 기준

없는 키는 보지 않는다. 등급을 안 쓰면 표에 적힌 기본값이다.

| 키 | 문체 | 모양 | 뜻 |
|---|---|---|---|
| `em_dash` | 모두 | `"ERROR"` 또는 `"WARN"` | 긴 줄표(—, –) |
| `bold_label` | plain | 등급 | `- **라벨:**` 목록 |
| `hedge` | plain | `{"max": 1}` | 한 문단의 추측형 끝맺음 수 (WARN) |
| `short_run` | plain | `{"run": 3, "chars": 20}` | 20자 이하 단문이 3개 연달아 (WARN) |
| `commas` | plain | `{"max": 2}` | 한 문장 쉼표 수 (WARN, 코드 `long`) |
| `signature` | plain | `{"regex", "label", "min_chars", "low", "high", "high_min_chars", "typical"}` | 말버릇 밀도(1,000자당). `min_chars` 이상일 때 `low` 미만이면 `signature`, `high_min_chars` 이상이고 `high` 초과면 `signature-high` (WARN) |
| `last_heading` | plain | `{"text": "마무리"}` | 마지막 소제목 (WARN) |
| `emoji` | plain | `{"max_lines": 1}` | 이모지가 든 줄 수 (WARN) |
| `bold` | plain | `{"max": 5}` | 굵게 쓴 횟수 (WARN) |
| `hanja` | plain | `{"max": 2}` | 한자 병기 수 (WARN) |
| `word_counts` | plain | `[{"word", "max", "code", "message"}]` | 단어별 횟수 (WARN). message에 `{word}`, `{n}` |
| `connectors` | 모두 | `{"words": [...], "max": N}` | 연결어별 횟수 (WARN). plain은 단어 앞이 공백·괄호일 때만 셈 |
| `rhythm` | 모두 | `{"min_sentences", "min", "max", "typical"}` | 문장 평균 글자 수 (WARN) |
| `long_sentence` | formal, polite | `{"max": 120}` | 한 문장 글자 수 (WARN, 코드 `long`) |
| `contrast` | formal, polite | `{"word": "아니라", "max": 3}` | 한 섹션의 대비 표현 수 (WARN) |
| `flat_run` | formal, polite | `{"run": 3}` | 이어 주는 말 없는 문장이 한 줄에 `run`개 연달아 (ERROR) |
| `linking` | formal, polite | `{"min_sentences": 8, "min_ratio", "typical"}` | 문장 안에서 두 생각을 이은 문장 비율 (ERROR) |
| `thing` | formal, polite | `{"min_chars": 300, "max_per_1000"}` | '것' 밀도 (WARN) |
| `greeting` | formal, polite | `{"text", "message"}` | 첫 본문 줄에 인사가 있는지 (WARN) |

`typical`은 코퍼스의 보통 범위(글마다 잰 값의 사분위)로, 메시지에 "내 글은 ~"로 나온다. 판정에는 `min`, `max`, `min_ratio`, `low`, `high`만 쓴다.

## 문장 잇기 판정

문장 안에 아래 중 하나가 있으면 이어진 문장으로 본다: `~는데`, `~었고/했고/됐고`, `~고,`, `~며`, `~면서`, `~지만`, `~해서`, `~아서/어서`, `~으니`, 쉼표. 문장이 `그래서`, `그런데`, `다만`, `즉`, `사실`, `이후`, `그`, `이` 같은 말로 시작하면 앞 문장을 받는 것으로 보고 `flat_run`에서 세지 않는다.
