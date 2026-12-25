"""OpenDART 요청. 인증키가 들어 있는 주소는 오류 메시지에 남기지 않는다."""

import json
import re
import threading
import time
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import requests

BASE = "https://opendart.fss.or.kr/api"
VIEWER = "https://dart.fss.or.kr/dsaf001/main.do?rcpNo="
INTERVAL = 0.25  # 초당 4회
NO_DATA = "013"
RETRY = {"800", "900"}
ATTEMPTS = 3
ACTIONS = {
    "010": "등록되지 않은 인증키입니다. .env의 DART_API_KEY를 확인하세요.",
    "011": "사용할 수 없는 인증키입니다. OpenDART에서 인증키 상태를 확인하세요.",
    "012": "접근할 수 없는 IP입니다. OpenDART에 등록한 IP를 확인하세요.",
    "014": "공시 원문 파일이 없습니다.",
    "020": "일일 요청 한도를 넘었습니다. 내일 같은 명령을 다시 실행하면 이어서 받습니다.",
    "800": "OpenDART 점검 중입니다. 잠시 후 다시 실행하세요.",
    "901": "개인정보 보유기간이 끝난 인증키입니다. OpenDART에 로그인해 갱신하세요.",
}
# 어느 기업을 요청해도 같은 오류가 나므로 수집 전체를 멈춘다.
FATAL = {"010", "011", "012", "020", "901"}


class DartError(RuntimeError):
    def __init__(self, endpoint: str, status: str, detail: str = ""):
        super().__init__(f"OpenDART {endpoint} 오류 {status}: {ACTIONS.get(status, detail)}")
        self.status = status


class Dart:
    def __init__(self, key: str, cache: Path):
        self.key, self.cache = key, cache
        cache.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._next = 0.0

    def _wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            at = max(now, self._next)
            self._next = at + INTERVAL
        time.sleep(at - now)

    def _get(self, endpoint: str, params: dict[str, str]) -> bytes:
        for attempt in range(1, ATTEMPTS + 1):
            self._wait()
            try:
                answer = requests.get(
                    f"{BASE}/{endpoint}", timeout=60, params={"crtfc_key": self.key, **params}
                )
                answer.raise_for_status()
                return answer.content
            except requests.RequestException as error:
                if attempt == ATTEMPTS:
                    raise DartError(endpoint, "연결", type(error).__name__) from None
                time.sleep(3 * attempt)
        raise AssertionError("unreachable")

    def json(self, endpoint: str, **params: str) -> dict:
        for attempt in range(1, ATTEMPTS + 1):
            data = json.loads(self._get(endpoint, params))
            status = data.get("status")
            if status in ("000", NO_DATA):
                return data
            if status not in RETRY or attempt == ATTEMPTS:
                break
            time.sleep(3 * attempt)
        raise DartError(endpoint, str(status), str(data.get("message")))

    def rows(self, endpoint: str, **params: str) -> list[dict]:
        return self.json(endpoint, **params).get("list", [])

    def archive(self, endpoint: str, **params: str) -> bytes:
        content = self._get(endpoint, params)
        if not content.startswith(b"PK"):
            status = re.search(rb"<status>(\d+)</status>", content)
            raise DartError(endpoint, status[1].decode() if status else "형식", "ZIP이 아닌 응답")
        return content

    def corp_codes(self) -> dict[str, str]:
        with ZipFile(BytesIO(self.archive("corpCode.xml"))) as archive:
            root = ET.fromstring(archive.read(archive.namelist()[0]))
        found = (
            (item.findtext("stock_code") or "", item.findtext("corp_code") or "")
            for item in root.iter("list")
        )
        return {stock.strip(): corp.strip() for stock, corp in found if stock.strip()}

    def document(self, receipt: str) -> bytes:
        """공시 원문에서 가장 큰 파일. 원문은 바뀌지 않으므로 저장해 두고 다시 쓴다."""
        path = self.cache / f"{receipt}.zip"
        if not path.exists():
            content = self.archive("document.xml", rcept_no=receipt)
            staged = path.with_suffix(".part")
            staged.write_bytes(content)
            staged.replace(path)
        with ZipFile(path) as archive:
            return archive.read(max(archive.infolist(), key=lambda f: f.file_size))

    def filings(self, corp: str, begin: str, end: str) -> list[dict]:
        rows, page, pages = [], 1, 1
        while page <= pages:
            data = self.json(
                "list.json",
                corp_code=corp,
                bgn_de=begin,
                end_de=end,
                last_reprt_at="N",
                sort="date",
                sort_mth="desc",
                page_count="100",
                page_no=str(page),
            )
            rows += data.get("list", [])
            pages, page = int(data.get("total_page") or 1), page + 1
        return rows
