# SCE331 제출 점검표

제공된 프로젝트 안내·주제 아이디어·알고리즘 목록을 현재 작업에 적용했다. 이 점검표는 교수자의 별도 승인을 뜻하지 않는다.

## 제출물

| 항목 | 기한(KST) | 형식·위치 |
| --- | --- | --- |
| 보고서 | 2026-12-05 23:55 | Blackboard, `Team#_Report.pdf` |
| GitHub | 2026-12-05 23:55 | Blackboard에 URL; 보고서에 URL·전체 commit SHA |
| 발표 | 2026-12-05 23:55 | 지정 Drive, `Team#_Presentation.mp4`, 최대 5분·30MB |
| 개인 동료 평가 | 2026-12-24 23:55 | 배정 발표 7~10개, 지정 Form |

`#`는 실제 팀 번호로 바꾼다. 저장소명 `datamining-G08`과 수업의 공식 팀·파일명 표기를 대조한다. 보고서 22%, 발표 6%, 동료 평가 2%. GitHub는 보고서 평가에 포함된다.

## 과제와 저장소 대응

| 요구사항 | 위치 | 남은 일 |
| --- | --- | --- |
| 제목·팀·문제·구조 | `README.md` | 3명 이름·학번·실제 기여 |
| 데이터 획득·정제 | `docs/DATA.md`, 다운로드 스크립트, `src/preprocess.py` | 최초 접근일 확인 |
| 환경·설정·seed·실행 | `requirements*.txt`, README, 코드 상수, `run_all.py` | 원 실험 환경 확인 |
| 알고리즘·평가·결과 생성 | `src/`, `tests/`, `results/` | 아래 정확성 문제 수정 |
| 인용·외부 코드 | `docs/THIRD_PARTY.md` | 문헌·실제 재사용 확인 |
| AI 사용 공개 | `docs/AI_USAGE.md` | 실제 도구·모델·기간 및 보고서 일치 |
| 접근 가능한 제출 버전 | GitHub | 교수 접근·최종 SHA 확인 |

## 알고리즘 요건

서로 다른 주요 수업 알고리즘 **최소 3개**, 각각 강의 **최소 5슬라이드**가 필요하다. 파라미터·seed·라이브러리만 다르면 별개로 세지 않는다. transformations/feature engineering/sampling은 합쳐 최대 1개다.

현재 5개 구현: Reservoir sampling, Bloom filter, Flajolet-Martin, AMS, exponentially decaying window. 강의 PDF 기준 Reservoir **19~24쪽(6쪽)**, Bloom 핵심 **34~39쪽(6쪽)**이다. FM은 40~52쪽 범위, AMS 55~67쪽 범위, decaying window 70~76쪽 범위에서 해당 내용을 대조한다. 각 알고리즘의 역할·가정·구현·평가를 설명한다. FM 결합은 강의 52쪽의 그룹별 중앙값 -> 평균이다. AMS는 n을 아는 기본형의 오프라인 평가임을 밝힌다.

## 제출 전 정확성 수정

현재 저장소 구성에서는 알고리즘 코드·제공 CSV/PNG를 바꾸지 않았다. 재현 성공과 별도로 다음을 처리한다.

- [ ] `exp_trending.py`의 peak는 조회 지점에서의 최고 항목 수다. 실제 모든 업데이트의 peak와 구분하거나 재측정한다.
- [ ] decaying-window 메모리에 `last_update` 시간 필드를 포함한다. 논리적 상태·Python 객체·전체 평가 배열 비용을 구분한다. 수정 전 표로 sliding-window 대비 메모리 우위를 단정하지 않는다.
- [ ] 실험별 가지치기 주기와 baseline 시작 시점 차이를 명시한다. 00시/09시 시작 누적 비교 결과를 구분한다.
- [ ] Bloom 평균 FPR 약 0.405%와 최종 시점 이론값 약 2.16%의 분모·시점을 구분한다. 전체 고유 수를 미리 알아 용량을 정한 가정을 유지한다.
- [ ] Reservoir는 이벤트 균일 표본이다. 사용자 균일 표본이나 bot 사용자 비율로 설명하지 않는다. n < k이면 모두 유지한다.
- [ ] FM의 남는 편향·그룹 크기 영향을 공개하고 해시 수 증가가 모든 오차를 없앤다고 결론 내리지 않는다.
- [ ] AMS에서 원시 F2, F2/n, F2/n²를 구분한다. 서로 다른 스트림 길이에서 기존 '4배 집중' 주장을 재사용하지 않는다.
- [ ] 계정명 수를 실제 인원수로 단정하지 않는다. 사건의 인과 효과·유출 진위·악성 여부 등은 이벤트만으로 확정하지 말고 독립 출처로 확인한다.

## 보고서

- [ ] **8~10페이지**, 10pt, 줄 간격 1.5. 영문 Times New Roman, 한글 지원 글꼴 일관성. 최신 제공 v2는 Word 기준 14페이지이므로 축약 필요.
- [ ] 제목·팀 번호·3명 이름/학번·GitHub URL·**전체 commit SHA**.
- [ ] Abstract 1~2문단, 그림·인용 없이 독립적 요약.
- [ ] Introduction: 문제·동기·목표·범위·선행연구.
- [ ] Data acquisition and preprocessing: 출처·접근일·크기·변수·정제·한계.
- [ ] Methods: pipeline·각 알고리즘 메커니즘·가정·설정·구현.
- [ ] Experimental design and evaluation: baseline·지표·반복·설정 선택·환경. 이 과제에 맞는 정확 집계 대조 절차.
- [ ] Results and discussion: 각 알고리즘 정량 결과·그림·해석·기대 미달 결과.
- [ ] Conclusion and limitations: 근거에 맞는 결론·한계·후속 작업·3명 전원 기여.
- [ ] References: IEEE 번호형, 본문과 일치, 데이터·방법·소프트웨어·외부 코드 출처.
- [ ] AI-use disclosure: 실제 도구·모델(확인 가능 시)·날짜·파일·작업·검증. 저장소와 일치.

## GitHub·팀원 초대

팀원은 나중에 `Settings -> Collaborators -> Add people`에서 ID/이메일로 초대한다. 상대가 수락하면 협업할 수 있다.

- [ ] 비공개 제출 시 **`leesael` 또는 `sael@ajou.ac.kr`**을 collaborator로 추가하고 접근을 확인한다.
- [ ] 원본·전처리 데이터는 Git 제외, 다운로드·재현 안내 포함.
- [ ] 최종 코드·결과 commit/push 후 `git rev-parse HEAD`의 전체 SHA를 보고서에 기재한다.
- [ ] 이후 수정 시 보고서의 SHA도 제출할 버전과 맞춘다.
- [ ] Blackboard·보고서 URL과 GitHub 실제 버전이 일치한다.

## 발표

- [ ] 최대 5분·30MB, 정상 재생, 문제·데이터·방법·평가·결과·한계 포함.
- [ ] 수/금 분반 영어, 화/금 분반 한국어 안내를 실제 분반과 대조.
- [ ] 실제 팀 번호 형식 MP4를 지정 Drive에 제출.
- [ ] 개인별 동료 평가도 기한 안에 완료.
