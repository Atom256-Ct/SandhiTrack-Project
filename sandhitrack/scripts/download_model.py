"""Download a fixed publisher revision after access is granted on Hugging Face."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from worker import DEFAULT_MODEL, MODEL_ID, REVISION

if __name__ == "__main__":
    from huggingface_hub import snapshot_download
    snapshot_download(MODEL_ID, revision=REVISION, local_dir=str(DEFAULT_MODEL))
    print(f"Saved {MODEL_ID} at {REVISION} to {DEFAULT_MODEL}")
