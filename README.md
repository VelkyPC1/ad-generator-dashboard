# Image Ad Generator — How It Works

Systém na produkciu AI static ads podľa Motion Foundations metodiky. Vstupom je brand + produkt, výstupom je publikovaný static ad (default 4:5, 1080×1350) s copy + vizuálom v brand štýle, voliteľne preložený do 5+ jazykov.

> **Kľúčový princíp:** *Brand DNA prvé, AI druhé. Strategia raz, execution často. Text-first lokalizácia.*

> 🚀 **Začínaš?** Choď rovno na [QUICKSTART.md](QUICKSTART.md) — krátky návod od nuly
> po prvý banner a dashboard. Tento README je detailná referencia ku každému kroku.

---

## Mental model — 4 vrstvy systému

Pochop tieto 4 vrstvy a celý workflow začne dávať zmysel. Každá vrstva má inú zodpovednosť a iný cyklus životnosti.

| Vrstva | Čo to je | Ako často sa mení |
|---|---|---|
| **1. Brand DNA** | Voice, visual style, glossary, "chyby neopakovat" | Raz na brand, stabilné |
| **2. Product research** | 5 foundation docs vrátane briefs.md (10-15 strategic briefs) | Raz na produkt, stabilné |
| **3. Per ad set** | Brief → Template → Copy → Scoring → Generation → Visual check | Často (denne) |
| **4. Multi-language** | `prompts-{lang}.json` + 5-agent re-scoring + Sheets review | Voliteľné, per kampaň |

Vrstva 1+2 = strategický základ (jednorazová investícia). Vrstva 3 = execution (rýchla, opakovaná). Vrstva 4 = scaling do 16 trhov (text-first, lacné).

---

## 6-krokový workflow

### Krok 0 — Inicializácia

Spýtaj sa usera: **brand** + **produkt** + **úloha** (nový ad / ad-swipe / multiply / animation).

Načítaj brand context: `brands/{brand}/MEMORY.md` + `brand-dna/voice-copy-styl.md` + `creatives-insights.md` + `chyby-neopakovat.md`.

### Krok 1 — Brand Research Prompt

Ak `brands/{brand}/brand-dna/brand-research-brief.json` neexistuje → spusti research prompt z `01-brand-research-prompt/`.

Ak existuje → skip.

### Krok 2 — Brand Reference Cards

Ak `brand-spec-card.png` + `visual-style-card.png` neexistujú → naplň HTML templates z `02-brand-cards/`, screenshotni do PNG.

Tieto karty sa posielajú AI ako reference images pri každom generovaní.

### Krok 3 — Product Research Check

Skontroluj `brands/{brand}/products/{product}/marketing-research/`:

| Súbor | Účel |
|---|---|
| `deep-research.md` | Verbatim citáty zákazníkov (review mining) |
| `avatar-sheet.md` | Kto je čitateľ — pains, desires, jazyk |
| `offer-brief.md` | UMP, UMS, big idea, mechanism |
| `necessary-beliefs.md` | 6 beliefs pred nákupom (North Star) |
| `briefs.md` | **10-15 curated strategic briefs** (persona × belief × emotion) |

Ak chýbajú → spusti **bundled marketing-research workflow** z `03-product-research/marketing-research/`.

### Krok 4 — Brief / Template / Copy

Krok 4 má **3 podkroky**. Brief PRED template-om PRED copy-om.

#### 4a — Brief Selection

Otvor `briefs.md`. User vyberie B01–B12 (alebo definuje ad-hoc brief). Brief lockne 4 polia:

- **Persona** (z `avatar-sheet.md`, 1 z 3 hlavných)
- **Angle** (Belief # z `necessary-beliefs.md`)
- **Emotion** (relief / curiosity / pride / reassurance / validation / urgency)
- **Customer voice anchor** (verbatim citát z research)

Brief je **language-agnostic** — pri preklade sa nemení. Ide o strategický kontrakt.

#### 4b — Template Selection

Brief má pole `best_formats`. Vyber template z 4 zdrojov:

| Zdroj | Kedy použiť |
|---|---|
| **Motion templates** (`04-brief-template-copy-prompts/01-templates-by-motion/`) | 40+ recipe cards podľa Motion Foundations metodiky |
| **40 templates** (`04-brief-template-copy-prompts/02-40-templates/`) | Generické ad formáty (headline, offer, testimonial, UGC...) |
| **Brand templates** (`brands/{brand}/{brand}-templates/`) | Brand-špecifické formáty (napr. Acme má 8 vlastných) |
| **Ad-swipe** (`04-brief-template-copy-prompts/03-ad-swipe.md`) | Vyrobiť **nový template** z konkurenčnej reklamy (2 stages: deconstruct → build .md) |

#### 4c — Copy Writing under Brief

Napíš `prompts-sk.json` (alebo `prompts-{source-lang}.json`) so schémou:

```json
{
  "prompts": [
    {
      "template_number": 102,
      "brief": {
        "id": "B12",
        "persona": "Cross-persona (P1+P2)",
        "angle": "Belief 4 + Belief 3 + Belief 6",
        "emotion": "pride + warmth",
        "customer_voice_anchor": "Konečně usnu."
      },
      "headline": "Večerný rituál. Konečne.",
      "subhead": "Medovka. Harmanček. Mikrodávka melatonínu.",
      "cta": "OBJEDNAŤ TERAZ →",
      "image_direction": { "background": "...", "lighting": "..." },
      "prompt": "...HEADLINE: \"{{headline}}\"...SUBHEAD: \"{{subhead}}\"..."
    }
  ]
}
```

**KRITICKÉ pravidlo (Pasť 2):** prompt string MUSÍ byť language-agnostic. NIKDY nevkladaj sample copy text do prompt body ako "ukážku layoutu" — AI dostane konfliktný signál (placeholder + hardcoded sample) a niekedy renderuje hardcoded sample namiesto preloženého `{{placeholder}}`.

❌ Anti-pattern:
```
HEADLINE: "{{headline}}" — first line "Bez ospalosti." medium weight,
second "Bez závislosti." heavier.
```

✅ Správny pattern:
```
HEADLINE: "{{headline}}" — first line medium weight, second line heavier
(split on newline character in {{headline}} value).
Render ONLY the {{headline}} value — do not invent or substitute alternate text.
```

### Krok 5 — Scoring (8 agentov)

Spusti agentov 1–6 paralelne, potom 7, potom 8:

| # | Agent | Čo kontroluje |
|---|---|---|
| 1 | **Persona Fit** | Hovorí to k `brief.persona`? |
| 2 | **Angle Execution** | Aktivuje `brief.angle` (Belief #)? |
| 3 | **Emotional Resonance** | Vyvoláva `brief.emotion`? |
| 4 | **Brand Consistency** | Voice + native vocab + tikanie + glossary? |
| 5 | **Copy Excellence** | Rytmus, kompresia, prekvapenie, hook strength? |
| 6 | **Format Compliance** | Word counts, štruktúra, template fit? |
| 7 | **Fact-Check** | Každý claim/citát/číslo/Belief # traceuje do research? **(anti-hallucination)** |
| 8 | **Copy Editor** | Mechanika: gramatika, diakritika, decimal sep, banned chars |

Threshold = 90 per agent. Ak ktorýkoľvek <90 → iteruj `prompts-{lang}.json`, nepokračuj.

#### Krok 5.1 — Final Copy Review Table (povinný)

Po PASS všetkých 8 agentov **vypíš tabuľku všetkých rendered textov** per ad → human comprehension check pred minutím API kreditov:

```markdown
### B12 / Template 102 — TOF
| Pole | Text |
|---|---|
| Headline | Večerný rituál. Konečne. |
| Subhead | Medovka. Harmanček. Mikrodávka melatonínu. |
| CTA | OBJEDNAŤ TERAZ → |
```

User explicitne schváli alebo flagne. Bez OK nepokračuj do Krok 6.

### Krok 6 — Image Generation

```bash
python tools/image-ad-generator/06-image-generation/generate_ads.py \
  --provider google-batch \
  --brand-dir brands/{brand}/products/{product}/product-image-ads/{date}-{set} \
  --lang sk \
  --templates 102,201,304 \
  --resolution 1K
```

Skript automaticky:

1. Načíta `prompts-{lang}.json` (auto-detect podľa `--lang`)
2. **Auto-prepend brand-card guardrail** (zakazuje render font-spec textu z brand cards)
3. **Pre-flight validácia:**
   - žiadny nevyriešený `{{placeholder}}` (vrátane dot-notation `{{table.left_col_header}}`)
   - žiadne ceny/meny v copy fields (cross-brand pravidlo, override `--allow-prices`)
   - žiadny `[BRACKETED]` leftover
4. Substituuje `{{placeholders}}` z copy fields (flat aj nested)
5. Auto-detect brand cards (path traversal smerom hore)
6. Generuje cez **Google Batch API** (50% zľava, do 24h) alebo real-time / fal.ai

Provider možnosti:
- `--provider google` — sync, sekundy
- `--provider google-batch` — 50% zľava, do 24h
- `--provider fal` — fal.ai (Nano Banana 2)

#### Krok 6.1 — Post-generation visual check (povinný)

Po dokončení generovania **prečítaj každý PNG** cez Read tool:

| Check | Action ak fail |
|---|---|
| Headline / subhead / CTA matchuje JSON | REGEN s opraveným promptom |
| Žiaden font-spec leak ("Montserrat 400") | Pridaj guardrail do prompt |
| Žiadna cena / sezónny odkaz | Update copy alebo `--allow-prices` |
| Brand identity (logo, G symbol) správna | Skontroluj brand-spec-card |
| Žiaden hallucinated text mimo JSON | REGEN |

Verdikt per ad: PASS / PASS s drobnosťou / FAIL → regen.

---

## Krok 7 — Dashboard (prezeranie + flagovanie bannerov)

Po vygenerovaní bannerov nechceš otvárať desiatky PNG ručne. `tools/build_dashboard.py`
auto-discoveruje **všetky** vygenerované bannery naprieč brandmi a zlúči ich do jednej
HTML galérie s filtrami, lightboxom a flag systémom.

### Vygenerovať a spustiť

```bash
# 1. Postav dashboard.html zo všetkých manifestov
python3 tools/build_dashboard.py

# 2. Spusti lokálny server a otvor v prehliadači (localhost:8077)
bash tools/serve_dashboard.sh
```

`build_dashboard.py` skenuje `brands/*/products/*/product-image-ads/*/outputs*/manifest.json`
(vrátane jazykových variantov `outputs-cz`, `outputs-hu`, …). Funguje aj na prázdnom repe —
kým nemáš žiadne bannery, ukáže nápovedu namiesto galérie.

### Čo dashboard vie

| Funkcia | Popis |
|---|---|
| **Brand / jazyk filter** | Prepínanie medzi brandmi a krajinami |
| **Flag systém** | Klik na banner ho označí „na úpravu" (uložené do `localStorage`) |
| **Export flagged.json** | Stiahne zoznam flagnutých bannerov — vstup pre cielenú regeneráciu |
| **Import flagged.json** | Pre-selectne flagy pri načítaní |
| **Lightbox** | Zväčšenie bannera na celú obrazovku |

> **Tip:** flagni len bannery, ktoré treba prerobiť, exportuj `flagged.json` a regeneruj
> **iba tie** — šetríš API kredity (každý obrázok niečo stojí).

### Per-brand galéria (voliteľné)

Pre samostatnú galériu jedného brandu (bez filtrov, len jeho bannery):

```bash
python3 tools/build_master_gallery.py brands/my-brand
# → brands/my-brand/master-gallery.html
```

> Vygenerované `dashboard.html` aj `master-gallery.html` sú v `.gitignore` — sú to
> lokálne artefakty z tvojich dát, nepatria do gitu.

---

## Bonus — Multi-language flow (voliteľný)

Ak chceš ad sadu v ďalších jazykoch (CZ / HU / RO / DE / EN / ...):

### M1 — Translate copy fields (`BONUS/04-copy-translator/`)

Claude **priamo** (nie Python script) číta:
- Source `prompts-sk.json`
- `brand-dna/translation-glossary.md` (per-language pravidlá)
- Research docs (pre VOC quotes traceability)

Prekladá copy fields per language. Output: `prompts-{lang}.json` na rovnakej úrovni v ad sade priečinku (žiadny `translations/` subfolder).

### M2 — Re-score 5 agentov (3 SKIP)

Pri preklade preskočiť **A1 / A2 / A3** (locked by brief, language-agnostic). Re-run:

- **A4 Brand** — vocabulary alignment v target language
- **A5 Copy Excellence** — rhythm/punch po preklade
- **A6 Format** — word counts (DE typicky ~30% dlhší než SK)
- **A7 Fact-Check (Translation Mode)** — translator-side fidelity (no embellishment, no numerical drift, no added claims)
- **A8 Copy Editor** — target-language mechanics (diakritika, decimal sep, banned chars)

Threshold ≥90 per agent. **37% úspora scoring času** vs full 8-agent run.

### M3 — Local team review (voliteľné)

Export TSV:

```
brands/{brand}/products/{product}/product-image-ads/{date}-{set}/translations-review.tsv
```

Štruktúra: `ad_id | template | brief_id | field | SK (source) | CZ | HU | RO | DE | EN | local_notes`

Lokál tím nahodí do Google Sheets, edituje text inline. **META riadok** na konci s NPS-style 1-5 hodnotením rýchlosti/jasnosti review + voliteľný komentár.

Po reviewi: download CSV/TSV → script aplikuje opravy späť do `prompts-{lang}.json`.

### M4 — Generate per language

```bash
generate_ads.py --lang hu --output-dir outputs-hu/
```

16 jazykov × 8 ads = **128 obrázkov** za pár hodín cez paralelné batch joby.

---

## Cesty súborov (canonical structure)

```
brands/{brand}/
├── brand-dna/                                # Vrstva 1 — raz na brand
│   ├── brand-research-brief.json
│   ├── brand-spec-card.png
│   ├── visual-style-card.png
│   ├── voice-copy-styl.md
│   ├── chyby-neopakovat.md
│   ├── translation-glossary.md
│   └── ...
│
├── {brand}-templates/                        # voliteľné — brand-špecifické templaty
│   ├── 01-headline-product-in-scene.md
│   └── ...
│
└── products/{product}/
    ├── marketing-research/                   # Vrstva 2 — raz na produkt
    │   ├── deep-research.md
    │   ├── avatar-sheet.md
    │   ├── offer-brief.md
    │   ├── necessary-beliefs.md
    │   └── briefs.md                         # 10-15 strategic briefs
    │
    ├── source-product-images/                # produkt photos
    │   └── product-01.png
    │
    └── product-image-ads/                    # Vrstva 3+4 — per ad sada
        └── {YYYY-MM-DD}-{set-name}/
            ├── prompts-sk.json               # source language
            ├── prompts-cz.json               # voliteľné — preklady
            ├── prompts-hu.json
            ├── prompts-de.json
            ├── prompts-en.json
            ├── translations-review.tsv       # voliteľné — Sheets export
            ├── outputs/                      # SK rendered images
            ├── outputs-cz/                   # CZ rendered images
            └── outputs-hu/
```

---

## Lessons learned (v `chyby-neopakovat.md` per brand)

Tieto pravidlá sú v každom brandu, agenti ich enforcuju:

| Pravidlo | Detekcia |
|---|---|
| Žiadne anglicizmy ak existuje SK ekvivalent (nightmares, stack, gummy, hangover) | F01 Melatonin 2026-05-05 |
| Native syntax (no calque z angličtiny) | F01 — "Bez záťaže rána" → "Bez ťažkého rána" |
| Žiadne latinizmy (botaniky → byliny) | B12 multiply 803 — 2026-05-06 |
| EN category termíny netrans cez analógiu ("hangover" ≠ "kocovina" v SK) | T02 Melatonin 2026-05-06 |
| Tikanie globálne (nikdy "vy"/"Sie"/"Ön") | Translations review 2026-04-30 |
| Žiadne ceny v image ads (cross-brand) | B08 / 501 — "€0,12 / noc" |
| Žiadne odťažité zámená bez antecedenta ("naň" bez kontextu) | B08 — "Ráno si naň ani nespomenieš" |
| Žiadny font-spec leak z brand-card | B08 / 501 — "Montserrat Regular 400" |
| Language-agnostic prompt body (no sample text) | B12 multiply 201 — hardcoded SK headline |
| Žiadne dot-notation v `{{}}` (alebo používaj `resolve_path`) | 304 — "Xyz tabletky prehnané" hallucination |
| Žiadne fabrikované recenzie (vymyslené veky, neexistujúce quotes) | B12 multiply 403/704 — Agent 7 chytil |

---

## Najčastejšie operácie — quick reference

### Nový ad set
```
/image-ad-generator → user vyberie brand + produkt + brief →
workflow ide cez Krok 4 → Krok 5 → Krok 6 → Krok 6.1
```

### Multiply hero brief cez všetky templaty
```
/image-ad-generator → 1 brief + "all acme-templates" →
8 templatov × 1 brief → 8 ads
```

### Preklad existujúcej ad sady do CZ + HU
```
BONUS/04-copy-translator → Claude číta prompts-sk.json + glossary →
píše prompts-cz.json + prompts-hu.json → 5-agent scoring →
local review cez TSV → generate_ads.py --lang cz / hu
```

### Vyrobiť nový template z konkurenčného ad-u
```
04-brief-template-copy-prompts/03-ad-swipe.md →
upload competitor image → 2 stages (deconstruct + build .md) →
output: brands/{brand}/{brand}-templates/{NN}-{slug}.md →
ďalej cez štandardný Krok 4b
```

---

## Recent improvements (2026-05-06 batch)

| Improvement | Prečo |
|---|---|
| Tool rename `ad-static-generator-by-motion` → `image-ad-generator` | Kratšie, jasnejšie |
| Folder rename `product-image-ads-motion` → `product-image-ads` | Konzistencia |
| **Brief discipline (Krok 4a)** | Strategický kontrakt PRED template-om — eliminuje ad-hoc rozhodovanie |
| **Briefs library** (`briefs.md` ako 5. research output) | 10-15 curated briefov — strategy work happens once |
| **Agent 7 Fact-Check** | Anti-hallucination guard — chytá fabrikované citáty/čísla |
| **Agent 7 Translation Mode** | Pri preklade overuje translator-side fidelity |
| **Auto-prepend brand-card guardrail** | Zakazuje render font-spec textu (B08 501 incident) |
| **Pre-flight price detection** | Detekuje €/Kč/Ft/lei v copy fields, fail-fast |
| **Dot-notation `{{table.left_col_header}}`** | Nested data v promptoch funguje bez hardcode |
| **Language-agnostic prompt body rule** | Jeden template = N jazykov bez sync práce |
| **Naming convention `prompts-{lang}.json`** | Žiadny `translations/` subfolder, všetko 1 úrovňou |
| **5 agentov pri preklade** (vs 8) | Skip A1/A2/A3 (locked by brief) → 37% úspora |
| **Krok 6.1 visual check** | Read PNG, compare s JSON, flag font leaks |
| **Translation review cez Sheets/TSV** | Lokál tímy editujú text inline, round-trip späť do JSON |

---

## Troubleshooting

| Symptom | Príčina | Fix |
|---|---|---|
| Generated PNG má hardcoded SK text namiesto preloženého | Pasť 2: prompt body má sample copy text | Refactor prompt na agnostic instruction |
| Generated PNG má font name ("Montserrat Regular 400") | Brand-card text leak | Skript už auto-prepend-uje guardrail; pridaj `FINAL TEXT INVENTORY` v prompte |
| Pre-flight fail "cena v copy fields" | Cross-brand pravidlo | Odstráň cenu (komunikuj v Meta caption) alebo `--allow-prices` |
| Pre-flight fail "unresolved {{...}}" | Placeholder bez matching field | Skontroluj že field existuje; pre nested → použi dot-notation |
| Agent 3 (Emotion) skóruje 90+ ale review ukazuje abstract copy | Agent reads metaforicky, human reads literally | Pridaj specific sensory moment (čas / scéna / telesný pocit) |
| Agent 7 Fact-Check flag "fabrikovaná recenzia" | Vymyslené meno+vek alebo neexistujúci quote | Mená OK z `translation-glossary.md` name pool, quotes MUST trace to research |

---

## Pre context, prečo to celé vzniklo

Klasický ad production pipeline (designer → review → translator → review → upload) pri 16 trhoch znamená 5-bottleneck workflow trvajúci 2-3 týždne. Lokalizácia **až po image render** = drahé regenerácie pri každej oprave.

Tento systém prevracia poradie:

1. **Strategy first** — brief library z research, raz na produkt
2. **Quality gate na text-leveli** — opravy v sekundách, nie v $$
3. **Text-first lokalizácia** — preklad pred image gen, lokál tímy reviewujú JSON nie PNG
4. **Single source of truth** — copy fields + placeholders, žiadny duplicate state
5. **Language-agnostic templates** — jeden template = N jazykov bez sync práce

Result: **50+ ads denne, 1 človek, < $50/deň na API.** Reálne čísla z 3-mesačnej produkcie.

---

## Setup

### Čo potrebuješ
1. **Claude Code** — celý workflow prebieha cez neho ([install](https://claude.ai/code))
2. **Python 3** — pre image generation script
3. **API kľúč** — Google Gemini alebo FAL AI

### 1. Inštalácia Python závislostí
```bash
pip install requests Pillow google-genai python-dotenv
```

### 2. Nastavenie API kľúča (`.env` súbor)

V priečinku `ad-generator/` skopíruj šablónu a vyplň svoj kľúč:

```bash
cp .env.example .env
```

Otvor `.env` v editore (napr. `open -a TextEdit .env` na Macu) a vyplň:

```env
GEMINI_API_KEY=tvoj_kluč_sem
# alebo
FAL_KEY=tvoj_kluč_sem
```

**Kde získať kľúč:**
- Google Gemini: [aistudio.google.com](https://aistudio.google.com) → Get API key
- FAL AI: [fal.ai](https://fal.ai) → Dashboard → API Keys

**Bezpečnosť:** súbor `.env` je v `.gitignore` — nikdy sa nedostane do git histórie ani do verejného repa. Tvoje kľúče ostávajú len na tvojom počítači.

### 3. Spustenie
Otvor projekt v Claude Code, použi skill `/image-ad-generator` a postupuj podľa workflow vyššie.
