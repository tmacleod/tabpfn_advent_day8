"""Download the two PhysioNet beat databases (ODC-By 1.0, about 140 MB) and the UCI hospital table (CC BY 4.0) into data/."""
import io
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1] / "data" / "raw"
URL = "https://physionet.org/files/{db}/1.0.0/{name}"
HOSPITAL = "https://archive.ics.uci.edu/static/public/296/diabetes+130-us+hospitals+for+years+1999-2008.zip"


def fetch(job):
    db, name = job
    out = ROOT / db / name
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(out.suffix + ".part")
        tmp.write_bytes(urlopen(URL.format(db=db, name=name), timeout=120).read())
        tmp.rename(out)


if __name__ == "__main__":
    for db in ("mitdb", "svdb"):
        fetch((db, "RECORDS"))
        recs = (ROOT / db / "RECORDS").read_text().split()
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(fetch, [(db, f"{r}.{e}") for r in recs for e in ("hea", "atr", "dat")]))
        print(db, len(recs), "recordings")
    if not (ROOT.parent / "diabetic_data.csv").exists():
        zipfile.ZipFile(io.BytesIO(urlopen(HOSPITAL, timeout=120).read())).extract("diabetic_data.csv", ROOT.parent)
    print("hospital table ready")
