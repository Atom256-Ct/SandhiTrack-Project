"""Download pinned multilingual E5 CPU assets. No model code runs here."""
from pathlib import Path
import hashlib
import shutil
import urllib.request

base = "https://huggingface.co/Xenova/multilingual-e5-small/resolve/761b726dd34fb83930e26aab4e9ac3899aa1fa78/"
folder = Path(__file__).resolve().parents[1] / "local" / "e5"
folder.mkdir(parents=True, exist_ok=True)
for name, digest in [
    ("tokenizer.json", "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39"),
    ("onnx/model_quantized.onnx", "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193")
]:
    target = folder / Path(name).name
    if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
        continue
    tmp = target.with_suffix(".part")
    with urllib.request.urlopen(base + name, timeout=120) as response, tmp.open("wb") as f:
        shutil.copyfileobj(response, f)
    if hashlib.sha256(tmp.read_bytes()).hexdigest() != digest:
        raise ValueError("Search model checksum mismatch")
    tmp.replace(target)
    print("Verified", name)
