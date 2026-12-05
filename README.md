# GitHub 공개 활동 로그의 스트림 마이닝

## 팀 소개

SCE331 Data Mining 프로젝트 팀 G08. GH Archive의 GitHub 공개 활동 로그에 스트림 마이닝 알고리즘을 적용하고, 추정 결과를 전체 데이터의 정확한 집계값과 비교한다.

| 이름 | 학번 | 담당 |
| --- | --- | --- |
| 이주현 | 202126924 | Reservoir sampling, Bloom filter의 이론/구현 및 검증 결과 검토, PPT/대본 초안 작성 |
| 김성범 | 202126870 | 데이터 수집, Flajolet-Martin 이론, 구현, 검증 결과 검토, 보고서 검수, PPT/대본 검토 및 수정 |
| 안지훈 | 202126833 | AMS, Decaying Window의 이론 및 검증 결과 검토, 발표영상 제작 |

## 사용 알고리즘

| 알고리즘 | 프로젝트에서의 역할 | 실험 코드 |
| --- | --- | --- |
| Reservoir sampling (Algorithm R) | 표본으로 이벤트 유형·bot 이벤트 비율 추정 | `src/exp_sampling.py` |
| Bloom filter | 계정의 첫 등장 여부 판정 | `src/exp_bloom.py` |
| Flajolet-Martin | 시간별 고유 계정 수 추정 | `src/exp_fm.py` |
| AMS | 저장소별 활동의 2차 빈도 모멘트(F2) 추정 | `src/exp_ams.py` |
| Exponentially decaying window | 최근 star/fork 이벤트에 기반한 저장소 관심 순위 추적 | `src/exp_trending.py` |

각 실험의 파라미터, 난수 seed, baseline과 평가 지표는 해당 실험 코드에 정의되어 있다.

## 레포지토리 구조

```text
datamining-G08/
├── README.md
├── requirements.txt           패키지 요구사항
├── requirements-tested.txt    검증에 사용한 패키지 버전
├── download_data.ps1          Windows 데이터 다운로드
├── download_data.sh           macOS/Linux 데이터 다운로드
├── run_all.py                 전처리·테스트·전체 실험 실행
├── src/
│   ├── preprocess.py          원본 데이터 전처리
│   ├── common.py              데이터 로딩·그림 설정
│   ├── sampling.py            Reservoir sampling 구현
│   ├── sketches.py            Bloom·FM·AMS·decaying window 구현
│   └── exp_*.py               알고리즘별 평가·결과 생성
├── tests/                     구현 검증
├── data/
│   ├── raw_manifest.csv       원본 파일 URL·크기·SHA-256
│   ├── raw/                   다운로드한 원본 (Git 제외)
│   └── processed/             전처리 결과 (Git 제외)
├── results/
│   ├── tables/                결과 CSV
│   └── figures/               결과 그래프
└── docs/                      데이터·출처·AI 사용
```

보조 문서: [데이터 출처 및 전처리](docs/DATA.md) · [외부 자료 출처](docs/THIRD_PARTY.md) · [AI 사용 내역](docs/AI_USAGE.md).

## 다른 컴퓨터에서 실험 재현

### 1. 준비 및 저장소 복제

Git과 Python 3.10 이상을 설치한다. 공개 저장소이므로 누구나 아래 명령으로 복제할 수 있다.

```text
git clone https://github.com/juhyun302/datamining-G08.git
cd datamining-G08
```

이후 명령은 모두 복제한 `datamining-G08` 폴더에서 실행한다. 검증 환경은 Windows, Python 3.10.7, NumPy 2.2.6, Matplotlib 3.10.3이다.

### 2. 환경 구성·데이터 다운로드·실험 실행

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

다운로드 스크립트는 2026-03-31 00시부터 2026-04-01 11시까지(UTC)의 GH Archive 원본 36개, 약 1.43GB를 받는다. 이미 있는 파일은 건너뛴다. 전처리 파일·작업 메모리가 추가로 필요하며, 전체 데이터는 전처리와 오프라인 평가 과정에서 메모리에 로딩된다.

### 3. 실행 결과 확인

`run_all.py`는 전처리 → 테스트 → Reservoir → Bloom → FM → AMS → decaying window 순서로 실행한다. 전처리 파일은 `data/processed/`, 결과 표는 `results/tables/`, 그래프는 `results/figures/`에 생성된다.

다운로드를 제외한 기존 검증 환경의 전체 실행 시간은 약 10분이다. 컴퓨터 사양에 따라 달라지며, 재실행하면 같은 이름의 결과 파일이 갱신된다.
