# 데이터 출처와 재현

## 출처와 획득

제공자: Ilya Grigorik / [GH Archive](https://www.gharchive.org/). GitHub 공개 이벤트의 시간별 gzip JSON Lines를 사용한다. 2026-03-31의 0~23시, 2026-04-01의 0~11시(UTC), 총 36개이며 URL은 `https://data.gharchive.org/YYYY-MM-DD-H.json.gz` 형식이다.

제공된 최초 README의 접근일은 2026-12-01로 적혀 있으므로 다운로드 담당자의 실제 기록과 대조해야 한다. 출처 웹페이지·제공 파일 재확인일은 2026-12-03이다. 합계 1,425,574,509 bytes. `data/raw_manifest.csv`의 SHA-256은 팀이 제공한 파일로 계산한 값이며 제공자의 인증값은 아니다.

저장소 최상위에서 Windows는 `powershell -ExecutionPolicy Bypass -File .\download_data.ps1`, macOS/Linux는 `bash download_data.sh`를 실행한다. 원본은 `data/raw/`에 저장한다. 이미 같은 이름의 파일이 있으면 건너뛴다. 크기·해시를 manifest와 대조하여 동일한 분석 파일인지 확인한다.

## 사용 필드·전처리

1. 파일명 기준으로 정렬하여 JSON 이벤트를 읽는다.
2. `created_at`, `type`, `actor.login`, `repo.id`, `repo.name`, 이벤트 `id`를 추출한다. 필드를 해석할 수 없는 193줄은 제외한다.
3. `(timestamp, event id)` 기준으로 파일 내·전체 이벤트를 정렬한다. 별도 이벤트 ID 중복 제거 단계는 없다.
4. 계정명·숫자 저장소 ID를 연속 정수로 인코딩한다. 저장소 이름이 바뀌어도 `repo.id`로 같은 저장소를 유지하고 가장 최근 시각의 이름을 표시한다. 이름 변경 관측 저장소는 4,314개다.
5. 계정명에 `blake2b` 64-bit 안정 해시를 적용한다. 유한 해시의 이론적인 충돌 가능성은 남는다.
6. `actor.login`이 `[bot]`으로 끝나면 bot으로 표시한다. 이는 이름 규칙을 이용한 휴리스틱이다.
7. `data/processed/stream.npz`, `actors.txt.gz`, `repos.txt.gz`, `results/tables/data_summary.csv`를 생성한다.

전처리·실험 드라이버는 전체 데이터를 배열로 로딩하는 **오프라인 평가 환경**이다. 개별 알고리즘 상태의 메모리와 프로그램 전체 메모리를 구분한다.

## 표본·한계

| 항목 | 값 |
| --- | ---: |
| 정제 후 이벤트 | 5,681,201 |
| 고유 계정명 (`actor.login`) | 1,015,378 |
| 고유 저장소 (`repo.id`) | 1,375,639 |
| `[bot]` 고유 계정명 | 3,362 |
| 해당 계정의 이벤트 | 1,116,282 |
| WatchEvent + ForkEvent | 128,474 |

유형별 통계는 `results/tables/data_summary.csv` 참조. Reservoir의 bot 비율은 **이벤트 중 bot 이벤트 비율**이다. WatchEvent는 star 이벤트로 취급한다. 계정명 수는 실제 사람 수가 아니며 계정명 변경·복수 계정·자동화의 영향을 받는다. 공개 이벤트는 GitHub의 모든 활동을 빠짐없이 대표하지 않는다. 사건과 동시 발생한 변화가 사건의 인과 효과나 저장소 내용의 진위를 증명하지는 않는다. 악성/정상 정답 label은 없다.

## 이용 조건

원본·전처리 데이터는 Git에서 제외하고 원출처에서 획득한다. GH Archive 코드·웹사이트의 라이선스가 이벤트 안의 제3자 자료 전체에 동일하게 적용된다고 해석하지 않는다. payload의 본문·누출 소스코드는 저장소에 포함하지 않는다.

- https://www.gharchive.org/
- https://github.com/igrigorik/gharchive.org
- https://docs.github.com/en/site-policy/github-terms/github-terms-of-service
