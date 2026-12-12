"""Local AyurParam process. Loads the official checkpoint once; only selects note spans."""
import argparse
import hashlib
import json
import os
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from grounding import DraftIndex

MODEL_ID = "bharatgenai/AyurParam"
REVISION = "b98a2c78ac3c2560c4f88fe5fbb0d95912309d7d"
DEFAULT_MODEL = Path(__file__).resolve().parent / "local" / "AyurParam"
PUBLISHER_BLOBS = {
    "config.json": "212c2e30a795ef033f2a9756a2d16b5d2217fd6d",
    "config_parambharatgen.py": "391f3ffdd07bea2f3c87463510d8c3d918d3fb5c",
    "modeling_parambharatgen.py": "8ded1dbab427ae8a65517483b6650f220b64a138",
}
ROLES = {
    "finding": "the observed symptom, function or examination finding",
    "plan": "the plan already documented by the practitioner",
    "rationale": "the practitioner's reason for that plan",
}
ANSWER_PREFIX = "<assistant> "


def digit_continuations(tokenizer):
    """Find the next token after the exact answer prefix, including its space."""
    prefix = tokenizer.encode(ANSWER_PREFIX, add_special_tokens=False)
    digits = []
    for n in range(10):
        encoded = tokenizer.encode(ANSWER_PREFIX + str(n), add_special_tokens=False)
        if encoded[:-1] != prefix:
            raise ValueError("The tokenizer cannot score a digit after the answer prefix.")
        digits.append(encoded[-1])
    if len(set(digits)) != 10:
        raise ValueError("The tokenizer does not distinguish all ten answer digits.")
    return digits


def spans(note):
    rows = []
    for match in re.finditer(r"[^\n.!?।]+(?:[.!?।]+|(?=\n|$))", note):
        value = match.group().strip()
        if value:
            start = match.start() + len(match.group()) - len(match.group().lstrip())
            rows.append({"text": value, "start": start, "end": start + len(value)})
    if not 1 <= len(rows) <= 9:
        raise ValueError("Use one to nine short sentences, or enter the decision manually.")
    return rows


def draft_inputs(tokenizer, limit, numbered, key, examples, passages):
    question = (f"Note sentences:\n{numbered}\n<user> Which single sentence records {ROLES[key]}? "
                f"Reply with its number. Reply 0 when absent. {ANSWER_PREFIX}")
    hints = [f"Example of {key}: {examples[key]}"] if key in examples else []
    hints.extend(f"Example of {label}: {text}" for label,text in examples.items() if label != key)
    if key == "finding" and passages:
        source = passages[0]
        hints.append(f"Terminology only [{source['id']}]: {source['span']} ({source['concept']})")
    while True:
        prefix = ""
        if hints:
            prefix = "Reference material only:\n" + "\n".join(hints) + "\nSelect only from the following note.\n"
        inputs = tokenizer("<context> " + prefix + question, return_tensors="pt")
        if inputs.input_ids.shape[1] + 1 <= limit:
            return inputs
        if not hints:
            raise ValueError("This note exceeds the model context. Shorten it or enter manually.")
        hints.pop()


def retrieval_bias(key, evidence):
    # A lexical match shared by different roles is weak evidence for either one.
    margins = []
    for roles in evidence:
        other = max((score for role,score in roles.items() if role != key),default=0.0)
        margins.append(max(-4.0,min(4.0,roles.get(key,0.0)-other)))
    # Prefer absence only if every sentence has stronger evidence for another role.
    return [max(0.0,-max(margins)), *margins]


class Extractor:
    def __init__(self, path, device):
        for filename, expected in PUBLISHER_BLOBS.items():
            content = (path / filename).read_bytes()
            header = f"blob {len(content)}\0".encode()
            if hashlib.sha1(header + content).hexdigest() != expected:
                raise ValueError(f"{filename} differs from the pinned AyurParam release.")
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.torch = torch
        self.lock = threading.Lock()
        self.index = DraftIndex()
        self.tokenizer = AutoTokenizer.from_pretrained(str(path), local_files_only=True, trust_remote_code=False)
        self.digit_ids = digit_continuations(self.tokenizer)
        options = {"local_files_only": True, "trust_remote_code": True, "low_cpu_mem_usage": True}
        if device == "cuda4":
            if not torch.cuda.is_available():
                raise ValueError("CUDA PyTorch is required for 4-bit GPU inference.")
            from transformers import BitsAndBytesConfig
            options.update(device_map={"": 0}, quantization_config=BitsAndBytesConfig(
                load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16))
        else:
            options.update(torch_dtype=torch.float32, device_map={"": "cpu"})
        self.model = AutoModelForCausalLM.from_pretrained(str(path), **options).eval()
        self.limit = min(2048, getattr(self.model.config, "max_position_embeddings", 2048))

    def extract(self, note, *, use_retrieval=True):
        rows = spans(note)
        numbered = "\n".join(f"{n}. {r['text']}" for n, r in enumerate(rows, 1))
        fields = {}
        examples, passages = self.index.context(note) if use_retrieval else ({}, [])
        evidence = [self.index.role_evidence(row["text"]) for row in rows] if use_retrieval else []
        with self.lock, self.torch.inference_mode():
            for key in ROLES:
                inputs = draft_inputs(self.tokenizer,self.limit,numbered,key,examples,passages).to(self.model.device)
                logits = self.model(**inputs, use_cache=False).logits[0, -1]
                scores = logits[self.digit_ids[:len(rows) + 1]]
                if evidence:
                    scores = scores + scores.new_tensor(retrieval_bias(key,evidence))
                idx = int(scores.argmax().item())
                fields[key] = rows[idx - 1] if idx else None
        return fields


class Handler(BaseHTTPRequestHandler):
    def send_json(self, code, value):
        body = json.dumps(value).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {"model": MODEL_ID, "ready": True, "device": self.server.device, "drafting":"local-rag-v1"})
        else:
            self.send_json(404, {})

    def do_POST(self):
        if self.path != "/extract" or self.headers.get_content_type() != "application/json" or self.headers.get("Origin"):
            return self.send_json(403, {})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 20000:
                raise ValueError("Invalid input size.")
            note = json.loads(self.rfile.read(length))["note"]
            if not isinstance(note, str) or not 0 < len(note) <= 3000:
                raise ValueError("Invalid note.")
            self.send_json(200, {"model": MODEL_ID, "fields": self.server.extractor.extract(note)})
        except (ValueError, KeyError, TypeError) as exc:
            self.send_json(422, {"error": str(exc)})
        except Exception:
            self.send_json(503, {"error": "Inference failed. Check available memory and use manual entry."})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--device", choices=["cpu","cuda4"], default="cpu")
    args = parser.parse_args()
    if not (args.model_dir / "config.json").is_file():
        sys.exit("AyurParam checkpoint missing. See README.md, Local model setup.")
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ.setdefault("HF_MODULES_CACHE", str(DEFAULT_MODEL.parent / "modules"))
    extractor = Extractor(args.model_dir.resolve(), args.device)
    server = ThreadingHTTPServer(("127.0.0.1", 8742), Handler)
    server.extractor, server.device = extractor, args.device
    print("AyurParam loaded on http://127.0.0.1:8742", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
