# 바뀐 것

이 프로젝트는 [유의적 버전](https://semver.org/lang/ko/)을 따른다.

## 0.3.0 (미공개)

해요체를 세 번째 문체로 넣었다.

- `check.py`: `style: polite`. 해요체와 습니다체 끝맺음을 허용하고(인사·감사는 습니다체로 쓰는 경우가 많아서), ~다·~함은 ERROR, 반말로 보이는 끝맺음은 WARN(`banmal`)
- `measure.py`: 해요체 규칙 초안. 숫자 기준은 습니다체와 같다
- `intake.py`: 해요체와 습니다체를 합쳐 80%고 해요체가 있으면 해요체 글. `mail`·`message`·`blog`는 해요체도 받고, 새 레지스터의 문체는 넣는 글에서 정한다
- 보류는 반말, 음슴체, 채팅, ~다체와 습니다체가 섞인 글
- 예시 팩에 `message` 레지스터(해요체) 3편
- `intake.py scan --pack`: 팩의 레지스터 문체를 보고 `fits`를 낸다. 같은 용도가 다른 문체로 이미 있으면 `message-polite`처럼 새 레지스터를 제안한다
- 습니다체·~다체 점검 결과는 그대로다

## 0.2.0 (미공개)

팩 만들기에 분류·확인 단계를 넣었다.

- `intake.py`: 글마다 답장 인용과 서명을 떼고 문체 비율과 문장·글자 수를 잰다(`scan`). 승인된 글만 뗀 본문으로 코퍼스에 넣고(`add`), 지원하지 않는 종류의 내 글은 `held.md`에 경로와 이유만 적는다(`hold`)
- `prosetwin-build`: 분류안을 분석 페이지(게시 도구가 있을 때)나 인터뷰로 확인받고, 측정 결과도 같은 방식으로 승인받는다
- 지원하는 레지스터를 `apply`, `mail`, `message`, `blog` 넷으로 정했다. 해요체·반말·채팅·문체가 섞인 글은 보류, AI 초안·받은 메일은 빼기
- `pack.json` 레지스터에 `about`, `use_for`. 쓰기·점검·검토가 대화에서 레지스터를 고를 때 읽는다. JSON 호출과 `check.py --register`는 그대로
- 분류 단계 예시 소스 `examples/inbox`

## 0.1.0 (미공개)

처음 버전.

- 스킬 6개: `prosetwin-build`, `prosetwin-write`, `prosetwin-check`, `prosetwin-review`, `prosetwin-learn`, `prosetwin-blind`
- `check.py`: 규칙 파일(`registers/<레지스터>.rules.json`)로 도는 점검기. `plain`(~다체)과 `formal`(습니다체) 두 문체
- `measure.py`: 코퍼스 측정과 규칙 초안. 점검기와 같은 측정 코드를 쓴다
- `edits.py`: 초안↔최종본 수정률과 바뀐 문장 기록
- `blind.py`: 블라인드 테스트 문단 고르기, 퀴즈, 채점
- 가상 인물 예시 팩(`examples/persona-pack`)
