# GitHub 공개 활동 로그의 스트림 마이닝

SCE331 Data Mining 팀 프로젝트 · datamining-G08

GH Archive의 공개 이벤트 5,681,201건을 시간순으로 재생하여 이벤트 구성, 새 계정의 등장, 고유 계정 수, 저장소별 활동 집중도와 관심 순위 변화를 추정한다. 각 추정치를 전체 관측 데이터로 계산한 정확한 값과 비교한다. 주제 아이디어 **4-C Integrated Stream Dashboard**를 GitHub 이벤트에 적용한 구성이다.

**현재는 작업 중인 저장소이다.** 제공된 구현·실험 결과와 보고서 초안을 보관한다. 전처리와 실험 드라이버는 전체 배열을 메모리에 올리는 오프라인 평가 환경이다. 개별 알고리즘의 작은 상태와 프로그램 전체 메모리를 구분한다. [제출 점검표](docs/SUBMISSION.md)의 미완료 항목을 제출 전에 처리해야 한다.

## Team

| 팀원 | 이름 / 학번 | 담당 및 기여 |
| --- | --- | --- |
| 1 | 작성 필요 | Reservoir sampling, Bloom filter 검토·보고서 담당 예정 |
| 2 | 작성 필요 | 실제 담당 및 기여 작성 필요 |
| 3 | 작성 필요 | 실제 담당 및 기여 작성 필요 |

실제 팀 번호의 공식 표기, 3명 전원의 이름·학번·기여는 팀에서 확인하여 채운다.

## Repository layout

```text
README.md                   개요·환경·실행 순서
requirements.txt            패키지 요구사항
requirements-tested.txt     로컬 검증 환경의 패키지 버전
download_data.ps1 / .sh     원본 다운로드
run_all.py                  전처리 -> 테스트 -> 5개 실험
src/
  preprocess.py             JSON -> 시간순 정수 배열
  common.py                 데이터 로딩·그림 설정
  sampling.py               Reservoir sampling 구현
  sketches.py               Bloom, FM, AMS, decaying window와 baseline
  exp_sampling.py           이벤트 유형·bot 이벤트 비율
  exp_bloom.py              첫 등장 계정 판정
  exp_fm.py                 고유 계정 수 추정
  exp_ams.py                저장소 활동 F2 추정
  exp_trending.py           관심 순위 변화
tests/                      구현 일치·정확성 검사
data/raw_manifest.csv       원본 36개의 URL·크기·SHA-256
data/raw/                   원본 (Git 제외)
data/processed/             재생성할 중간 파일 (Git 제외)
results/tables/             결과 CSV 20개
results/figures/            결과 PNG 9개
report/                    이전·최신 보고서 초안과 상태 안내
docs/DATA.md                출처·획득·전처리·한계
docs/AI_USAGE.md            AI 사용 내역
docs/THIRD_PARTY.md         방법·소프트웨어·외부 자료 출처
docs/SUBMISSION.md          과제 대응 및 제출 점검표
```

## Environment / setup

Python 3.10 이상. 2026-12-03 로컬 검증 환경은 Windows, **Python 3.10.7 / NumPy 2.2.6 / Matplotlib 3.10.3**이다. 최초 결과 생성자의 사양·버전은 별도 확인하여 보고서에 기록한다.

명령은 모두 이 README가 있는 저장소 최상위에서 실행한다.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-tested.txt
powershell -ExecutionPolicy Bypass -File .\download_data.ps1
.\.venv\Scripts\python.exe run_all.py
```

macOS / Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-tested.txt
bash download_data.sh
.venv/bin/python run_all.py
```

버전 고정 없이 설치하려면 `requirements.txt`를 사용한다. 원본은 약 **1.43GB**이며 중간 파일·실험 메모리가 추가로 필요하다. 다운로드를 제외한 로컬 전체 재현은 약 10분이었고 하드웨어에 따라 달라진다. 재실행하면 같은 이름의 결과 CSV·PNG가 갱신된다. 처리 속도·Python 객체 메모리는 환경 의존적이다.

## Data sources and acquisition

