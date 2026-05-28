import zipfile
import json
import os
import csv

ZIP_PATH = "mcp json final.zip"
OUTPUT_CSV = "invalid_mcp_json_files.csv"

invalid_files = []

with zipfile.ZipFile(ZIP_PATH, "r") as zipf:
    for file_name in zipf.namelist():
        if not file_name.lower().endswith(".json"):
            continue

        try:
            with zipf.open(file_name) as f:
                content = f.read().decode("utf-8", errors="ignore")
                json.loads(content)

        except Exception as e:
            invalid_files.append({
                "file_name": os.path.basename(file_name),
                "file_path": file_name,
                "error": str(e)
            })

# Save results to CSV
with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as csvfile:
    writer = csv.DictWriter(
        csvfile,
        fieldnames=["file_name", "file_path", "error"]
    )
    writer.writeheader()
    writer.writerows(invalid_files)

# Print summary
print("Scan complete")
print(f"Invalid / Parse Error JSON files: {len(invalid_files)}")
print(f"Output saved to: {OUTPUT_CSV}")

# Print first 10 for quick inspection
print("\nSample invalid files:")
for f in invalid_files[:10]:
    print(f"- {f['file_path']} -> {f['error']}")
