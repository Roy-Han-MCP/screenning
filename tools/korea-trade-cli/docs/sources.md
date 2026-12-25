# 출처와 구현 경계

확인일: 2026-10-20 (KST).

- 원래 소개: https://blog.naver.com/serotonin00000/224423915677
- 원래 배포 저장소: https://github.com/serotonin-1207/serotonin-export-release
- 참고한 CLI 방법론: https://github.com/HKUDS/CLI-Anything
- 읽은 builder skill: `codex-skill/SKILL.md`
- 읽은 methodology: `cli-anything-plugin/HARNESS.md`, `commands/cli-anything.md`
- 실제 데이터: 정부 공식 전재 보도자료와 그 HWPX 첨부파일

## 보존한 실제 입력

| 기간 | 공식 전재 | HWPX SHA-256 |
|---|---|---|
| 2026-10 1~10일 | https://www.korea.kr/briefing/pressReleaseView.do?newsId=156784799 | `5e628e0be1c7389549361a33df6c6be8f7cf2223b8286c72b1356055a10291dc` |
| 2026-09 1~20일 | https://www.korea.kr/briefing/pressReleaseView.do?newsId=156782594 | `958f557d4220315cd0612389418106b7e9d9ac83f81c0a76c5207db8c5a059a4` |

원문 저작자 관세청. 정책브리핑 전재처를 경유했다는 점을 표시한다.
확인 당시 관세청 직접 GET은 HTTP 400, 정책브리핑 GET은 HTTP 200이었다.
임의 뉴스 수치를 대체 입력으로 사용하지 않았다.

## 월간 API 공식 명세

- https://www.data.go.kr/data/15101609/openapi.do
  - `https://apis.data.go.kr/1220000/Itemtrade/getItemtradeList`
  - `strtYymm`, `endYymm`, `hsSgn`; 출력 `year`, `hsCode`, `expDlr`, `impDlr`, 중량
- https://www.data.go.kr/data/15100475/openapi.do
  - `https://apis.data.go.kr/1220000/nitemtrade/getNitemtradeList`
  - `strtYymm`, `endYymm`, `hsSgn`, `cntyCd`; 출력 HS는 `hsCd`, 국가는 `statCd`
  - 요청기간 1년 이내이므로 모든 월간 요청을 최대 12개월 단위로 나눈다.
- https://www.data.go.kr/data/15134343/openapi.do
  - `https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs`
  - `strtYymm`, `endYymm`, **`HsSgn`** (H 대문자), `sidoCd`
  - 시군구 API의 출력은 공식 필드명을 보존한 raw rows다.
  - 2026-07 행정구역 개편 전후 코드가 다르다는 공식 안내를 결과에 포함한다.

## CLI-Anything에서 가져온 파일

`agent-harness/cli_anything/korea_trade/utils/repl_skin.py`는 공식 toolkit의 원문이다.
Apache-2.0 라이선스를 `THIRD_PARTY/CLI-Anything-LICENSE`에 동봉한다.
조회 당시 main: `34f519533bc175d2fe287ab8316b0dd99bb9cc43`.
원문 스타일 보존을 위해 이 vendor 파일만 lint/type 검사에서 제외한다.
원본이 선택적으로 import하는 prompt_toolkit은 설치하지 않았으며, 기본 input REPL을 쓴다.

이번 프로그램은 별도 구현이다. CLI-Anything의 원본 앱 backend 호출 원칙에 따른
Serotonin wrapper라고 주장하지 않는다. 사용자가 선택한 독립 API 구현 경로에 맞춰
Click/JSON/REPL/namespace/설치 subprocess 테스트 형식만 적용했다.
