"""Rebuild the two matched CloudLab workloads from the original Zenodo deposit."""
import csv
import hashlib
import io
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
URL = "https://zenodo.org/records/3686952/files/cpu.tar.gz?download=1"
TYPES = ("c220g1", "c220g5", "xl170")
TASKS = {"EP": "W", "CG": "A"}


def prepare():
    path = ROOT / "cpu.tar.gz"
    if not path.exists():
        with urllib.request.urlopen(URL, timeout=120) as response:
            raw = response.read(20_000_000)
    else:
        raw = path.read_bytes()
    if hashlib.md5(raw).hexdigest() != "bb0690d25a6820c8a68284f07d3faea6":
        raise ValueError("Source checksum mismatch. Check Zenodo record 3686952.")
    output = []
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r|gz") as archive:
        for member in archive:
            if not member.isfile() or member.name not in {
                f"cpu/{g}-{w}" for g in TYPES for w in TASKS
            }:
                continue
            group, task = Path(member.name).name.split("-")
            source = io.StringIO(archive.extractfile(member).read().decode())
            for r in csv.DictReader(source):
                if (r["testname"], r["class"], r["total_threads"], r["dvfs"],
                    r["socket_num"], r["version"]) == (task, TASKS[task], "1", "no", "0", "3.3.1"):
                    output.append((task, group, r["nodeid"], r["timestamp"], r["exec_time"]))
    if len(output) != 22270 or len(set(output)) != len(output):
        raise ValueError("Unexpected measurement count or duplicates")
    with (ROOT / "runs.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["task", "hardware", "node", "timestamp", "seconds"])
        writer.writerows(output)
    print(f"Prepared {len(output):,} benchmark observations.")


if __name__ == "__main__":
    prepare()
