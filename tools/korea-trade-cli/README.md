# 한국 수출입 통계 CLI

기업·공장·재무·시세·배당·OpenDART 조회는 `invest` 명령을 사용합니다. 공식 100개 조회 기능과 실행 예시는 [투자 데이터 CLI 안내](docs/investment-cli.md)에 있습니다.

```bash
cli-anything-korea-trade invest list
cli-anything-korea-trade invest describe dart-company
cli-anything-korea-trade invest fetch dart-company --param corp_code=00126380
```

macOS에서 관세청 잠정치를 받고, HS 월간 통계를 조회하고, 수집한 품목의 수출 흐름을
비교하는 별도 프로그램이다. Serotonin 프로그램의 소스·바이트코드·내장 기업/공장 데이터를
재사용하지 않았다. CLI-Anything의 명령·JSON·REPL·패키징 방식을 적용했다.

## 바로 사용

저장소 루트의 `scripts/setup.py`가 `.venv`에 설치한다. 저장소에서는 아래 명령의
`cli-anything-korea-trade`를 `.venv/bin/python scripts/trade.py`로 바꿔 실행하면 `.env`의 키를 읽는다.

```bash
cli-anything-korea-trade --help
cli-anything-korea-trade hs search 디램 --leaf-only
cli-anything-korea-trade hs search 라면 --leaf-only
cli-anything-korea-trade hs show 8542321010
cli-anything-korea-trade releases list --month 202610 --period 10
cli-anything-korea-trade releases fetch --month 202610 --period 10 --output /tmp/trade.json
cli-anything-korea-trade summary /tmp/trade.json --ai-prompt
cli-anything-korea-trade export /tmp/trade.json --output /tmp/trade.xlsx
cli-anything-korea-trade --json summary /tmp/trade.json
cli-anything-korea-trade
```

인자 없는 실행은 REPL이다. `--help`, `releases list` 등 동일한 명령을 입력하고 `quit`으로 끝낸다.
수집·목록·스크리너는 JSON, 요약은 기본 텍스트를 출력한다. 전역 `--json`은 요약과 오류도
JSON으로 출력한다. 오류 시 종료코드는 2다. 기존 출력은 `--overwrite` 없이는 덮어쓰지 않는다.

## HS부호 등록·검색

품목 검색에는 관세청 HS부호 엑셀 파일을 먼저 등록해야 한다. 2026-01-01판
원문에는 12,469개 코드가 있고, 10자리 HS 코드 11,327개와 7·8·9자리 분류 1,142개가 있다.
각 코드·품명·적용기간·규격을 보존한다. 분류 코드를 0으로 채워 다른 HS 코드로 만들지 않는다.

```bash
cli-anything-korea-trade hs search DRAM --leaf-only
cli-anything-korea-trade hs search 화장품 --prefix 33 --leaf-only
cli-anything-korea-trade hs search --prefix 854232 --asof 2026-10-20
cli-anything-korea-trade --json hs search 라면 --leaf-only
cli-anything-korea-trade hs show 1902301010
cli-anything-korea-trade hs status

# 최초 등록. 기존 카탈로그를 바꿀 때만 --overwrite 사용.
cli-anything-korea-trade hs import "$HOME/Downloads/관세청_HS부호_20260101.xlsx"
```

검색 대상은 한글·영문 품명, HS부호내용, 성질분류명이다. 여러 단어는 AND 조건이다.
숫자 검색어와 `--prefix`는 코드 앞자리로 검색한다. `--leaf-only`는 10자리 코드만 표시한다.
7·8·9자리 분류는 공식 월간 API가 받는 자릿수와 달라 직접 조회 불가로 표시한다.
`--asof`를 지정하면 그 날짜에 적용되는 코드만 검색하며, 생략하면 적용기간으로 제외하지 않는다.
기본 20개까지만 표시하고, 전체 검색 건수·표시 건수·생략 여부를 함께 알려준다.

등록 자료는 기본 저장소의 `hs-catalog.json`, 원문은 `sources/<SHA-256>`에 저장된다.
기존 XLSX는 변경하지 않는다. 선행 0과 원문의 서로 다른 자릿수를 보존하기 위해 HS부호가
숫자 셀로 변형된 입력은 거부한다. 업데이트 파일은 `hs import 새파일 --overwrite`로 등록한다.

검색 결과를 월간 조회에 쓰는 예:

```bash
cli-anything-korea-trade monthly fetch --hs 8542321010 --start 202609 --end 202609 \
  --key-file "$HOME/.config/korea-trade/api.key" --output /tmp/dram-202609.json
```

이는 디램 모듈(8473304060)과 다른 코드다. 시군구 API에는 HS 6자리를 입력하므로
`854232`로 조회하면 디램만이 아니라 해당 6자리 범위를 조회한다.

## 인증키 없이 검증한 기능

- 관세청 1~10일·1~20일 잠정치 발표 검색 및 HWPX 다운로드
- 총수출·총수입·무역수지, 주요 수출입 품목·국가별 금액과 YoY 추출
- 원문 SHA-256별 보관, 각 결과 JSON에 URL·수집시각·원문 경로 기록
- 공유용 요약/AI 요청문, JSON·UTF-8 BOM CSV·Excel 출력
- 로컬 원문 재분석: `releases parse /path/to/source.hwpx --output /tmp/replayed.json`

