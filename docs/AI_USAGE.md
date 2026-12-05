# AI 사용 공개

본 팀은 프로젝트 진행 중 Claude, Gemini, Codex 세 가지 AI 도구를 사용했다. 모든 출력은 팀원이 검토·검증했으며, 제출 내용의 정확성에 대한 책임은 팀에 있다.

| 도구 | 사용 기간 | 주요 용도 |
| --- | --- | --- |
| Claude Opus 5.5 (Anthropic) | 2026-12-01 ~ 12-05 | 전처리·알고리즘·실험 코드와 테스트 작성, 결과 분석, 보고서 초안·윤문 |
| Gemini Hydrogen (Google) | 2026-12-05 | 보고서 윤문, 발표 자료 제작 |
| Codex (OpenAI) | 2026-12-03 ~ 12-04 | 과제·강의 대응 검토, 저장소·문서 정리, Reservoir·Bloom 검토와 테스트 추가 |

## Claude (Anthropic)

- 작업: `src/preprocess.py`, `src/sketches.py`, `src/sampling.py`, `src/exp_*.py`, `tests/test_sketches.py`, `run_all.py` 작성, 실험 결과 해석, 보고서 초안 작성·윤문, 제출 전 코드·문서 정리.
- 검증: 스트리밍 구현과 NumPy 구현의 결과 일치 테스트, 정확한 계산과의 비교, 강의노트 대조, 수동 검토.

## Gemini (Google)

- 작업: 보고서 문장 다듬기, 발표 슬라이드 제작.
- 검증: 슬라이드와 보고서의 수치를 실험 결과 CSV와 대조.

## Codex (OpenAI)

- 2026-12-03: 과제·강의·구현 대응 검토, 기존 테스트 실행과 제공 데이터 재현 확인, README·docs 정리, 환경 기록, 다운로드 스크립트와 Git 저장소 구성.
- 2026-12-03 ~ 12-04: Reservoir 설명과 그림 범례 수정, 강의 연습문제 확인 테스트 2개(`tests/test_lecture_examples.py`) 추가. 알고리즘의 핵심 계산·실험 설정·seed는 변경하지 않음.
- 검증: 테스트 12개 통과, 전처리 배열 7개 재생성 값 일치, Reservoir 50회 재실행 CSV 일치.

## 검증 원칙

- AI가 제안한 사실·논문·수치는 원출처와 실행 결과로 확인했으며, AI를 근거로 인용하지 않았다.
- 분석 대상 사건(Claude Code 소스 노출)과 사용 도구(Claude)의 제공사가 같다. 모든 수치는 공개된 GH Archive 원본에서 계산했고 `run_all.py`로 재현할 수 있다.
