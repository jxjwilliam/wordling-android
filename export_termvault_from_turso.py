#!/usr/bin/env python3
"""Export active English-to-Chinese entries from the configured Turso DB."""

from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import tempfile
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import Request, urlopen


PROJECT_DIR = Path(__file__).resolve().parent
ENV_FILE = PROJECT_DIR / ".env.local"
OUTPUT_FILE = PROJECT_DIR / "app/src/main/assets/termvault.txt"
VOCABULARY_SQL = """
SELECT source_text, target_text
FROM entries
WHERE direction = 'en-to-zh'
  AND archived = 0
  AND trim(source_text) <> ''
  AND trim(target_text) <> ''
ORDER BY source_text COLLATE NOCASE, id
""".strip()


def read_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        item = line.strip()
        if not item or item.startswith("#") or "=" not in item:
            continue
        key, value = item.removeprefix("export ").split("=", 1)
        values[key.strip()] = value.strip().strip("\"'")
    return values


def database_endpoint(database_url: str, version: str) -> str:
    if database_url.startswith("libsql://"):
        database_url = "https://" + database_url[len("libsql://"):]
    parts = urlsplit(database_url)
    if parts.scheme != "https" or not parts.netloc:
        raise ValueError("TURSO_DATABASE_URL must be a libsql:// or https:// database URL")
    return urlunsplit(("https", parts.netloc, f"/{version}/pipeline", "", ""))


def decode_value(value: dict) -> str:
    kind = value.get("type")
    if kind == "null":
        return ""
    if kind == "text":
        return value.get("value", "")
    raise ValueError(f"Unexpected database value type: {kind}")


def query_vocabulary(database_url: str, token: str) -> list[tuple[str, str]]:
    body = json.dumps({
        "baton": None,
        "requests": [
            {"type": "execute", "stmt": {"sql": VOCABULARY_SQL}},
            {"type": "close"},
        ],
    }).encode("utf-8")
    request_headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    for version in ("v3", "v2"):
        request = Request(
            database_endpoint(database_url, version),
            data=body,
            headers=request_headers,
            method="POST",
        )
        try:
            with urlopen(request, timeout=30) as response:
                payload = json.load(response)
            break
        except HTTPError as error:
            if error.code == 404 and version == "v3":
                continue
            if error.code in (401, 403):
                raise RuntimeError("Turso rejected the configured credentials; check .env.local") from None
            raise RuntimeError(f"Turso request failed with HTTP {error.code}") from None
        except URLError as error:
            raise RuntimeError(f"Unable to connect to Turso: {error.reason}") from None
    else:
        raise RuntimeError("Turso does not support the expected SQL HTTP endpoint")

    results = payload.get("results", [])
    if not results or results[0].get("type") != "ok":
        raise RuntimeError("Turso could not read the entries table; check its schema and access token")
    statement = results[0]["response"]["result"]
    columns = [column.get("name") for column in statement.get("cols", [])]
    if columns != ["source_text", "target_text"]:
        raise RuntimeError("The Turso query returned an unexpected vocabulary schema")
    return [
        (decode_value(row[0]).strip(), decode_value(row[1]).strip())
        for row in statement.get("rows", [])
    ]


def write_export(entries: list[tuple[str, str]], output_file: Path) -> None:
    if not entries:
        raise RuntimeError("Turso returned no active English-to-Chinese entries; keeping the existing termvault.txt")
    generated_at = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M")
    lines = [
        "TermVault 词汇导出",
        f"生成时间：{generated_at}",
        f"条目数量：{len(entries)}（仅未归档）",
        "",
        "",
    ]
    for english, chinese in entries:
        english = " ".join(english.splitlines()).strip()
        chinese = " ".join(chinese.splitlines()).strip()
        if "—" in english or not english or not chinese:
            raise RuntimeError("An entry cannot be written in termvault.txt format; keeping the previous file")
        lines.append(f"{english} — {chinese}")

    output_file.parent.mkdir(parents=True, exist_ok=True)
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=output_file.parent,
            prefix=".termvault-", suffix=".tmp", delete=False,
        ) as output:
            temp_name = output.name
            output.write("\n".join(lines) + "\n")
        os.replace(temp_name, output_file)
    finally:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)


def main() -> int:
    if not ENV_FILE.is_file():
        print("Missing .env.local with TURSO_DATABASE_URL and TURSO_AUTH_TOKEN", flush=True)
        return 1
    try:
        env = read_env_file(ENV_FILE)
        database_url = env.get("TURSO_DATABASE_URL", "")
        token = env.get("TURSO_AUTH_TOKEN", "")
        if not database_url or not token:
            raise RuntimeError(".env.local must define TURSO_DATABASE_URL and TURSO_AUTH_TOKEN")
        entries = query_vocabulary(database_url, token)
        write_export(entries, OUTPUT_FILE)
    except (OSError, ValueError, RuntimeError, KeyError, json.JSONDecodeError) as error:
        print(f"TermVault export failed: {error}")
        return 1

    print(f"Exported {len(entries)} active English-to-Chinese entries to {OUTPUT_FILE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
