"""Synthetic documentation only. No dose, interaction or prescription clearance."""
import json
import re
import unicodedata
from pathlib import Path

FIELDS = dict(prakriti="प्रकृति", dosha="दोष", dhatu="धातु", agni="अग्नि", ama="आम",
              samprapti="सम्प्राप्ति", dravya="द्रव्य", yoga="योग", matra="मात्रा",
              anupana="अनुपान", pathya="पथ्य", season="ऋतु", medicines="दवाएँ",
              pregnancy="गर्भावस्था", lactation="स्तनपान")
SCORES = dict(womac=96, koos=100, shoola=3, shotha=3, atopa=3, stambha=3)
RULES = json.loads((Path(__file__).parent/"data/review_rules.json").read_text(encoding="utf8"))


def structured(obj):
    values = {}
    for key in FIELDS:
        value = obj.get(key, "")
        if not isinstance(value,str) or len(value)>180:
            raise ValueError("Check " + key + " (180 characters maximum).")
        if value.strip():
            values[key] = value.strip()
    return values


def outcomes(obj):
    values = {}
    for key, high in SCORES.items():
        raw = obj.get(key)
        if raw is None or raw == "":
            continue
        if not re.fullmatch("[0-9]{1,3}", str(raw)) or int(raw)>high:
            raise ValueError(f"{key} must be between 0 and {high}.")
        values[key] = int(raw)
    return values


def explicit_fields(note):
    """Only extract an explicit label followed by a contiguous source span."""
    values = {}
    for k, label in FIELDS.items():
        m = re.search(r"(?:^|[;\n।])\s*(?:"+k+"|"+label+r")\s*[:=]\s*([^;\n।]{1,180})(?=[;\n।]|$)", note, re.I)
        if m:
            values[k] = m.group(1).strip()
    return values


def scrub(note, name=""):
    """Length-preserving redaction supports exact offset checks. Fictional data only."""
    patterns = [r"[\w.+-]+@[\w.-]+\.\w+", r"(?<!\d)\+?\d(?:[ ()-]*\d){7,15}(?!\d)",
                r"(?<!\w)(?:patient name|name|नाम|address|पता|mrn|aadhaar|abha|dob|phone)\s*[:=]\s*[^;\n।]+",
                r"(?<![\w\u0900-\u097f])(?:mr|mrs|ms|dr)\.?[ \t]+[^\W\d_](?:[^\W\d_]|[\u0900-\u0963])*(?:[ \t]+[^\W\d_](?:[^\W\d_]|[\u0900-\u0963])*)?"]
    if name.strip():
        patterns.append(r"(?<![\w\u0900-\u097f])" + re.escape(name.strip()) + r"(?![\w\u0900-\u097f])")
    for pattern in patterns:
        note = re.sub(pattern, lambda m: re.sub(r"[^\s.!?।]", "█", m.group()), note, flags=re.I)
    return note


def check(obj, age=""):
    attrs = structured(obj)
    text = " ".join(str(obj.get(k,"")) for k in ("note","finding","plan","rationale"))
    attrs = {**explicit_fields(str(obj.get("note",""))), **attrs}
    text = unicodedata.normalize("NFKC", text+" "+" ".join(attrs.values())).casefold()
    flags = []
    def flag(code):
        flags.append({"code":code, "message":RULES["messages"][code]})
    for key, pattern in RULES["patterns"].items():
        if re.search(pattern, text, re.I):
            flag(key)
    for field in ("pregnancy","lactation"):
        if attrs.get(field,"").casefold() in ("yes","unknown","हाँ","अज्ञात") and not any(f["code"]==field for f in flags):
            flag(field)
    if age=="Under 18" or re.search(r"\b(child|pediatric|paediatric|infant)\b|बच्च",text):
        flag("pediatric")
    if age in ("65–74","75+") or "geriatric" in text:
        flag("older")
    formulation = any(attrs.get(k) for k in ("dravya","yoga","matra","anupana")) or any(
        re.search(pattern, text, re.I) for pattern in RULES["formulations"])
    if formulation:
        flag("formulation")
        flag("matra")
        flag("anupana")
        flag("season")
        flag("agni")
        if any(f["code"] in ("nsaid","anticoagulant","steroid") for f in flags):
            flag("interaction")
    return {"flags":flags, "status":"hold" if formulation else "review" if flags else "unassessed",
            "policy":RULES["version"]}
