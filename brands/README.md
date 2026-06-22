# brands/ — tvoje brandy a produkty

Tento priečinok je **prázdny zámerne**. Každý brand si tu vytvoríš sám podľa
nižšie uvedenej štruktúry. Repo neobsahuje žiadne reálne brandy ani vygenerované
obrázky — to všetko vzniká až lokálne u teba.

## Ako pridať nový brand

```bash
mkdir -p brands/my-brand/brand-dna
cp brands/.env.example brands/my-brand/.env   # vlož svoj GEMINI_API_KEY / FAL_KEY
```

Potom postupuj podľa workflow v koreňovom [README.md](../README.md) — Krok 1 (Brand
Research) až Krok 6 (Image Generation).

## Canonical štruktúra jedného brandu

```
brands/{brand}/
├── .env                                      # API kľúč pre tento brand (NIKDY do gitu)
│
├── brand-dna/                                # Vrstva 1 — raz na brand
│   ├── brand-research-brief.json
│   ├── brand-spec-card.png
│   ├── visual-style-card.png
│   ├── voice-copy-styl.md
│   ├── chyby-neopakovat.md
│   └── translation-glossary.md               # voliteľné, pre multi-jazyk
│
├── {brand}-templates/                        # voliteľné — brand-špecifické templaty
│   └── 01-headline-product-in-scene.md
│
└── products/{product}/
    ├── marketing-research/                   # Vrstva 2 — raz na produkt
    │   ├── deep-research.md
    │   ├── avatar-sheet.md
    │   ├── offer-brief.md
    │   ├── necessary-beliefs.md
    │   └── briefs.md                         # 10-15 strategic briefs
    │
    ├── source-product-images/                # produktové fotky
    │   └── product-01.png
    │
    └── product-image-ads/                    # Vrstva 3+4 — per ad sada
        └── {YYYY-MM-DD}-{set-name}/
            ├── prompts-sk.json               # zdrojový jazyk
            ├── prompts-cz.json               # voliteľné — preklady
            ├── outputs/                      # rendered images (zdrojový jazyk)
            └── outputs-cz/                   # rendered images (preklad)
```

> **Bezpečnosť:** `.env` a všetko v `brands/*/` (okrem tohto README a `.env.example`)
> je ignorované v `.gitignore`. Tvoje brandy, kľúče ani obrázky sa nikdy nedostanú
> do gitu.
