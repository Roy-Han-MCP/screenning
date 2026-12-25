# 기업 분석 HTML 리포트

고른 한국 상장기업의 OpenDART 공시·재무와 주가를 모아 HTML 한 파일로 만듭니다.
처음이라면 `friend_setup_guide.html`을 브라우저로 열고 단계별 프롬프트를 AI에게 붙여넣으세요.

## 들어 있는 것

| 위치 | 내용 |
|---|---|
| `friend_setup_guide.html` | AI와 함께 따라 하는 안내서 |
| `scripts/`, `company_report/` | 설치, 점검, 수집, 빌드 |
| `report_app/` | 리포트 화면(React) |
| `tools/korea-trade-cli/` | 수출입 통계·OpenDART 조회 CLI |
| `.claude/skills/` | AI가 읽는 작업 방법 두 가지 |

## 섹터별 분석 예시

[2026년 3분기 섹터별 기업 분석](https://roy-han-mcp.github.io/screenning/sectors/)은 `sectors/`에 있는
HTML을 탭으로 묶은 페이지입니다. 실적은 DART 2026년 3분기보고서, 시세는 2026-12-24 종가 기준입니다.

## 직접 실행

Python 3.12 이상과 Node.js LTS가 필요합니다.

```bash
python3 scripts/setup.py
```

`.env`의 `DART_API_KEY=` 뒤에 [OpenDART](https://opendart.fss.or.kr) 인증키를 넣고
`report.config.json`에 종목코드를 적은 뒤 실행합니다.

```bash
.venv/bin/python scripts/collect.py && .venv/bin/python scripts/build.py
```

결과는 `output/report.html`입니다. 투자 참고 자료이며 투자 권유가 아닙니다.

`tools/korea-trade-cli`에는 Apache-2.0인 [CLI-Anything](https://github.com/HKUDS/CLI-Anything)의
파일이 하나 들어 있습니다. 라이선스는 `tools/korea-trade-cli/THIRD_PARTY`에 있습니다.
시세는 다음 금융에서 받으며, 받은 자료의 재배포 조건은 각 제공처를 따릅니다.