- 제공자: Ilya Grigorik / [GH Archive](https://www.gharchive.org/). GitHub 공개 이벤트의 시간별 gzip JSON.
- 범위: **2026-03-31 00:00:00 ~ 2026-04-01 11:59:59 UTC**, 36시간.
- 파일: `2026-03-31-0.json.gz` ~ `2026-03-31-23.json.gz`, `2026-04-01-0.json.gz` ~ `2026-04-01-11.json.gz`.
- 제공된 최초 README의 접근일: 2026-12-01. 다운로드 담당자의 기록과 대조할 것. 출처 웹페이지 재확인일: 2026-12-03.
- 36개 원본 합계 **1,425,574,509 bytes**. [manifest](data/raw_manifest.csv)에 개별 URL·크기·SHA-256을 기록했다.
- 사용 필드: `created_at`, `type`, `actor.login`, `repo.id`, 표시용 `repo.name`, 정렬용 이벤트 `id`. 소스코드·본문은 분석하지 않는다.
- 정제 후 이벤트 5,681,201건, 고유 계정명 1,015,378개, 고유 저장소 1,375,639개. 해석할 수 없어 제외한 줄 193개.

원본·중간 파일은 Git에 넣지 않고 원출처에서 받는다. 전처리·변수·이용 조건은 [DATA.md](docs/DATA.md) 참조. 계정명 수는 실제 사람 수가 아니다.

## Algorithms / evaluation

| 알고리즘 | 역할 | Baseline | 지표·주요 설정 |
| --- | --- | --- | --- |
| Reservoir sampling (Algorithm R) | 유형·bot 이벤트 비율 추정 | 정확한 비율, 처음 k개 | 절대오차(pp); k=100/1,000/10,000/100,000, 50회 |
| Bloom filter | 첫 등장 계정 판정 | 정확한 set, k=1 | 신규 계정 조건부 FPR; 1~16 bits/계정, 해시 1~10개, seed 3개 |
| Flajolet-Martin | 시간별 고유 계정 수 | 시간별 정확한 set | 평균 절대상대오차; 해시 8~512개, seed 10개, 그룹 크기 비교 |
| AMS | F2 = sum(count²) | 정확한 빈도 카운터 | 평균 절대상대오차; 변수 10~10,000개, 설정별 50회 |
| Exponentially decaying window | 최근 star/fork 관심 순위 | 정확한 감쇠 점수, 누적·sliding count | top-10 일치율·진입 지연·상태 수, 감쇠·가지치기 비교 |

미래 예측 문제가 아니라 같은 시간순 스트림의 정확한 집계값을 정답으로 삼는 근사 오차 평가다. 정확 집계는 평가용이다. Bloom의 용량은 이 오프라인 실험에서 확인한 전체 고유 계정 수로 정했으며 운영 상황에는 별도 용량 계획이 필요하다. 알고리즘 개수·강의 대응은 [SUBMISSION.md](docs/SUBMISSION.md)를 참고한다.

### Exact commands / settings

아래 `python`을 위 가상환경의 Python 경로로 바꿔 실행할 수 있다.

```text
python src/preprocess.py
python tests/test_sketches.py
python tests/test_sampling.py
python src/exp_sampling.py
python src/exp_bloom.py
python src/exp_fm.py
python src/exp_ams.py
python src/exp_trending.py
```

전처리 출력은 `data/processed/stream.npz`, `actors.txt.gz`, `repos.txt.gz`, `results/tables/data_summary.csv`다. 각 실험의 출력 목록은 해당 `src/exp_*.py` 상단에 있다. 설정은 코드의 전역 상수이며 비공개 설정은 없다.

- Reservoir: `np.random.default_rng(1000 + trial)`, trial=0~49. 같은 trial에서 k 간 난수를 공유한다.
- Bloom: seeds 0, 1, 2.
- FM: seeds 0~9, 기본 그룹 크기 8. 강의 결합은 **그룹별 중앙값 -> 중앙값들의 평균**. 추가 geometric 방식은 강의 방식과 구분한다.
- AMS: 각 스트림에서 `np.random.default_rng(0)`, 그룹 5개. 길이 n을 아는 기본형을 오프라인 평가한다.
- Decaying window: 난수 없음. 감쇠율·조회·가지치기 간격은 `src/exp_trending.py` 참조. 실험별 가지치기 주기가 다르므로 비교 시 명시한다.

## Main results and limitations

제공 CSV의 요약이다. 수치 재현 성공이 설계·해석의 모든 문제를 해결하지는 않는다.

| 실험 | 결과 |
| --- | --- |
| Reservoir | k=10,000에서 유형별 비율 평균 절대오차 약 0.087 pp, bot 이벤트 비율 약 0.311 pp (50회 평균). |
| Bloom | 8 bits/계정, k=6의 관측 구간 평균 FPR 약 0.405% (seed 3개 평균). 최종 시점 이론 FPR 약 2.16%와 시점이 다르다. |
| FM | 해시 256개·그룹 크기 8인 강의 방식의 평균 절대상대오차 약 28.7%. 그룹 크기 32는 약 11.7%. |
| AMS | 전체 이벤트에서 변수 1,000개일 때 평균 절대상대오차 약 13.7%, 10,000개일 때 약 5.3%. 길이가 다른 스트림의 원시 F2 비교에 주의한다. |
| Decaying window | 순위·가지치기 결과를 비교했다. 현재 메모리 표에는 시간 필드 누락·peak 측정 문제가 있어 메모리 우위 결론은 수정이 필요하다. |

논리적 상태 크기와 Python 실제 메모리, 전체 데이터·정답 계산 비용을 구분한다. 관측만으로 특정 사건의 인과 효과, 사람 수, 악성 여부를 확정하지 않는다. 제출 전 수정 항목은 [점검표](docs/SUBMISSION.md)에 있다.

## References / external code / AI use

- 방법·소프트웨어·데이터 출처: [THIRD_PARTY.md](docs/THIRD_PARTY.md).
- 최초 구현의 Claude 사용과 후속 Codex 검토·저장소 정리: [AI_USAGE.md](docs/AI_USAGE.md). 미확인 모델·날짜는 임의로 기재하지 않는다.
- 최초 작성자는 별도 스트림 마이닝 패키지 없이 Python/NumPy로 구현했다고 설명했다. 외부 코드 재사용 여부·라이선스는 작성자가 확인해야 한다.

## GitHub access / submission version

저장소: **https://github.com/juhyun302/datamining-G08**

팀원은 나중에 `Settings -> Collaborators -> Add people`에서 초대할 수 있다. 비공개 제출 시 교수 계정 **`leesael` 또는 `sael@ajou.ac.kr`**에 권한을 부여하고 접근을 확인한다.

최종 코드·결과를 확정하고 push한 뒤 `git rev-parse HEAD`로 얻은 **전체 commit hash**를 보고서에 기재한다. 현재 첫 커밋을 최종 제출 버전으로 자동 간주하지 않으며 이후 수정 시 보고서의 SHA도 맞춘다.
