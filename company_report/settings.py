"""설정 파일과 .env를 읽는다."""

import io
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
SOURCES = WORK / "sources"
APP = ROOT / "report_app"
OUTPUT = ROOT / "output" / "report.html"
KST = timezone(timedelta(hours=9))


class Settings(NamedTuple):
    title: str
    codes: list[str]
    year: int
    quarter: int
    as_of: date

    @property
    def stamp(self) -> list[str]:
        """수집 자료가 현재 설정으로 받은 것인지 확인하는 표시."""
        return [f"{self.year}Q{self.quarter}", self.as_of.isoformat()]


def parse(raw: dict) -> Settings:
    codes = list(dict.fromkeys(str(code).strip().upper() for code in raw["codes"]))
    wrong = [code for code in codes if not re.fullmatch(r"[0-9A-Z]{6}", code)]
    if not codes or wrong:
        raise ValueError(
            f"report.config.json의 codes에는 6자리 종목코드를 넣으세요: {wrong or '비어 있음'}"
        )
    if raw["quarter"] not in (1, 2, 3, 4):
        raise ValueError("report.config.json의 quarter는 1, 2, 3, 4 중 하나여야 합니다.")
    as_of = date.fromisoformat(raw["as_of"]) if raw.get("as_of") else datetime.now(KST).date()
    return Settings(raw["title"], codes, int(raw["year"]), raw["quarter"], as_of)


def load() -> Settings:
    return parse(json.loads((ROOT / "report.config.json").read_text(encoding="utf-8")))


def load_env() -> None:
    """.env 값을 환경변수로 올린다. .env에 값이 있으면 기존 환경변수보다 우선한다."""
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        name, sign, value = line.partition("=")
        value = value.strip().strip("\"'")
        if sign and value and not name.lstrip().startswith("#"):
            os.environ[name.strip()] = value


def dart_key() -> str:
    load_env()
    key = os.environ.get("DART_API_KEY", "").strip()
    if not key:
        raise SystemExit(".env 파일의 DART_API_KEY= 뒤에 OpenDART 인증키를 넣고 저장하세요.")
    return key


def use_utf8() -> None:
    """Windows 콘솔에서도 한글이 깨지지 않게 한다."""
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