자료는 관세청 발표의 정부 공식 전재처인 정책브리핑(korea.kr)에서 받는다.
원문 기본 저장소는 `~/Library/Application Support/KoreaTradeCLI/sources/`다.
전역 `--data-dir /path`로 변경할 수 있다. 원문 파일명은 SHA-256이다.
표 구조/단위가 맞지 않거나 수출-수입과 무역수지가 다르면 중단한다.
2026-10-10과 2026-09-20 두 실제 발표를 대사했다. 모든 과거 서식 지원을 뜻하지 않는다.

## 키 발급 후 사용할 명령

공공데이터포털에서 필요한 API별 활용신청을 하고, 키를 UTF-8 일반 텍스트 파일에 저장한다.
키를 명령 인자로 직접 넣거나 저장소에 커밋하지 않는다. 파일 권한은 `chmod 600`을 권장한다.
`DATA_GO_KR_KEY` 환경변수도 지원하며 일반/URL 인코딩 키를 모두 처리한다.

| 사용 | 활용신청 |
|---|---|
| 국가 생략: 세계 합계·HS 10자리 행 | [관세청 품목별 수출입실적](https://www.data.go.kr/data/15101609/openapi.do) |
| `--country US` 등 국가별 | [관세청 품목별 국가별 수출입실적](https://www.data.go.kr/data/15100475/openapi.do) |
| 시군구 | [관세청 시군구별 품목별 수출입실적](https://www.data.go.kr/data/15134343/openapi.do) |

```bash
cli-anything-korea-trade monthly fetch \
  --hs 330499 --hs 190230 --start 202401 --end 202609 \
  --key-file /path/to/data-go-kr.key --output /tmp/monthly.json
cli-anything-korea-trade screen /tmp/monthly.json --asof 202609 --output /tmp/screen.json
cli-anything-korea-trade export /tmp/screen.json --output /tmp/screen.xlsx
cli-anything-korea-trade monthly fetch \
  --hs 330499 --country US --start 202501 --end 202609 \
  --key-file /path/to/data-go-kr.key --output /tmp/us.json
cli-anything-korea-trade regions fetch \
  --hs 330499 --sido 11 --start 202609 --end 202609 \
  --key-file /path/to/data-go-kr.key --output /tmp/region.json
```

API별로 활용신청·승인 상태를 확인해야 한다. 시군구 결과는 공식 필드와 문자열 값을 그대로
보존하며 금액 단위 환산은 하지 않는다. 인증키는 원문 출처 메타데이터에 넣지 않는다.

미국향 공식 응답 일부의 중량 합계는 개별 행 합산과 -2~4kg 차이가 있다. 원문 값을 보존했고
차이의 원인은 확인하지 않았다. 금액 합계는 전부 일치하며 스크리너는 금액만 사용한다.

## 스크리너 계산 범위

`screen`은 파일 안의 동일 HS 자릿수·동일 국가 범위만 비교한다. 수집 누락을 0으로 채우지
않는다. 최근 3개월과 전년 같은 3개월이 모두 있고 전년 합계가 양수인 품목만 순위를 낸다.

- 순위: 규모별 최근 3개월 수출합계 YoY 내림차순. 동률은 HS 오름차순
- 규모: 최근 3개월 월평균 ≥1억 달러 large, ≥1천만 달러 medium, 나머지 small
- 보조 지표: YTD YoY, 직전 3개월 YoY 대비 가속(%p), 관측 가능한 연속 증가(최대 12개월)
- 연속성·YTD·가속의 비교자료가 없으면 null/관측 구간만 표시
- `--top`은 각 규모별 상위 개수. 기본 20

전국 전체 품목 수집을 자동 수행하지 않는다. `--hs 85`처럼 접두어를 지정하면 해당 공식
응답의 세부 행을 받으며, 응답 크기가 크면 범위를 더 나누어야 한다. 소수 품목을 수집한
결과는 그 품목 범위의 순위다. 상하위 HS 코드를 중복 요청해 응답이 겹치면 실패한다.
원본 Serotonin의 가중 점수·3개월 점수 평활화·백테스트 결과와 같지 않다.

`--asof` 이후 월은 계산에서 제외한다. 나중에 정정된 과거 수치로 계산할 수 있으므로
point-in-time 백테스트로 부르지 않는다. 시군구 수출은 제조장소 기준 통계이며 특정 기업의
수출액으로 단정하지 않는다. 2026-07 행정구역 개편 전후 코드 변경에 유의한다.

이번 범위에 포함하지 않은 원본 기능: 산업통상부 월간 20대 품목, 기업·공장 매핑, ECOS,
과거 데이터 버전 백테스트, 자동 실행 스케줄 등록, 메시지 발송·AI 서비스 호출.

## 요구사항

Python 3.12 이상. Click은 명령 파싱, openpyxl은 Excel 파일 생성에 사용한다.
HTTP·XML·HWPX·해시는 Python 표준 라이브러리로 처리한다. DB는 사용하지 않는다.

공식 출처·vendor 정보: [docs/sources.md](docs/sources.md).
