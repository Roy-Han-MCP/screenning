"""설치 상태를 점검한다. 인증키 값은 출력하지 않는다. 사용: python scripts/check.py"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from company_report import settings  # noqa: E402  (저장소 루트를 먼저 경로에 넣어야 한다)
from company_report.dart import Dart, DartError  # noqa: E402

SAMSUNG = "00126380"


def version(*command: str) -> str | None:
    path = shutil.which(command[0])
    if not path:
        return None
    result = subprocess.run([path, *command[1:]], capture_output=True, text=True, encoding="utf-8")
    return result.stdout.strip() if result.returncode == 0 else None


def dart_status() -> tuple[bool, str]:
    key = os.environ.get("DART_API_KEY", "")
    if not key:
        return False, ".env의 DART_API_KEY가 비어 있습니다"
    try:
        Dart(key, settings.WORK / "documents").json("company.json", corp_code=SAMSUNG)
    except DartError as error:
        return False, str(error)
    return True, "인증 성공"


def main() -> int:
    settings.load_env()
    trade = version(sys.executable, "-m", "cli_anything.korea_trade", "--version")
    node = version("node", "--version")
    modules = (settings.APP / "node_modules").exists()
    skills = sorted(p.name for p in (settings.ROOT / ".claude/skills").iterdir() if p.is_dir())
    required = [
        ("Python", sys.version_info >= (3, 12), sys.version.split()[0]),
        ("Node.js", bool(node), node or "설치 필요"),
        ("리포트 화면 부품", modules, "설치됨" if modules else "scripts/setup.py 실행 필요"),
        ("Korea Trade CLI", bool(trade), trade or "scripts/setup.py 실행 필요"),
        ("스킬", len(skills) == 2, ", ".join(skills)),
        ("OpenDART 인증키", *dart_status()),
    ]
    optional = [
        ("ego-browser", bool(shutil.which("ego-browser")), "브라우저를 AI가 조작할 때 사용"),
        (
            "공공데이터포털 인증키",
            bool(os.environ.get("DATA_GO_KR_KEY")),
            "월간 수출입 통계를 볼 때 사용",
        ),
    ]
    for name, passed, detail in required:
        print("정상" if passed else "필요", name, "-", detail)
    for name, passed, detail in optional:
        print("정상" if passed else "선택", name, "-", detail)
    return 0 if all(passed for _, passed, _ in required) else 1


if __name__ == "__main__":
    settings.use_utf8()
    sys.exit(main())
