import json
import zipfile
from pathlib import Path
import csv
import re

ZIP_PATH = Path(__file__).parent / "mcp json final.zip"
OUT_CSV = Path(__file__).parent / "stdio_jsons_found.csv"

# Strong STDIO indicators (process-based launch)
STDIO_PATTERNS = [
    re.compile(r"\bstdio\b", re.I),
    re.compile(r"\bnpx\b", re.I),
    re.compile(r"\buvx\b", re.I),
    re.compile(r"\bnode\b", re.I),
    re.compile(r"python\s+-m", re.I),
    re.compile(r"\bstdin\b|\bstdout\b", re.I),
]

def safe_load(raw: bytes):
    try:
        return json.loads(raw.decode("utf-8", errors="ignore"))
    except Exception:
        return None

def extract_search_text(obj: dict) -> str:
    server = obj.get("server", "") or ""
    desc = obj.get("description", "") or ""
    inst = obj.get("installation", {}) or {}
    instr = inst.get("instructions", "") if isinstance(inst, dict) else ""
    # include full JSON string as last resort for matching
    return f"{server}\n{desc}\n{instr}"

rows = []
total_json = 0
parsed_ok = 0

with zipfile.ZipFile(ZIP_PATH, "r") as z:
    for name in z.namelist():
        if not name.lower().endswith(".json"):
            continue
        total_json += 1

        obj = safe_load(z.read(name))
        if not isinstance(obj, dict):
            continue
        parsed_ok += 1

        text = extract_search_text(obj)

        matched = []
        for rx in STDIO_PATTERNS:
            if rx.search(text):
                matched.append(rx.pattern)

        if matched:
            rows.append({
                "zip_path": name,
                "server": obj.get("server", ""),
                "matched_indicators": " | ".join(matched)
            })

with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["zip_path", "server", "matched_indicators"])
    w.writeheader()
    w.writerows(rows)

print("STDIO scan complete")
print("Total .json:", total_json)
print("Parsed dict JSON:", parsed_ok)
print("STDIO candidates found:", len(rows))
print("Report saved to:", OUT_CSV)