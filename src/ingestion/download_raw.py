"""Download the official dataset into data/raw/ (the raw CSVs are not committed to git)."""
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.config import RAW_DIR  # noqa: E402
from src.ingestion.load_raw import DOWNLOAD_URL, RAW_FILES  # noqa: E402

if __name__ == "__main__":
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print("downloading", DOWNLOAD_URL)
    data = urllib.request.urlopen(DOWNLOAD_URL, timeout=600).read()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for m in z.namelist():
            name = Path(m).name
            if name in RAW_FILES or name in ("questions.md", "README.md"):
                (RAW_DIR / name).write_bytes(z.read(m))
                print("  ->", RAW_DIR / name)
