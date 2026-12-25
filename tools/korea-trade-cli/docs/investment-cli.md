# 투자 데이터 CLI

`cli-anything-korea-trade` 0.3.0의 `invest` 명령으로 승인받은 공공데이터포털 6개
API(15개 조회 기능)와 OpenDART 공식 개발가이드 6개 그룹(85개 조회 기능)을 호출한다.
공식 명세 스냅샷: 2026-10-21. 모든 외부 요청은 GET이다.

## 인증

```bash
cli-anything-korea-trade invest credentials
```

키 값은 표시하지 않는다. `--key-file` 명시 → 환경변수 → 기본 파일 순서로 찾는다.

| 제공기관 | 환경변수 | 기본 파일 |
|---|---|---|
| 공공데이터포털 | `DATA_GO_KR_KEY` | `~/.config/korea-trade/api.key` |
| OpenDART | `DART_API_KEY` | `~/.config/korea-trade/dart.key` |

키 파일은 사용자 전용 권한(0600)을 권장한다. `invest credentials`는 설정 유무와 출처만 표시한다.
키를 `--param`에 넣지 않는다.

## 검색과 사용법

```bash
cli-anything-korea-trade invest list
cli-anything-korea-trade invest list 배당
cli-anything-korea-trade invest list --provider data-go-kr
cli-anything-korea-trade invest describe factories
cli-anything-korea-trade invest describe dart-fnlttSinglAcntAll
```

각 조회의 공식 필드명과 필수 인자는 `describe`에서 확인한다. `--param 이름=값`을
반복 지정한다. `--json`은 최상위 옵션이며 출력과 오류를 기계 처리할 때 쓴다.
코드 앞의 0을 유지하고, 날짜는 YYYYMMDD로 입력한다.

## 기본 사용 예시

어느 폴더에서도 실행할 수 있다. 아래 상대 출력 경로는 현재 폴더에 저장된다.

```bash
# 삼성전자 공장: 회사명은 검색 조건이며 상장사 식별을 보증하지 않는다.
cli-anything-korea-trade invest fetch factories \
  --param cmpnyNm=삼성전자 --all-pages --output factories.json

# 종목코드와 법인등록번호 확인
cli-anything-korea-trade invest fetch listings \
  --param itmsNm=삼성전자 --param basDt=20261019 --output listings.json

# 기업 개요 / 계열회사 / 연결대상 종속기업
cli-anything-korea-trade invest fetch company --param crno=1301110006246 --all-pages
cli-anything-korea-trade invest fetch company-affiliates \
  --param crno=1301110006246 --param basDt=20261019 --all-pages
cli-anything-korea-trade invest fetch company-subsidiaries \
  --param crno=1301110006246 --param basDt=20261019 --all-pages

# 재무: 요약 / 재무상태표 / 손익계산서
cli-anything-korea-trade invest fetch financial-summary \
  --param crno=1301110006246 --param bizYear=2025 --all-pages --output financial.json
cli-anything-korea-trade invest fetch financial-balance \
  --param crno=1301110006246 --param bizYear=2025 --all-pages
cli-anything-korea-trade invest fetch financial-income \
  --param crno=1301110006246 --param bizYear=2025 --all-pages

# 일별 시세와 배당 이력
cli-anything-korea-trade invest fetch prices --param itmsNm=삼성전자 \
  --param beginBasDt=20261001 --param endBasDt=20261019 --all-pages --output prices.json
cli-anything-korea-trade invest fetch dividends \
  --param crno=1301110006246 --all-pages --output dividends.json

# DART 고유번호 검색: 종목코드/고유번호 일치 또는 회사명 부분일치
cli-anything-korea-trade invest fetch dart-corpCode --match 005930 --output dart-code.json
cli-anything-korea-trade invest fetch dart-company --param corp_code=00126380

# 접수일 기준 공시 검색; 결과 rcept_no를 원문 다운로드에 사용
cli-anything-korea-trade invest fetch dart-list --param corp_code=00126380 \
  --param bgn_de=20260101 --param end_de=20261020 --all-pages --output disclosures.json

# 2025 사업보고서 연결 전체 재무제표. OFS는 별도 재무제표
cli-anything-korea-trade invest fetch dart-fnlttSinglAcntAll \
  --param corp_code=00126380 --param bsns_year=2025 \
  --param reprt_code=11011 --param fs_div=CFS --output dart-financial.json

# 조회 결과 내보내기
cli-anything-korea-trade export dart-financial.json --output dart-financial.xlsx
cli-anything-korea-trade export prices.json --output prices.csv
```

