import json
from pathlib import Path
from config_validator import validate_runtime_config


BASE_DIR = Path(__file__).resolve().parent.parent
CONVERTED_DIR = BASE_DIR / "converted_servers"
TARGET_DIR = BASE_DIR / "mcp_servers"
NEEDS_SETUP_DIR = BASE_DIR / "mcp_servers_needs_setup"

TARGET_DIR.mkdir(exist_ok=True)
NEEDS_SETUP_DIR.mkdir(exist_ok=True)


def load_json(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# def is_valid_runtime_config(data: dict) -> bool:
#     if "server" not in data:
#         return False

#     conn = data.get("connection", {})
#     transport = conn.get("transport")

#     if transport == "http-jsonrpc":
#         return bool(conn.get("base_url"))

#     if transport == "stdio":
#         return bool(conn.get("command"))

#     if transport == "sse":
#         return bool(conn.get("base_url") and conn.get("sse_url"))

#     if transport == "websocket":
#         return bool(conn.get("ws_url"))

#     return False


def main():
    files = list(CONVERTED_DIR.glob("*.json"))
    print(f"Checking {len(files)} converted files...")

    copied = 0
    skipped = 0

    for file_path in files:
        try:
            data = load_json(file_path)

            validation = validate_runtime_config(data)
            status = validation["status"]

            if status == "actionable":
                out_path = TARGET_DIR / file_path.name
                save_json(out_path, data)
                copied += 1
                print(f"Copied actionable config: {file_path.name}")

            elif status == "needs_setup":
                out_path = NEEDS_SETUP_DIR / file_path.name
                save_json(out_path, data)
                print(f"Moved to needs-setup: {file_path.name}")

            else:
                skipped += 1
                print(f"Skipped invalid config: {file_path.name}")

        except Exception as e:
            skipped += 1
            print(f"Error in {file_path.name}: {e}")

    print(f"\nDone. Copied={copied}, Skipped={skipped}")


if __name__ == "__main__":
    main()