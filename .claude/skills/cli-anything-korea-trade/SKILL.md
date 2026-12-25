---
name: cli-anything-korea-trade
description: 한국 상장기업의 수출입 품목과 국가별 흐름을 분석하거나 HS·HSK 코드, 관세청 월간·잠정 통계, OpenDART 공시·재무를 조회할 때 로컬 Korea Trade CLI를 사용한다.
---

저장소 루트에서 `scripts/trade.py`로 실행한다. 이 스크립트는 `.env`의 인증키를 읽어 CLI에 넘긴다.
Windows에서는 `.venv/bin/python` 대신 `.venv\Scripts\python`을 쓴다. 먼저 `--version`을 확인한다.

```bash
trade() { .venv/bin/python scripts/trade.py "$@"; }
trade --version
trade --json hs status
trade --json invest credentials
```

키 설정 확인은 인증 성공과 별개다. OpenDART는 `.env`의 `DART_API_KEY`, 관세청·공공데이터는
`DATA_GO_KR_KEY`를 쓴다. `DATA_GO_KR_KEY`가 없으면 `monthly`, `regions`와 공공데이터 조회만
쓸 수 없다. 키 값을 출력하거나 `--param`에 넣지 않는다. 권한 오류는 서비스 단위로 확인한다.

`hs status`가 비어 있으면 품목 검색을 쓸 수 없다. 사용자가 공공데이터포털이나 관세청에서 받은
`관세청_HS부호` 엑셀 파일을 `hs import 파일경로`로 한 번 등록한다.

## 기업 수출입 분석

1. 종목코드로 `invest fetch dart-corpCode --match 종목코드`를 실행해 DART 고유번호를
   확인한다. `dart-list`로 최신 공시와 정정 여부를 조회한다. `dart-document`에
   `--param rcept_no=접수번호`를 전달하면 원문 ZIP 경로를 `sources[].path`에서 확인할 수
   있다. 공시와 공식 IR·제품 자료에서 제품군, 주요 시장, 생산 또는 유통 방식을 확인한다.
2. `hs search 품목 --leaf-only`와 `hs show 코드`로 한국 품목분류 후보를 고른다.
   `--asof YYYY-MM-DD`로 유효일을 확인한다. 결과가 잘렸으면 검색 범위를 좁히거나
   `--limit`을 조정한다. 7·8·9자리 분류를 0으로 채우지 않고 코드의 선행 0을 보존한다.
   회사의 실제 신고 코드와 통계 조회용 후보를 구분한다.
3. `monthly fetch`로 세계와 주요 상대국을 별도로 조회한다. 전년 같은 기간을 포함하고
   실제 반환 월을 확인한다. 누락 월을 0으로 채우지 않는다. 세계 합계에 국가별 값을
   더하지 않고, HS 상위·하위 범위를 중복 합산하지 않는다. 월간 값은 USD와 kg이다.
4. 회사 실적과 품목 통계를 각각 제시한다. 관세청 API의 집계에는 기업·브랜드가
   식별되지 않는다. 공장 지역이나 유통 목적지가 일치해도 기업별 통관액, 원산지,
   최종 판매, 시장점유율을 배정하지 않는다. 통계 기준월, HSK 선정 근거, 실제 확인
   범위, 미확인 사항과 공시·통계 출처를 남긴다.

## 명령 예시

```bash
trade --json hs search 기초화장용 --leaf-only
trade --json monthly fetch --hs 3304991000 --country US --start 202509 --end 202609
trade --json invest fetch dart-corpCode --match 257720
trade --json invest fetch dart-list --param corp_code=00982023 \
  --param bgn_de=20260101 --param end_de=20261109 --all-pages
```

예시 기간과 코드는 실제 요청에 맞춰 바꾼다. `--json`은 하위 명령 앞에 둔다.
분석 파일은 새 `--output` 경로에 저장한다. `--data-dir`은 원문 저장소와 HS 카탈로그
조회 위치를 함께 변경하므로 기본 카탈로그를 쓸 때 생략한다.

- **잠정치**는 `releases list/fetch --month YYYYMM --period 10` 또는 `--period 20`으로
  조회한다. 개별 기업·HS10의 일별 자료는 월간 API에서 제공되지 않는다.
- **시군구**는 `regions fetch --hs HS6 --sido 시도코드 --start YYYYMM --end YYYYMM`로 조회한다. 수출은 제조장소 기준이며 HS10보다 범위가 넓다.
- **비교·내보내기**는 `screen FILE --asof YYYYMM`과 `export FILE --output PATH`를
  사용한다. 순위의 모집단은 수집한 품목이며, 월간 개정치를 과거 시점 값으로 간주하지 않는다.
- **기타 투자 데이터**는 `invest list`와 `invest describe SERVICE_ID`로 명세를 확인한다.
  페이지형 조회는 필요에 따라 `--all-pages`를 사용하고 `returned`, `total_count`,
  `complete`를 확인한다. OpenDART 013은 조회 조건에 맞는 자료가 없는 응답이다.

자세한 설치·복구와 명령은 `tools/korea-trade-cli/README.md`,
투자 API와 공시 원문 옵션은 `tools/korea-trade-cli/docs/investment-cli.md`를 읽는다.
