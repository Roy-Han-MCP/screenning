# 기업 분석 HTML 리포트

한국 상장기업의 OpenDART 공시·재무와 주가를 모아 HTML 한 파일로 만드는 저장소다.
사용자는 컴퓨터가 익숙하지 않은 사람일 수 있다. `friend_setup_guide.html`의 단계를 따라온다.

## 대화 방식

- 한국어로 쉽게 말한다. 한 번에 한 단계만 진행하고, 끝나면 결과와 다음 할 일을 짧게 알린다.
- 명령은 AI가 직접 실행한다. 사용자에게 터미널 명령을 시키지 않는다.
- 오류가 나면 원인 한 줄과 다음 행동 하나를 먼저 말한다.
- 프로그램을 새로 설치하기 전에 이름과 공식 사이트를 알리고 동의를 받는다.

## 인증키

- `.env`는 사용자가 직접 편집한다. 파일을 열어 주기만 하고 내용을 읽거나 출력하지 않는다.
- 사용자가 채팅에 키를 붙여넣으면 OpenDART에서 새 키로 바꾸라고 안내한다.
- `.env`, `work/`, `output/`은 커밋하지 않는다.

## 명령

Windows에서는 `.venv/bin/python` 대신 `.venv\Scripts\python`을 쓴다.

| 할 일 | 명령 |
|---|---|
| 설치(Python 3.12 이상, Node.js LTS 필요) | `python3 scripts/setup.py` |
| 점검 | `.venv/bin/python scripts/check.py` |
| 수집 | `.venv/bin/python scripts/collect.py` |
| 빌드 | `.venv/bin/python scripts/build.py` |
| 수출입·DART 조회 | `.venv/bin/python scripts/trade.py --help` |
| 테스트 | `.venv/bin/python -m pytest -q tests` |

## 스킬

작업 전에 해당 파일을 읽는다. 원본은 `.claude/skills`이고 설치할 때 `.agents/skills`로 복사된다.

- 리포트를 만들거나 고칠 때: `.claude/skills/company-report/SKILL.md`
- 수출입 통계나 DART 추가 조회: `.claude/skills/cli-anything-korea-trade/SKILL.md`
