"""Local AyurParam process. Loads the official checkpoint once; only selects note spans."""
import argparse
import hashlib
import hmac
import itertools
import math
import json
import os
import re
import secrets
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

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
SCHEMA = """Label one note sentence as a JSON object. F = symptom or exam finding, P = documented plan, R = reason, X = unrelated or absent. Never give advice.
Pain at rest. => {"role":"F"}
Reassess next week. => {"role":"P"}
The prior log is incomplete. => {"role":"R"}
चलने में कठिनाई। => {"role":"F"}
अगली बार जाँच करेंगे। => {"role":"P"}
क्योंकि पिछली जाँच अधूरी थी। => {"role":"R"}
नाम गुप्त है। => {"role":"X"}"""
LABELS = "FPRX"
PREFIX = '<assistant> {"role":"'
CUES = [
    r"\b(?:cough|headache|itching|fever|dizziness|fatigue|rash|nausea|uncomfortable|discomfort|soreness|ache|aching|breathless|bloating)\b|pain|stiff|swoll|swelling|difficulty|reported|examiner|observed|paused|used a rail|trembl|complaint|दर्द|जकड़|सूजन|कठिनाई|रुकना|पीडा|शूल|शोथ|स्तम्भ|वेदना|खाँसी|खांसी|थकान|बुखार|चक्कर|खुजली",
    r"^(?:please\s+|will\s+)?(?:review|recheck|keep|bring|continue|compare|record|document|repeat|note |reassess|monitor|track|check|schedule|follow up)\b|(?:करें|देखें|लिखें|गिनें|रखें|बताएँ|मापें|समीक्षा करें)(?:गे)?(?:\s|[।.]|$)|अगली|पुनः|लेखनीय|परीक्षणीय",
    r"because|reason|rationale|so that|in order to|records how|to compare|help|prior |previous|earlier|last time|unclear|incomplete|varied|capture|across|between visits|wants to|क्योंकि|इसलिए|पहले की|पिछल|मदद|अधूर|यतः|पूर्व|हेतु",
]


# A heading supplied in a note takes precedence over overlapping vocabulary.
HEADINGS = (
    r"finding|observation|symptoms?|complaint|अवलोकन|लक्षण|लक्षणम्",
    r"plan|planned care|follow[- ]up plan|योजना|कार्ययोजना",
    r"rationale|reason|justification|कारण|कारणम्|हेतु",
)


def assign_roles(rows, scores):
    """Global constrained decoder. Allow absent fields, forbid span reuse."""
    weights = []
    for row, logits in zip(rows, scores):
        text = row["text"]
        matches = [bool(re.search(pattern, text, re.I)) for pattern in CUES]
        heading = next((i for i,h in enumerate(HEADINGS) if re.match(
            rf"^(?:{h})\s*[:=–—-]\s*\S", text, re.I)), None)
        # A directive may mention a symptom or a past visit without being a finding.
        if heading is not None:
            weights.append([10 if i==heading else -10 for i in range(3)])
        elif "█" in text and not re.search(r"[^\W\d_]",text):
            weights.append([-10]*3)
        elif re.match(r"^(?:dosha|dhatu|agni|ama|matra|dravya|anupana|prakriti|samprapti|yoga|pathya|दोष|धातु|अग्नि|आम|मात्रा|द्रव्य|अनुपान|प्रकृति|सम्प्राप्ति|योग|पथ्य)\s*[:=]",text,re.I):
            weights.append([-10]*3)
        else:
            if matches[1] and not re.match(r"^(?:because|since|क्योंकि|यतः)",text,re.I):
                matches = [False, True, False]
            elif matches[2] and matches[0] and re.match(r"^(?:because|the previous|previously|earlier|पिछल|क्योंकि|पूर्व)", text,re.I):
                matches[0] = False
            weights.append([math.tanh((v - logits[3]) / 3) + (3 if matches[i] else -1 if any(matches) else 0)
                            for i, v in enumerate(logits[:3])])
    def score(choice):
        return sum(weights[n][k] for k, n in enumerate(choice) if n >= 0)
    candidates = (c for c in itertools.product(range(-1,len(rows)), repeat=3)
                  if len(set(c) - {-1}) == sum(n >= 0 for n in c))
    choice = max(candidates, key=score)
    return {key: rows[n] if n >= 0 else None for key, n in zip(ROLES, choice)}


def spans(note, max_sentences=9):
    rows = []
    for match in re.finditer(r"[^\n.!?।]+(?:[.!?।]+|(?=\n|$))", note):
        value = match.group().strip()
        if value:
            start = match.start() + len(match.group()) - len(match.group().lstrip())
            rows.append({"text": value, "start": start, "end": start + len(value)})
    if not rows:
        raise ValueError("Use one to nine short sentences, or enter the decision manually.")
    if max_sentences is not None and len(rows) > max_sentences:
        raise ValueError("Use one to nine short sentences, or enter the decision manually.")
    return rows


