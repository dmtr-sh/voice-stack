import re

def detect_text_lang(text: str, fallback: str = "ru") -> str:
    if not text.strip():
        return fallback
    cyr = len(re.findall(r"[а-яА-ЯёЁ]", text))
    lat = len(re.findall(r"[a-zA-Z]", text))
    if cyr == 0 and lat == 0:
        return fallback
    return "ru" if cyr >= lat else "en"

def apply_dictionary(text: str, dict_cfg: dict) -> str:
    res = " ".join(text.split()).strip()
    if not res or not dict_cfg:
        return res

    for wrong, right in dict_cfg.get("exact_words", {}).items():
        pattern = re.compile(rf"(?<!\w){re.escape(wrong)}(?!\w)", flags=re.IGNORECASE)
        res = pattern.sub(right, res)

    for rule in dict_cfg.get("regex_rules", []):
        pat = rule.get("pattern")
        rep = rule.get("replace", "")
        if pat:
            res = re.sub(pat, rep, res, flags=re.IGNORECASE)

    return " ".join(res.split()).strip()

