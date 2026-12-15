"""Local multilingual E5 small on CPU. Model assets are downloaded separately."""
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "local/e5"
_lock = threading.Lock()
_model = None


class Index:
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.codec = Tokenizer.from_file(str(ROOT / "tokenizer.json"))
        self.codec.enable_truncation(max_length=192)
        self.codec.enable_padding(pad_id=1, pad_token="<pad>")
        config = ort.SessionOptions()
        config.intra_op_num_threads = 2
        self.model = ort.InferenceSession(str(ROOT / "model_quantized.onnx"), config, providers=["CPUExecutionProvider"])
        self.contents = None

    def embed(self, texts):
        import numpy as np
        encoded = self.codec.encode_batch(texts)
        ids = np.asarray([s.ids for s in encoded], dtype=np.int64)
        mask = np.asarray([s.attention_mask for s in encoded], dtype=np.int64)
        params = dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids))
        outputs = self.model.run(None, {p.name: params[p.name] for p in self.model.get_inputs()})[0]
        pooled = (outputs * mask[..., None]).sum(axis=1)
        return pooled / np.maximum(1e-8, np.linalg.norm(pooled,axis=1,keepdims=True))

    def rank(self, query, contents):
        if contents != self.contents:
            self.vectors = self.embed(["passage: " + text for text in contents])
            self.contents = contents
        return (self.vectors @ self.embed(["query: " + query])[0]).tolist()


def scores(query, contents):
    global _model
    if not (ROOT / "model_quantized.onnx").exists():
        return []
    with _lock:
        if _model is None:
            try:
                _model = Index()
            except (ImportError, OSError, RuntimeError, ValueError):
                return []
        return _model.rank(query, contents)
