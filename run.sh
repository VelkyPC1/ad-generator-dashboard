#!/usr/bin/env bash
# Ad-Generator wrapper — vyberie správny .env podľa brandu (oddelený billing).
#
# Použitie:
#   ./run.sh <brand>  [extra args pre generate_ads.py]
#
# Príklad:
#   ./run.sh my-brand --provider google-batch --templates 1,7,13 --lang sk
#
# Per-brand billing:
#   Každý brand má vlastný brands/<brand>/.env so svojím GEMINI_API_KEY,
#   takže si vieš oddeliť účtovanie (napr. iný kľúč na klienta vs. vlastný projekt).
#
# Skript:
#   1. načíta brands/<brand>/.env (export GEMINI_API_KEY do prostredia)
#   2. spustí 06-image-generation/generate_ads.py s --brand-dir nastaveným na brand

set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Použitie: ./run.sh <brand> [args...]"
  echo "Brands dostupné:"
  ls -d brands/*/ 2>/dev/null | sed 's|brands/||;s|/||'
  exit 1
fi

BRAND="$1"
shift

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
BRAND_DIR="$SCRIPT_DIR/brands/$BRAND"
ENV_FILE="$BRAND_DIR/.env"

if [ ! -d "$BRAND_DIR" ]; then
  echo "❌ Brand neexistuje: $BRAND_DIR"
  exit 1
fi

if [ ! -f "$ENV_FILE" ]; then
  echo "❌ Chýba $ENV_FILE — skopíruj .env.example a vyplň GEMINI_API_KEY"
  exit 1
fi

# Načítaj env premenné (set -a = auto-export každého var-u)
set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a

if [ -z "${GEMINI_API_KEY:-}" ] && [ -z "${FAL_KEY:-}" ]; then
  echo "❌ V $ENV_FILE chýba GEMINI_API_KEY ani FAL_KEY"
  exit 1
fi

echo "✅ Brand: $BRAND"
echo "✅ Env file: $ENV_FILE"
if [ -n "${GEMINI_API_KEY:-}" ]; then
  echo "✅ GEMINI_API_KEY: nastavený (***${GEMINI_API_KEY: -4})"
else
  echo "   GEMINI_API_KEY: —"
fi
if [ -n "${FAL_KEY:-}" ]; then
  echo "✅ FAL_KEY: nastavený (***${FAL_KEY: -4})"
else
  echo "   FAL_KEY: —"
fi
echo ""

# Spusti generate_ads.py s brand-dir + ďalšími args (ak script je volaný)
# Ak Mário len chce overiť že kľúč funguje, môže spustiť bez args
if [ $# -eq 0 ]; then
  echo "ℹ️  Spustenie bez args — len načítam env a vypíšem status."
  echo "   Pre generovanie pridaj args, napr.:"
  echo "   ./run.sh $BRAND --provider google-batch --templates 1,7,13"
  exit 0
fi

python3 "$SCRIPT_DIR/06-image-generation/generate_ads.py" "$@"
