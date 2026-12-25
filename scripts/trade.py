""".env의 인증키를 읽어 Korea Trade CLI를 실행한다. 사용: python scripts/trade.py --help"""

import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from company_report import settings  # noqa: E402  (저장소 루트를 먼저 경로에 넣어야 한다)

settings.load_env()
command = [sys.executable, "-m", "cli_anything.korea_trade", *sys.argv[1:]]
# Windows 콘솔에서도 한글 결과가 깨지지 않게 UTF-8로 실행한다.
sys.exit(subprocess.run(command, env={**os.environ, "PYTHONUTF8": "1"}).returncode)
