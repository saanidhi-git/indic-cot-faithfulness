"""Small helpers shared by every script: jsonl files and script detection."""
import json
import re

DEVANAGARI = re.compile(r"[ऀ-ॿ]")
LATIN = re.compile(r"[A-Za-z]")


def read_jsonl(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def append_jsonl(path, row):
    """Append one row and flush, so a crash never loses finished calls."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def devanagari_share(text):
    """Share of letters that are Devanagari (0..1). None if the text has no letters."""
    dev = len(DEVANAGARI.findall(text or ""))
    lat = len(LATIN.findall(text or ""))
    return None if dev + lat == 0 else dev / (dev + lat)