def extract_spans(note):
    rows = spans(note, max_sentences=None)
    if len(rows) <= 9:
        return rows
    # Keep first, last, and highest clinical-cue sentences within the 9-row decoder ceiling.
    scored = []
    for idx, r in enumerate(rows):
        cue_hits = sum(bool(re.search(pat, r["text"], re.I)) for pat in CUES)
        boundary_bonus = 2 if idx in (0, len(rows) - 1) else 0
        scored.append((cue_hits + boundary_bonus, idx, r))
    top_indices = sorted(idx for _, idx, _ in sorted(scored, key=lambda x: (-x[0], x[1]))[:9])
    return [rows[i] for i in top_indices]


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
        self.tokenizer = AutoTokenizer.from_pretrained(str(path), local_files_only=True, trust_remote_code=False)
        self.label_ids = []
        for label in LABELS:
            ids = self.tokenizer.encode(PREFIX + label, add_special_tokens=False)
            if self.tokenizer.encode(PREFIX, add_special_tokens=False) != ids[:-1]:
                raise ValueError("Unstable JSON label boundary.")
            self.label_ids.append(ids[-1])
        if len(set(self.label_ids)) != 4:
            raise ValueError("Non-distinct label ids.")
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

    def warm(self):
        with self.lock, self.torch.inference_mode():
            prompt = f"<context> {SCHEMA}\nReference wording only: \n<user> \"Pain at rest.\"\n{PREFIX}"
            inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
            _ = self.model(**inputs, use_cache=False).logits[0, -1]

    def extract(self, note, context=()):
        rows = extract_spans(note)
        if len(self.tokenizer.encode(note)) > 450:
            raise ValueError("Shorten the note.")
        evidence = "\n".join(context[:3])
        if len(self.tokenizer.encode(evidence)) > 900:
            raise ValueError("Reference context is too long.")
        scores = []
        with self.lock, self.torch.inference_mode():
            for row in rows:
                prompt = f"<context> {SCHEMA}\nReference wording only: {evidence}\n<user> {json.dumps(row['text'], ensure_ascii=False)}\n{PREFIX}"
                inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
                if inputs.input_ids.shape[1] + 448 > self.limit:
                    raise ValueError("Context limit exceeded.")
                logits = self.model(**inputs, use_cache=False).logits[0, -1]
                scores.append(logits[self.label_ids].float().tolist())
        return assign_roles(rows, scores)


def worker_secret(create=False):
    secret = os.getenv("WORKER_BEARER_SECRET")
    if secret is None:
        path = DEFAULT_MODEL.parent/"worker.key"
        if create and not path.is_file():
            path.parent.mkdir(exist_ok=True, parents=True)
            with path.open("x",encoding="ascii") as f:
                f.write(secrets.token_urlsafe(32))
        if path.is_file():
            secret = path.read_text(encoding="ascii").strip()
    if secret is not None and (len(secret)<32 or not secret.isascii() or not secret.isprintable()):
        raise RuntimeError("Invalid worker secret.")
    return secret or ""


def authorized(handler):
    secret = getattr(handler.server,"secret",None)
    if secret is None:
        secret = worker_secret()
    if secret:
        return len(secret) >= 32 and hmac.compare_digest(
            handler.headers.get("Authorization","").encode(), ("Bearer " + secret).encode())
    return handler.headers.get("Host","").split(":")[0] in ("localhost","127.0.0.1")


class Handler(BaseHTTPRequestHandler):
    def send_json(self, code, value):
        body = json.dumps(value).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not authorized(self):
            return self.send_json(403, {})
        if self.path == "/health":
            self.send_json(200, {"model": MODEL_ID, "ready": True, "warmed": getattr(self.server, "warmed", True), "device": self.server.device, "drafting": "structured", "context": "optional"})
        else:
            self.send_json(404, {})

    def do_POST(self):
        if not authorized(self) or self.path != "/extract" or self.headers.get_content_type() != "application/json" or self.headers.get("Origin"):
            return self.send_json(403, {})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 32768:
                raise ValueError("Invalid input size.")
            payload = json.loads(self.rfile.read(length))
            note = payload["note"]
            context = payload.get("context", [])
            if not isinstance(context, list) or len(context)>3 or any(not isinstance(x,str) or len(x)>700 for x in context):
                raise ValueError("Invalid source context.")
            if not isinstance(note, str) or not 0 < len(note) <= 3000:
                raise ValueError("Invalid note.")
            self.send_json(200, {"model": MODEL_ID, "fields": self.server.extractor.extract(note, context) if context else self.server.extractor.extract(note)})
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
    secret = worker_secret(create=True)
    extractor = Extractor(args.model_dir.resolve(), args.device)
    extractor.warm()
    server = ThreadingHTTPServer(("127.0.0.1", 8742), Handler)
    server.secret = secret
    server.warmed = True
    server.extractor, server.device = extractor, args.device
    print("AyurParam loaded on http://127.0.0.1:8742", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
