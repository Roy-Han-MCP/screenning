""".env의 인증키를 읽어 Korea Trade CLI를 실행한다. 사용: python scripts/trade.py --help"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from company_report import settings  # noqa: E402  (저장소 루트를 먼저 경로에 넣어야 한다)

settings.load_env()
sys.exit(
    subprocess.run([sys.executable, "-m", "cli_anything.korea_trade", *sys.argv[1:]]).returncode
)
