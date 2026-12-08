"""Read-only P09 evidence inventory; never grants acceptance."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat

TASKS = ("T002", "T004", "T005", "T006", "T007", "T008", "T009", "T010", "T012")


def inventory(root: Path) -> dict:
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("evidence directory must be a real directory")
    records = []
    for task in TASKS:
        path = root / ("P09-" + task + ".json")
        record = {"task": "P09-" + task, "status": "NOT_RUN"}
        try:
            before = path.lstat()
        except FileNotFoundError:
            pass
        except OSError:
            record["status"] = "REJECTED"
        else:
            if not stat.S_ISREG(before.st_mode) or stat.S_ISLNK(before.st_mode) or before.st_size > 1048576:
                record["status"] = "REJECTED"
                records.append(record)
                continue
            try:
                fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            except OSError:
                record["status"] = "REJECTED"
            else:
                try:
                    opened = os.fstat(fd)
                    if (
                        not stat.S_ISREG(opened.st_mode)
                        or opened.st_dev != before.st_dev
                        or opened.st_ino != before.st_ino
                        or opened.st_size > 1048576
                    ):
                        record["status"] = "REJECTED"
                    else:
                        with os.fdopen(fd, "rb", closefd=False) as stream:
                            data = stream.read(1048577)
                        if len(data) > 1048576:
                            record["status"] = "REJECTED"
                        else:
                            record.update(status="UNVERIFIED", sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
                finally:
                    os.close(fd)
        records.append(record)
    return {"acceptance_granted": False, "records": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence_directory", type=Path)
    args = parser.parse_args()
    try:
        result = inventory(args.evidence_directory)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
