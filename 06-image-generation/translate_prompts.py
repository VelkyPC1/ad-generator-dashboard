#!/usr/bin/env python3
"""
Translate prompts.json copy fields into target languages via Gemini.

Usage:
    python3 translate_prompts.py \
        --source path/to/prompts.json \
        --langs cs,pl,sl,hr,sr,bs,hu,ro,bg,uk,de,it,el,en

Produces prompts-{lang}.json next to source.
"""
import argparse
import json
import os
import re
import sys
import time
from copy import deepcopy
from pathlib import Path

try:
    import google.generativeai as genai
except ImportError:
    print("Install: pip install google-generativeai", file=sys.stderr); sys.exit(1)

API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    print("Error: GEMINI_API_KEY missing", file=sys.stderr); sys.exit(1)
genai.configure(api_key=API_KEY)
MODEL = "gemini-2.0-flash"

TRANSLATE_KEYS = {
    "headline","subhead","body","cta","review_1","review_2",
    "caption","handwritten_note","label_before","label_after",
    "post_title","post_body","brand_strengths","competitor_weaknesses",
    "press_intro","press_logos","publication","clean_label","value_prop",
    "promo","promo_line","offer_badge","ticker","review_attribution",
    "helpfulness_count","review_count_line","attribution","category_tag",
    "subname","product_name","reviewer","reviewer_name","date",
}
INDEXED_PREFIXES = ("benefit_","bullet_","strength_","weakness_","competitor_",
                    "acme_","advantage_","attribute_","callout_","bubble_",
                    "label_","value_","ingredient_","highlight_","stat_",
                    "note_line_","reviewer_","icon_","stat_")

# Don't translate icon definitions (technical English)
SKIP_VALUES = {"leaf icon","moon icon","shield icon","test tube icon","star icon","check icon","x icon"}

LANG_NAMES = {
    "cs": "Czech", "pl": "Polish", "sl": "Slovenian",
    "hr": "Croatian", "sr": "Serbian (Latin script, NOT Cyrillic)", "bs": "Bosnian",
    "hu": "Hungarian", "ro": "Romanian",
    "bg": "Bulgarian (Cyrillic script)", "uk": "Ukrainian (Cyrillic script)",
    "de": "German", "it": "Italian",
    "el": "Greek", "en": "English (international)",
}

# Reviewer name pools per lang
REVIEWER_NAMES = {
    "cs": ["Marie K.","Jana P.","Lucie H.","Eva M.","Zuzana B."],
    "pl": ["Maria K.","Joanna P.","Lucja H.","Ewa M.","Zuzanna B."],
    "sl": ["Marija K.","Jana P.","Lucija H.","Eva M.","Zuzana B."],
    "hr": ["Marija K.","Ivana P.","Ana H.","Petra M.","Sanja B."],
    "sr": ["Marija K.","Jovana P.","Ana H.","Milica M.","Sanja B."],
    "bs": ["Amra K.","Lejla P.","Edina H.","Selma M.","Adisa B."],
    "hu": ["Mária K.","Eszter P.","Júlia H.","Anna M.","Zsuzsanna B."],
    "ro": ["Maria K.","Ioana P.","Andreea H.","Elena M.","Cristina B."],
    "bg": ["Мария К.","Иванка П.","Десислава Х.","Елена М.","Цветана Б."],
    "uk": ["Марія К.","Олена П.","Ірина Х.","Катерина М.","Світлана Б."],
    "de": ["Maria K.","Anna P.","Sabine H.","Petra M.","Christina B."],
    "it": ["Maria K.","Giulia P.","Francesca H.","Anna M.","Chiara B."],
    "el": ["Μαρία Κ.","Ελένη Π.","Σοφία Χ.","Ιωάννα Μ.","Αθηνά Β."],
    "en": ["Mary K.","Sarah P.","Emma H.","Anna M.","Christina B."],
}

PRODUCT_NAME = {
    "cs": "Magnesium chelát (bisglycinát)",
    "pl": "Magnez chelat (bisglicynian)",
    "sl": "Magnezij kelat (bisglicinat)",
    "hr": "Magnezij helat (bisglicinat)",
    "sr": "Magnezijum helat (bisglicinat)",
    "bs": "Magnezijum helat (bisglicinat)",
    "hu": "Magnézium-kelát (bisglicinát)",
    "ro": "Magneziu chelat (bisglicinat)",
    "bg": "Магнезий хелат (бисглицинат)",
    "uk": "Магній хелат (бісгліцинат)",
    "de": "Magnesium-Chelat (Bisglycinat)",
    "it": "Magnesio chelato (bisglicinato)",
    "el": "Μαγνήσιο χηλικό (δισγλυκινικό)",
    "en": "Magnesium chelate (bisglycinate)",
}


