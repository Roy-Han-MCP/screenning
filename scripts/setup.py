"""필요한 부품을 한 번에 설치한다. 사용: python3 scripts/setup.py (Windows: py scripts/setup.py)

.venv(Python 부품과 Korea Trade CLI), report_app/node_modules, .env,
.agents/skills(Codex용 스킬)를 만든다.
여러 번 실행해도 된다. 이미 있는 .env는 건드리지 않는다.
"""

import io
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def run(*command: str, cwd: Path = ROOT) -> None:
    subprocess.run(command, cwd=cwd, check=True)


def main() -> None:
    if isinstance(sys.stdout, io.TextIOWrapper):  # Windows 콘솔에서도 한글이 깨지지 않게 한다
        sys.stdout.reconfigure(encoding="utf-8")
    if sys.version_info < (3, 12):
        raise SystemExit(f"Python 3.12 이상이 필요합니다. 지금은 {sys.version.split()[0]}입니다.")
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("Node.js LTS가 필요합니다. https://nodejs.org 에서 설치하세요.")
    print("1/4 Python 부품과 Korea Trade CLI", flush=True)
    if not PYTHON.exists():
        run(sys.executable, "-m", "venv", str(VENV))
    run(
        str(PYTHON),
        "-m",
        "pip",
        "install",
        "--quiet",
        "--disable-pip-version-check",
        "-r",
        "requirements.txt",
    )
    print("2/4 리포트 화면 부품", flush=True)
    run(npm, "ci", "--no-fund", "--no-audit", "--loglevel", "error", cwd=ROOT / "report_app")
    print("3/4 Codex용 스킬", flush=True)
    shutil.copytree(ROOT / ".claude/skills", ROOT / ".agents/skills", dirs_exist_ok=True)
    print("4/4 .env", flush=True)
    if not (ROOT / ".env").exists():
        shutil.copyfile(ROOT / ".env.example", ROOT / ".env")
    print(f"설치 완료. 점검: {PYTHON.relative_to(ROOT)} scripts/check.py")


if __name__ == "__main__":
    main()
