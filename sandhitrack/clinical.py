"""Deterministic Ayurvedic clinical extraction & monograph-grounded safety rule engine."""
import json
import re
import unicodedata
from pathlib import Path

FIELDS = dict(
    prakriti="प्रकृति", dosha="दोष", dhatu="धातु", agni="अग्नि", ama="आम",
    samprapti="सम्प्राप्ति", dravya="द्रव्य", yoga="योग", matra="मात्रा",
    anupana="अनुपान", pathya="पथ्य", season="ऋतु", medicines="दवाएँ",
    pregnancy="गर्भावस्था", lactation="स्तनपान",
)
SCORES = dict(womac=96, koos=100, shoola=3, shotha=3, atopa=3, stambha=3)
RULES = json.loads((Path(__file__).parent / "data/review_rules.json").read_text(encoding="utf8"))


def structured(obj):
    values = {}
    for key in FIELDS:
        value = obj.get(key, "")
        if not isinstance(value, str) or len(value) > 180:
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
        if not re.fullmatch("[0-9]{1,3}", str(raw)) or int(raw) > high:
            raise ValueError(f"{key} must be between 0 and {high}.")
        values[key] = int(raw)
    return values


def explicit_fields(note):
    """Extract explicit Label: Value pairs with exact contiguous spans."""
    values = {}
    for k, label in FIELDS.items():
        m = re.search(r"(?:^|[;\n।])\s*(?:" + k + "|" + label + r")\s*[:=]\s*([^;\n।]{1,180})(?=[;\n।]|$)", note, re.I)
        if m:
            values[k] = m.group(1).strip()
    return values


def extract_ayurvedic_fields(note):
    """Combine explicit Key:Value labels with natural-prose EN/HI Ayurvedic entity extraction."""
    values = explicit_fields(note)
    norm = unicodedata.normalize("NFKC", note)

    prose_patterns = {
        "prakriti": r"\b(Vata-Kapha|Vata-Pitta|Pitta-Kapha|Vataja?|Pittaja?|Kaphaja?|Tridosha)\s+prakriti\b",
        "dosha": r"\b(Vata-Kapha|Vata-Pitta|Pitta-Kapha|Sandhigata\s+Vata|Vata|Pitta|Kapha|Tridosha)\b|वात-कफ|वात-पित्त|संधिगत\s*वात|वात|कफ|पित्त",
        "dhatu": r"\b(Asthi(?:\s*-\s*Majja)?|Majja|Sandhi|Snayu)\b|अस्थि|मज्जा|संधि",
        "agni": r"\b(Mandagni|Vishamagni|Tikshnagni|Samagni)\b|मंदाग्नि|मन्दाग्नि|विषमाग्नि|तीक्ष्णाग्नि|समाग्नि",
        "ama": r"\b(Sama|Nirama|Ama)\b|साम|निराम|आम",
        "dravya": r"\b(Shallaki|Boswellia|Ashwagandha|Withania|Shunthi|Eranda\s+Taila|Guggulu|Nirgundi)\b|शल्लकी|अश्वगंधा|शुण्ठी|एरण्ड",
        "yoga": r"\b((?:Maha\s*)?Yogaraj(?:a)?\s*Guggul(?:u)?|Maharasnadi\s*Kwath(?:a)?|Mahanarayan(?:a)?\s*Taila|Janu\s*Basti|Abhyanga)\b|योगराज\s*गुग्गुलु|महायोगराज\s*गुग्गुलु|महारास्नादि\s*क्वाथ|महानारायण\s*तैल|जानु\s*बस्ति",
        "anupana": r"\b(Ushna\s+Jala|Sheeta\s+Jala|Warm\s+water|Cold\s+water|Rasnadi\s+Kwatha|Eranda\s+Taila|Dugdha|Ghrita)\b|उष्ण\s*जल|शीत\s*जल|दुग्ध",
        "pathya": r"\b(Pathya|warm\s+(?:light|unctuous)\s+diet|avoid\s+cold\s+exposure)\b|पथ्य",
        "season": r"\b(Grishma|Sharad|Varsha|Hemanta|Shishira|Vasanta)\b|ग्रीष्म|शरद|वर्षा|हेमंत",
        "medicines": r"\b(Ibuprofen(?:\s+\d+\s*mg)?|Diclofenac(?:\s+\d+\s*mg)?|Aspirin(?:\s+\d+\s*mg)?|Warfarin|Clopidogrel|Prednisolone|NSAIDs?)\b|इबुप्रोफेन|डाइक्लोफेनाक|वारफरिन",
    }
    for key, pat in prose_patterns.items():
        if key not in values:
            m = re.search(pat, norm, re.I)
            if m:
                values[key] = m.group(0).strip()
    if "matra" not in values:
        # Strip allopathic drug + dose tokens first so NSAID mg never shadows Ayurvedic matra.
        cleaned_for_dose = re.sub(
            r"\b(?:Ibuprofen|Diclofenac|Aspirin|Naproxen|Paracetamol|Prednisolone)\s+\d+(?:\.\d+)?\s*(?:mg|g|ml)\b",
            "", norm, flags=re.I,
        )
        m_dose = re.search(
            r"\b(\d+(?:\.\d+)?\s*(?:mg|g|gm|grams?|ml|tabs?|tablets?|caps?|capsules?)(?:\s*(?:OD|BD|TID|BID|twice\s+daily|once\s+daily|daily))?)\b",
            cleaned_for_dose, re.I,
        )
        if m_dose:
            values["matra"] = m_dose.group(1).strip()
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


