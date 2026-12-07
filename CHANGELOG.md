# 바뀐 것

이 프로젝트는 [유의적 버전](https://semver.org/lang/ko/)을 따른다.

## 0.1.0 (미공개)

처음 버전.

- 스킬 6개: `prosetwin-build`, `prosetwin-write`, `prosetwin-check`, `prosetwin-review`, `prosetwin-learn`, `prosetwin-blind`
- `check.py`: 규칙 파일(`registers/<레지스터>.rules.json`)로 도는 점검기. `plain`(~다체)과 `formal`(습니다체) 두 문체
- `measure.py`: 코퍼스 측정과 규칙 초안. 점검기와 같은 측정 코드를 쓴다
- `edits.py`: 초안↔최종본 수정률과 바뀐 문장 기록
- `blind.py`: 블라인드 테스트 문단 고르기, 퀴즈, 채점
- 가상 인물 예시 팩(`examples/persona-pack`)