def should_translate(key, value):
    if not isinstance(value, str) or not value.strip(): return False
    if value in SKIP_VALUES: return False
    if key in TRANSLATE_KEYS: return True
    for prefix in INDEXED_PREFIXES:
        if key.startswith(prefix) or re.match(rf"{prefix}\d+(_label|_value)?$", key):
            return True
    return False


def collect_strings(prompts):
    seen = set()
    for p in prompts:
        for k, v in p.items():
            if should_translate(k, v):
                seen.add(v)
    return sorted(seen)


def batch_translate(strings, lang):
    """Translate strings to lang via Gemini batched."""
    model = genai.GenerativeModel(MODEL)
    lang_name = LANG_NAMES[lang]
    BATCH = 30
    out = {}
    for i in range(0, len(strings), BATCH):
        chunk = strings[i:i+BATCH]
        prompt = f"""Translate the following Slovak ad copy strings to {lang_name}.

Rules:
- Output ONLY a JSON array of translated strings, same order, same count ({len(chunk)} items).
- No em/en dashes (— –). Use plain hyphen (-).
- Keep brand "Acme" unchanged (capital G, B).
- Keep product name aligned with: "{PRODUCT_NAME[lang]}".
- Tone: modest, honest, supportive for women 40-55 facing sleep/perimenopause issues. NOT hype, NOT medical claims.
- Use EFSA-safe phrasing: "contributes to normal function of nervous system / muscles", "helps reduce tiredness". Never "treats", "cures".
- Preserve numbers, symbols (★, ·, %), and ALL CAPS formatting where present.
- Preserve product specs (225 mg, 60 days, 3 capsules etc.).
- Localize prices/currency naturally; if EUR shown, keep EUR.
- Keep line breaks (\\n) inside strings if present.
- For names like "Mária K." use a culturally-appropriate name from this pool: {', '.join(REVIEWER_NAMES[lang])}. Match age if present (e.g., ", 47").
- NEVER include disease names (e.g., "insomnia", "depression") in copy; phrase as "restless nights", "low energy".

Strings to translate (Slovak source):
{json.dumps(chunk, ensure_ascii=False, indent=2)}

Return ONLY the JSON array, no preamble, no markdown fences."""
        for attempt in range(3):
            try:
                resp = model.generate_content(prompt, generation_config={"temperature": 0.3})
                text = resp.text.strip()
                # Strip markdown fences if present
                text = re.sub(r"^```(?:json)?\n", "", text)
                text = re.sub(r"\n```$", "", text)
                arr = json.loads(text)
                if not isinstance(arr, list) or len(arr) != len(chunk):
                    raise ValueError(f"Expected {len(chunk)} items, got {len(arr) if isinstance(arr, list) else type(arr)}")
                for src, dst in zip(chunk, arr):
                    out[src] = dst
                print(f"  [{lang}] batch {i//BATCH + 1}: {len(chunk)} strings ok")
                break
            except Exception as e:
                print(f"  [{lang}] batch {i//BATCH + 1} attempt {attempt+1} failed: {e}")
                if attempt == 2: raise
                time.sleep(2)
    return out


def apply_translation(prompts, tmap, lang):
    new_prompts = deepcopy(prompts)
    for p in new_prompts:
        for k, v in list(p.items()):
            if should_translate(k, v) and v in tmap:
                p[k] = tmap[v]
        p["language"] = lang
    return new_prompts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--langs", required=True, help="comma-separated")
    args = ap.parse_args()

    src_path = Path(args.source)
    with open(src_path) as f:
        d = json.load(f)
    prompts = d["prompts"]
    strings = collect_strings(prompts)
    print(f"Source: {src_path.name}")
    print(f"Prompts: {len(prompts)} | Unique strings to translate: {len(strings)}")

    out_dir = src_path.parent
    for lang in args.langs.split(","):
        lang = lang.strip()
        out_file = out_dir / f"prompts-{lang}.json"
        print(f"\n=== Translating to {lang} ({LANG_NAMES.get(lang, '?')}) ===")
        tmap = batch_translate(strings, lang)
        translated = apply_translation(prompts, tmap, lang)
        new_doc = {**d, "language": lang, "prompts": translated}
        with open(out_file, "w") as f:
            json.dump(new_doc, f, ensure_ascii=False, indent=2)
        print(f"  → wrote {out_file.name}")

    print("\nDone.")

if __name__ == "__main__":
    main()