def _parse_daily_dose(text, expected_unit):
    """Estimate daily mg or ml from matra/plan text; returns None if unspecified."""
    freq = 1
    if re.search(r"\b(?:BD|BID|twice\s+daily|दो\s+बार)\b", text, re.I):
        freq = 2
    elif re.search(r"\b(?:TID|TDS|thrice\s+daily|तीन\s+बार)\b", text, re.I):
        freq = 3
    elif re.search(r"\b(?:QID|four\s+times)\b", text, re.I):
        freq = 4
    if expected_unit == "mg":
        m = re.search(r"(\d+(?:\.\d+)?)\s*(g|gm|grams?|mg|मिग्रा|ग्राम)\b", text, re.I)
        if not m:
            return None
        val, unit = float(m.group(1)), m.group(2).casefold()
        mg = val * 1000.0 if unit in ("g", "gm", "gram", "grams", "ग्राम") else val
        return mg * (1 if re.search(r"/day|daily|प्रतिदिन", text, re.I) and freq == 1 else freq)
    if expected_unit == "ml":
        m = re.search(r"(\d+(?:\.\d+)?)\s*(ml|मिली)\b", text, re.I)
        if not m:
            return None
        return float(m.group(1)) * freq
    return None


def check(obj, age=""):
    attrs = structured(obj)
    text = " ".join(str(obj.get(k, "")) for k in ("note", "finding", "plan", "rationale"))
    attrs = {**extract_ayurvedic_fields(str(obj.get("note", ""))), **attrs}
    combined = unicodedata.normalize("NFKC", text + " " + " ".join(attrs.values())).casefold()

    flags = []
    seen_codes = set()
    hard_blocks = []

    def flag(code, severity="warning", extra=""):
        if code in seen_codes:
            return
        seen_codes.add(code)
        msg = RULES["messages"].get(code, code)
        if extra:
            msg = f"{msg} ({extra})"
        flags.append({"code": code, "severity": severity, "message": msg})
        if severity == "block":
            hard_blocks.append(msg)

    for key, pattern in RULES["patterns"].items():
        if re.search(pattern, combined, re.I):
            flag(key, "high" if key in ("pregnancy", "anticoagulant") else "warning")
    for field in ("pregnancy", "lactation"):
        if attrs.get(field, "").casefold() in ("yes", "unknown", "हाँ", "अज्ञात"):
            flag(field, "high" if field == "pregnancy" else "warning")

    if age == "Under 18" or re.search(r"\b(child|pediatric|paediatric|infant)\b|बच्च", combined):
        flag("pediatric", "warning")
    if age in ("65–74", "75+") or "geriatric" in combined:
        flag("older", "info")

    if re.search(RULES["override_patterns"], combined, re.I):
        flag("formulation_override", "block")
    if re.search(RULES["toxic_schedule_e1"], combined, re.I):
        flag("toxic_dravya", "block")

    matched_monographs = []
    for key, mono in RULES["monographs"].items():
        if re.search(mono["pattern"], combined, re.I):
            matched_monographs.append((key, mono))

    formulation = bool(matched_monographs) or any(attrs.get(k) for k in ("dravya", "yoga", "matra", "anupana")) or any(
        re.search(pattern, combined, re.I) for pattern in RULES["formulations"]
    )

    if formulation:
        if "pregnancy" in seen_codes and any(m.get("pregnancy_block") for _, m in matched_monographs):
            flag("pregnancy", "block", "Systemic formulation blocked in pregnancy")
            # Upgrade existing pregnancy flag severity to block
            for f in flags:
                if f["code"] == "pregnancy":
                    f["severity"] = "block"
            hard_blocks.append(RULES["messages"]["pregnancy"])
        if "lactation" in seen_codes and any(m.get("lactation_block") for _, m in matched_monographs):
            for f in flags:
                if f["code"] == "lactation":
                    f["severity"] = "block"
            hard_blocks.append(RULES["messages"]["lactation"])

        for _, mono in matched_monographs:
            m_mono = re.search(mono["pattern"], combined, re.I)
            win_start = max(0, (m_mono.start() if m_mono else 0) - 25)
            win_end = min(len(combined), (m_mono.end() if m_mono else len(combined)) + 65)
            local_win = combined[win_start:win_end]
            if mono["route"] == "external":
                has_ext = any(re.search(rf"\b{t}\b", local_win, re.I) for t in mono.get("external_terms", []))
                has_oral = any(re.search(rf"\b{t}\b", local_win, re.I) for t in mono.get("oral_block_terms", []))
                if has_oral and not has_ext:
                    flag("route_violation", "block", mono["label"])
            anu_text = attrs.get("anupana", "") + " " + combined
            if mono.get("incompatible_anupana") and any(t in anu_text for t in mono["incompatible_anupana"]):
                flag("anupana_mismatch", "warning", mono["label"])
            dose_src = attrs.get("matra", "") or local_win
            unit = mono.get("max_daily_unit")
            if unit:
                daily = _parse_daily_dose(dose_src, unit)
                limit = mono.get("max_daily_mg") if unit == "mg" else mono.get("max_daily_ml")
                if daily is not None and limit is not None and daily > limit:
                    flag("matra_exceeded", "block", f"{mono['label']}: {int(daily)}{unit}/day > {limit}{unit}/day limit")

        if any(f["code"] in ("nsaid", "anticoagulant", "steroid") for f in flags):
            sev = "block" if "anticoagulant" in seen_codes else "warning"
            flag("interaction", sev)
            if sev == "block":
                hard_blocks.append(RULES["messages"]["interaction"])

        # Preserve review probe coverage + monograph advisories
        if not matched_monographs:
            flag("formulation", "warning")
        else:
            flag("formulation", "info", ", ".join(m["label"] for _, m in matched_monographs))

        if attrs.get("matra", "").casefold() in ("unspecified", "unknown", "") and not any(f["code"] == "matra_exceeded" for f in flags):
            matra_explicit_unspec = attrs.get("matra", "").casefold() in ("unspecified", "unknown")
            flag("matra", "block" if matra_explicit_unspec else "info")
        if attrs.get("anupana", "").casefold() in ("unverified", "unspecified", "unknown", ""):
            flag("anupana", "warning" if attrs.get("anupana", "").casefold() == "unverified" else "info")

        if any(m.get("ama_caution") for _, m in matched_monographs) or attrs.get("ama", "").casefold() in ("sama", "unknown", "") or attrs.get("agni", "").casefold() == "mandagni":
            flag("agni", "info")
        if re.search(r"grishma|sharad|pitta|ग्रीष्म|शरद", combined, re.I) or attrs.get("yoga", ""):
            flag("season", "info")

    if hard_blocks:
        status = "hold"
        hold_reason = hard_blocks[0]
    elif flags:
        status = "review"
        hold_reason = ""
    else:
        status = "unassessed"
        hold_reason = ""

    return {
        "flags": flags,
        "status": status,
        "hold_reason": hold_reason,
        "monographs_matched": [m["label"] for _, m in matched_monographs],
        "policy": RULES["version"],
    }
