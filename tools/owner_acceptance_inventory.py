"""Read-only P09 evidence inventory; never grants acceptance."""
import argparse
import hashlib
import json
from pathlib import Path

TASKS = ("T002", "T004", "T005", "T006", "T007", "T008", "T009", "T010", "T012")


def inventory(root: Path) -> dict:
    records = []
    for task in TASKS:
        path = root / ("P09-" + task + ".json")
        record = {"task": "P09-" + task, "status": "NOT_RUN"}
        if path.is_symlink():
            record["status"] = "REJECTED"
        elif path.is_file():
            with path.open("rb") as stream:
                data = stream.read(1048577)
            if len(data) > 1048576:
                record["status"] = "REJECTED"
            else:
                record.update(status="UNVERIFIED", sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
        records.append(record)
    return {"acceptance_granted": False, "records": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence_directory", type=Path)
    args = parser.parse_args()
    if not args.evidence_directory.is_dir():
        parser.error("evidence directory must exist")
    print(json.dumps(inventory(args.evidence_directory), indent=2))


if __name__ == "__main__":
    main()
