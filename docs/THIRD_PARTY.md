# 방법·소프트웨어·외부 자료

## 데이터와 강의

- Ilya Grigorik, **GH Archive**, https://www.gharchive.org/ . 제공된 접근일 기록 2026-12-01(담당자 확인 필요), 웹페이지 재확인 2026-12-03. 획득 과정은 `DATA.md` 참조.
- SCE331, **DM_14-Stream Mining**, 제공 강의노트. Reservoir PDF 19~24쪽, Bloom 핵심 34~39쪽, FM 결합 52쪽. 강의자료 원본은 재배포하지 않는다.
- SCE331 프로젝트 안내·주제 아이디어·알고리즘 목록. 요구사항은 `SUBMISSION.md`에 적용했다. 원본 과제 PDF는 코드 저장소에 넣지 않는다.

## 방법 참고 문헌

제공 초안의 문헌 목록이다. 최종 보고서에서는 원문·서지를 확인하고 본문과 대응하는 IEEE 번호형 인용을 부여한다.

1. J. Leskovec, A. Rajaraman, and J. D. Ullman, *Mining of Massive Datasets*, 3rd ed., Cambridge University Press, 2020, ch. 4. 저자 자료: http://www.mmds.org/ .
2. B. H. Bloom, "Space/time trade-offs in hash coding with allowable errors," *Commun. ACM*, vol. 13, no. 7, pp. 422-426, 1970.
3. P. Flajolet and G. N. Martin, "Probabilistic counting algorithms for data base applications," *J. Comput. Syst. Sci.*, vol. 31, no. 2, pp. 182-209, 1985.
4. M. Durand and P. Flajolet, "Loglog counting of large cardinalities," in *Proc. ESA*, 2003, pp. 605-617. geometric 추가 비교의 출처이며 강의 FM과 구분한다.
5. N. Alon, Y. Matias, and M. Szegedy, "The space complexity of approximating the frequency moments," *J. Comput. Syst. Sci.*, vol. 58, no. 1, pp. 137-147, 1999.

## 소프트웨어·코드 출처

| 구성요소 | 용도 | 공식 출처 |
| --- | --- | --- |
| Python 표준 라이브러리 | JSON/gzip/CSV, 해시, 실행 관리 | https://docs.python.org/3/ |
| NumPy | 배열·난수·벡터화 | https://numpy.org/doc/ |
| Matplotlib | 그림 | https://matplotlib.org/stable/ |
| curl | 원본 다운로드 | https://curl.se/docs/ |

요구 버전은 `requirements.txt`, 후속 로컬 검증 버전은 `requirements-tested.txt` 참조. 최초 작성자는 별도 스트림 마이닝 라이브러리 없이 구현했다고 설명했다. 생성 경위 및 외부 코드 복사·수정 여부는 작성자가 확인하여 실제 파일·원문 URL·라이선스·수정 내역을 추가해야 한다. AI 지원은 `AI_USAGE.md`에 공개한다.

팀 코드의 별도 배포 라이선스는 아직 지정하지 않았다. 제3자 소프트웨어·데이터·강의자료의 권리는 원출처 조건을 따른다.