보고서코드: 11011 사업, 11012 반기, 11013 1분기, 11014 3분기.
DART 금액은 누적/분기와 연결/별도 구분을 포함한 원문 그대로이며 자동 분기 환산하지 않는다.

## 나머지 기능

| 서비스 ID | 기능 |
|---|---|
| `factories-estate` | 산업단지명(`irsttNm`)으로 공장 목록 |
| `factory` | 공장관리번호(`fctryManageNo`)로 공장 상세 |
| `prices-securities` | 수익증권 시세 |
| `prices-rights` | 신주인수권증권 시세 |
| `prices-certificates` | 신주인수권증서 시세 |
| `dart-*` | 공시검색·기업개황·정기보고서·지분·주요사항·증권신고서 |

OpenDART 전체 85개는 `invest list --provider dart`로 확인한다. 공식 endpoint 이름을
그대로 ID에 사용한다. 예: `dart-alotMatter` 배당, `dart-empSttus` 직원,
`dart-majorstock` 대량보유, `dart-elestock` 임원·주요주주 소유보고.
주요사항보고서와 증권신고서도 별도 재구현 없이 같은 `fetch`로 조회한다.
중첩된 증권신고서 응답은 `rows` 내부의 원래 계층을 유지한다.

공시원문 ZIP은 다음 형식으로 내려받는다. `접수번호` 자리에 `dart-list`에서 얻은
14자리 `rcept_no`를 넣는다.

```bash
cli-anything-korea-trade invest fetch dart-document \
  --param rcept_no=접수번호 --download report.zip --output report-source.json
```

`dart-fnlttXbrl`도 `describe`로 필요한 인자를 확인한 뒤 `--download`를 사용한다.
ZIP은 자동 해제하지 않으며 CRC를 검사한다. `--download`를 생략해도 해시 원문 저장소에
보관하며 JSON `sources[].path`로 찾는다. `--match`는 고유번호 ZIP 검색 전용이다.

## 결과와 한계

- 기본 1페이지: `returned`, `total_count`, `complete`로 잘림 여부를 확인한다.
  `--all-pages`는 전체를 수집하며 기본 최대 100페이지다. 초과 시 성공 JSON을 만들지 않고
  오류로 종료한다. 범위를 좁히거나 `--max-pages`를 명시한다.
- `--page-size` 기본 100, 공공데이터 최대 1000, OpenDART 최대 100.
  서비스가 실제 반환한 페이지 크기와 전체 건수로 수집을 검증한다.
- 실패한 요청은 자동 재시도하지 않는다. API 오류는 종료 코드 2로 반환한다.
  OpenDART 013은 조회 조건에 맞는 자료 없음으로 정상 빈 결과를 반환하고 상태를 남긴다.
- XML/JSON 원문, SHA-256, 인증키를 제거한 조회 조건·수집 시각을 기록한다.
  `complete=true`는 해당 응답 전체 수집 여부이며, 경제적 데이터의 완전성을 뜻하지 않는다.
- 금액·코드·단위·기준일은 원문을 보존한다. 금융위원회 시세는 다음 영업일 오후 1시 이후
  갱신하는 일별 자료다. 수정주가나 배당 포함 수익률로 간주하지 않는다.
- 정정 공시와 통계 개정이 반영될 수 있다. 현재 응답으로 과거 시점 백테스트를 확정하지 않는다.
- 지역별 수출과 공장 주소가 일치해도 해당 기업의 수출 실적이라고 단정하지 않는다.
- KRX 상장종목·시세는 공공누리 4유형, 배당은 2유형이다. 원천데이터의 상업적 이용과
  재배포 조건은 각 `describe`의 공식 문서를 확인한다.

기존 수출입 `monthly`, `regions`, `hs`, `screen`, `releases` 명령도 그대로 사용할 수 있다.
