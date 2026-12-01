"""Download the pinned official 2B model files and verify Git/LFS object IDs."""
import hashlib
import json
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
revision = "89644892e4d85e24eaac8bacfd4f463576704203"
target = root / "weights/Qwen3-VL-2B-Instruct"
target.mkdir(parents=True, exist_ok=True)
for item in json.loads((root / "results/qwen2_files.json").read_text()):
    name = item["path"]
    if name in {"README.md", ".gitattributes"}:
        continue
    final = target / name
    partial = final.with_suffix(final.suffix + ".partial")
    if not final.exists():
        subprocess.run(["curl", "-fsSL", "--retry", "2", "--max-time", "1200", "-C", "-", "-o", str(partial),
                        f"https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct/resolve/{revision}/{name}?download=true"], check=True)
    src = final if final.exists() else partial
    with src.open("rb") as f:
        if "lfs" in item:
            got = hashlib.file_digest(f, "sha256").hexdigest()
            expected = item["lfs"]["oid"]
        else:
            got = hashlib.sha1(f"blob {item['size']}\0".encode() + f.read()).hexdigest()
            expected = item["oid"]
    if src.stat().st_size != item["size"] or got != expected:
        raise ValueError(f"unexpected size or digest for {name}")
    if src == partial:
        partial.replace(final)
    print(name, got, flush=True)
