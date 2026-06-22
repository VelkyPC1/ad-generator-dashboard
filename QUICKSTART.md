# Quickstart — od nuly po prvý banner

Krátky praktický návod. Detailný popis každého kroku je v [README.md](README.md).

> **Mentálny model:** Brand DNA a product research spravíš **raz** (stabilný základ).
> Z neho potom generuješ ads **často** a lacno. Lokalizácia ide na úrovni textu,
> až potom sa renderuje obrázok.

---

## 0. Inštalácia (raz)

```bash
# Python závislosti
pip install requests Pillow google-genai python-dotenv

# API kľúč — skopíruj šablónu a vyplň svoj kľúč
cp .env.example .env
```

Do `.env` vlož `GEMINI_API_KEY=...` (z [aistudio.google.com](https://aistudio.google.com))
alebo `FAL_KEY=...` (z [fal.ai](https://fal.ai)). `.env` je v `.gitignore` — nikdy sa
nedostane do gitu.

---

## 1. Založ brand

```bash
mkdir -p brands/my-brand/brand-dna
cp brands/.env.example brands/my-brand/.env   # voliteľné — vlastný kľúč per brand
```

Naplň **Brand DNA** (Krok 1–2 v README):
- `brand-dna/voice-copy-styl.md` — tón, slovník, čo nikdy nepísať
- `brand-dna/brand-spec-card.png` + `visual-style-card.png` — reference karty pre AI
  (HTML šablóny v `02-brand-cards/`, screenshotni do PNG)

---

## 2. Sprav product research (raz na produkt)

Cieľ je 5 dokumentov v `brands/my-brand/products/my-product/marketing-research/`:

| Súbor | Čo obsahuje |
|---|---|
| `deep-research.md` | Verbatim citáty zákazníkov (review mining) |
| `avatar-sheet.md` | Kto je čitateľ — pains, desires, jazyk |
| `offer-brief.md` | Ponuka, big idea, mechanizmus |
| `necessary-beliefs.md` | 6 vecí, ktorým musí uveriť pred nákupom |
| `briefs.md` | **10–15 strategic briefs** (persona × belief × emócia) |

Metodika a šablóny: `03-product-research/`.

---

## 3. Vyrob ad set

Tri kroky — **brief → template → copy** (poradie je dôležité):

1. **Brief** — vyber jeden z `briefs.md` (zamkne personu, angle, emóciu, citát).
2. **Template** — vyber formát zo `04-brief-template-copy-prompts/01-templates-by-motion/`
   (40 hotových receptov: headline, testimonial, before/after, UGC, comparison…).
3. **Copy** — napíš `prompts-sk.json` (schéma v README, Krok 4c).

---

## 4. Skontroluj copy (8 agentov)

Pred minutím API kreditov prejde text 8 kontrolami (persona, angle, emócia, brand,
copy excellence, formát, fact-check, gramatika). Threshold 90/agent. Definície:
`05-scoring-agents/`. Iteruj `prompts-sk.json`, kým všetko nie je ≥ 90.

---

## 5. Vygeneruj obrázky

```bash
python 06-image-generation/generate_ads.py \
  --provider google-batch \
  --brand-dir brands/my-brand/products/my-product/product-image-ads/2026-01-01-launch \
  --lang sk \
  --templates 1,7,13 \
  --resolution 1K
```

Providery: `google` (sync, sekundy) · `google-batch` (50 % zľava, do 24 h) · `fal` (fal.ai).
Skript pred generovaním validuje placeholdery, ceny a brand-card leaky (fail-fast).

Po dogenerovaní **prečítaj každý PNG** a porovnaj s JSON (Krok 6.1 v README).

---

## 6. Pozri si výsledok v dashboarde

```bash
python3 tools/build_dashboard.py      # postaví galériu zo všetkých brandov
bash tools/serve_dashboard.sh         # otvorí na http://localhost:8077
```

Flagni bannery na úpravu → exportuj `flagged.json` → regeneruj **iba tie** (šetríš kredity).
Server zastavíš: `pkill -f "http.server 8077"`.

---

## 7. (Voliteľné) Lokalizuj do ďalších jazykov

Prelož copy fields do `prompts-cz.json` / `prompts-hu.json` (`BONUS/04-copy-translator/`),
re-scoruj 5 agentov a vygeneruj `--lang cz`. Jeden template = N jazykov bez sync práce.
Detail: README, sekcia *Bonus — Multi-language flow*.

---

**Celý workflow naraz:**

```
brand DNA → product research → brief → template → copy →
8-agent scoring → generate_ads.py → dashboard → (lokalizácia)
```
