import json
import zipfile
from pathlib import Path
import csv

ZIP_PATH = Path(__file__).parent / "mcp json final.zip"
OUT_CSV = Path(__file__).parent / "stdio_candidates.csv"

def safe_json_load(text: str):
    try:
        return json.loads(text)
    except Exception:
        return None

def looks_like_mcp(obj: dict) -> bool:
    return isinstance(obj, dict) and isinstance(obj.get("connection"), dict) and obj.get("server")

rows = []
with zipfile.ZipFile(ZIP_PATH, "r") as z:
    for name in z.namelist():
        if not name.lower().endswith(".json"):
            continue

        raw = z.read(name).decode("utf-8", errors="ignore")
        obj = safe_json_load(raw)
        if not obj or not looks_like_mcp(obj):
            continue

        conn = obj.get("connection", {})
        transport = conn.get("transport", None)
        base_url = conn.get("base_url", None)

        # classification
        if transport == "stdio":
            proto = "stdio-explicit"
        elif base_url:
            proto = "http-jsonrpc"
        else:
            proto = "stdio-implicit"

        # whether runnable stdio
        has_command = bool(conn.get("command"))
        has_args = isinstance(conn.get("args", []), list)

        rows.append({
            "zip_path": name,
            "server": obj.get("server"),
            "classified_protocol": proto,
            "has_base_url": bool(base_url),
            "has_command": has_command,
            "has_args": has_args
        })

# Save report
with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else [])
    if rows:
        w.writeheader()
        w.writerows(rows)

print("Done.")
print(f"Report saved to: {OUT_CSV}")
print(f"Total MCP-like JSONs found: {len(rows)}")
print("STDIO explicit:", sum(1 for r in rows if r["classified_protocol"] == "stdio-explicit"))
print("STDIO implicit:", sum(1 for r in rows if r["classified_protocol"] == "stdio-implicit"))
print("HTTP JSON-RPC :", sum(1 for r in rows if r["classified_protocol"] == "http-jsonrpc"))
print("STDIO runnable (has command):", sum(1 for r in rows if r["classified_protocol"].startswith("stdio") and r["has_command"]))
