#!/usr/bin/env python3
"""
Multi-brand Dashboard — zlúčená galéria pre všetky brandy v ad-generatore.

Auto-discoveruje cez:
    brands/*/products/*/product-image-ads/*/outputs/manifest.json

Pridáva:
- Brand filter (Brand-A / Brand-B / ...)
- Flag systém — označiť bannery na úpravu (localStorage)
- Counter označených v hlavičke
- Export do flagged.json (download alebo clipboard)
- Import existujúceho flagged.json — pre-selectne flagy na load

Output: ad-generator/dashboard.html

Použitie:
    python3 tools/build_dashboard.py
    python3 tools/build_dashboard.py --output custom-dashboard.html
"""

import argparse
import json
import html as html_lib
from datetime import datetime
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent  # ad-generator/


def load_brand_colors(brand_dir: Path) -> dict:
    brief_path = brand_dir / "brand-dna" / "brand-research-brief.json"
    primary = "#4F6B52"
    if brief_path.exists():
        try:
            brief = json.loads(brief_path.read_text(encoding="utf-8"))
            primary = brief.get("visual_system", {}).get("primary_color_hex", primary)
        except Exception:
            pass
    return {"primary": primary}


def discover_all_brands() -> list:
    """Vráti zoznam dict s manifest dátami z všetkých brandov."""
    items = []
    brands_dir = ROOT / "brands"
    if not brands_dir.exists():
        return items

    # outputs* zachytí outputs (SK), outputs-cz, outputs-hu, ...
    for manifest_path in sorted(brands_dir.glob("*/products/*/product-image-ads/*/outputs*/manifest.json")):
        outputs_dir = manifest_path.parent
        ad_set_dir = outputs_dir.parent
        product_dir = ad_set_dir.parent.parent
        brand_dir = product_dir.parent.parent
        brand = brand_dir.name
        product = product_dir.name
        adset = ad_set_dir.name

        # Krajina/jazyk z názvu outputs priečinka: outputs=sk, outputs-cz=cz, outputs-hu=hu
        odir = outputs_dir.name
        core = odir[len("outputs"):].lstrip("-").lower()
        core = core.replace("9x16", "").strip("-")
        lang = core if core else "sk"

        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            continue

        prompts_path = ad_set_dir / f"prompts-{lang}.json"
        if not prompts_path.exists():
            prompts_path = ad_set_dir / "prompts-sk.json"
        prompts_data = {}
        if prompts_path.exists():
            try:
                prompts_data = json.loads(prompts_path.read_text(encoding="utf-8"))
            except Exception:
                pass

        items.append({
            "brand": brand,
            "brand_dir": brand_dir,
            "product": product,
            "adset": adset,
            "outputs": outputs_dir.name,
            "lang": lang,
            "ad_set_dir": ad_set_dir,
            "manifest": manifest,
            "prompts": prompts_data,
            "colors": load_brand_colors(brand_dir),
        })
    return items


def relpath_from_root(file_str: str) -> str:
    """Cesta k súboru relatívna k ad-generator/ root."""
    p = Path(file_str)
    if p.is_absolute():
        try:
            return str(p.relative_to(ROOT)).replace("\\", "/")
        except ValueError:
            return str(p).replace("\\", "/")
    # Cesty z manifestu typicky začínajú "brands/..."
    return str(p).replace("\\", "/")


def banner_id(brand: str, product: str, adset: str, lang: str, tpl_num, variation: str) -> str:
    """Stabilné ID pre flag tracking (vrátane jazyka/krajiny)."""
    var_clean = variation.replace("_", "-")
    return f"{brand}__{product}__{adset}__{lang}__t{tpl_num}__{var_clean}"


def build_card(result: dict, ad_set: dict) -> str:
    prompts_by_name = {p.get("template_name", ""): p for p in ad_set["prompts"].get("prompts", [])}
    aspect = ad_set["prompts"].get("_meta", {}).get("aspect_ratio_default", "")
    primary = ad_set["colors"]["primary"]

    tpl_name = result.get("name", "")
    tpl_num = result.get("template", 0)
    variation = result.get("variation", "")
    prompt_def = prompts_by_name.get(tpl_name, {})

    headline_raw = prompt_def.get("headline") or ""
    headline = headline_raw.replace("\n", " / ").strip()
    ad_id = prompt_def.get("ad_id") or tpl_name

    rel_str = relpath_from_root(result.get("file", ""))
    abs_path = ROOT / rel_str
    size_kb = abs_path.stat().st_size / 1024 if abs_path.exists() else 0
    # cache-busting: prilož čas poslednej úpravy súboru, nech prehliadač načíta aktuálny obrázok
    mtime = int(abs_path.stat().st_mtime) if abs_path.exists() else 0
    img_url = f"{rel_str}?v={mtime}"

    var_label = variation.split("_")[0] if variation else "v?"
    lang = ad_set.get("lang", "sk")
    country = lang.upper()
    bid = banner_id(ad_set["brand"], ad_set["product"], ad_set["adset"], lang, tpl_num, variation)

    return f"""
                <div class="card" data-banner-id="{html_lib.escape(bid)}" data-brand="{html_lib.escape(ad_set['brand'])}" data-country="{html_lib.escape(country)}" data-product="{html_lib.escape(ad_set['product'])}" data-adset="{html_lib.escape(ad_set['adset'])}" data-variant="{html_lib.escape(ad_id)}" data-file="{html_lib.escape(rel_str)}" data-headline="{html_lib.escape(headline)}" data-ad-id="{html_lib.escape(ad_id)}" data-template-name="{html_lib.escape(tpl_name)}" data-template-num="{tpl_num}" data-variation="{html_lib.escape(variation)}">
                  <button class="flag-btn" title="Označiť na úpravu" aria-label="flag">🏳️</button>
                  <span class="brand-tag" style="background:{primary}">{html_lib.escape(ad_set['brand'])}</span>
                  <span class="country-tag">{html_lib.escape(country)}</span>
                  <a href="{html_lib.escape(img_url)}" class="card-img-link">
                    <img src="{html_lib.escape(img_url)}" alt="T{tpl_num} {var_label}" loading="lazy">
                  </a>
                  <div class="card-info">
                    <h4>T{tpl_num:02d} · {html_lib.escape(ad_id)} · <span class="var-badge" style="background:{primary}">{html_lib.escape(var_label)}</span></h4>
                    <p class="hl">{html_lib.escape(headline) if headline else '<em>(no headline)</em>'}</p>
                    <p class="meta">{html_lib.escape(ad_set['product'])} · {html_lib.escape(ad_set['adset'])} · {html_lib.escape(aspect)} · {size_kb:.1f} KB</p>
                  </div>
                </div>"""


def build_html(items: list, existing_flagged: dict) -> str:
    cards_html = []
    brands_set = set()
    products_set = set()
    adsets_set = set()
    outputs_set = set()
    langs_set = set()
    per_brand_counts = {}

    total_done = 0
    total_failed = 0

    for ad_set in items:
        brands_set.add(ad_set["brand"])
        products_set.add(ad_set["product"])
        adsets_set.add(ad_set["adset"])
        outputs_set.add(ad_set.get("outputs", ""))
        langs_set.add(ad_set.get("lang", "sk"))
        done = ad_set["manifest"].get("total_generated", 0)
        failed = ad_set["manifest"].get("total_failed", 0)
        total_done += done
        total_failed += failed
        per_brand_counts[ad_set["brand"]] = per_brand_counts.get(ad_set["brand"], 0) + done
        for result in ad_set["manifest"].get("results", []):
            cards_html.append(build_card(result, ad_set))

    total_attempted = total_done + total_failed
    global_pct = (total_done / total_attempted * 100) if total_attempted else 0

    LANG_LABELS = {"sk": "🇸🇰 SK", "cz": "🇨🇿 CZ", "hu": "🇭🇺 HU", "ro": "🇷🇴 RO", "pl": "🇵🇱 PL"}
    country_options = "".join(f'<option value="{l.upper()}">{LANG_LABELS.get(l, l.upper())}</option>' for l in sorted(langs_set))
    brand_options = "".join(f'<option value="{html_lib.escape(b)}">{html_lib.escape(b)} ({per_brand_counts.get(b, 0)})</option>' for b in sorted(brands_set))
    product_options = "".join(f'<option value="{html_lib.escape(p)}">{html_lib.escape(p)}</option>' for p in sorted(products_set))
    adset_options = "".join(f'<option value="{html_lib.escape(a)}">{html_lib.escape(a)}</option>' for a in sorted(adsets_set))
    outputs_options = "".join(f'<option value="{html_lib.escape(o)}">{html_lib.escape(o)}</option>' for o in sorted(outputs_set))

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Pre-load existing flagged JSON do localStorage (ak existuje flagged.json)
    flagged_seed_json = json.dumps(existing_flagged, ensure_ascii=False)

    css = """
      * { margin: 0; padding: 0; box-sizing: border-box; }
      body { font-family: -apple-system, 'Inter', 'Segoe UI', sans-serif; background: #0d0d0f; color: #f0f0f0; padding: 24px; }
      header { background: #0d0d0f; padding: 16px 0 24px; border-bottom: 1px solid #222; margin-bottom: 24px; position: sticky; top: 0; z-index: 10; }
      h1 { font-size: 1.8rem; margin-bottom: 4px; color: #FCE4EE; text-transform: uppercase; letter-spacing: 0.05em; }
      h1 + .subtitle { color: #888; font-size: 0.85rem; margin-bottom: 16px; }

      .topbar { display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap; margin-bottom: 12px; }
      .progress-global { background: #1a1a1f; border-radius: 12px; padding: 12px 16px; flex: 1; min-width: 300px; }
      .progress-global-label { font-size: 0.85rem; color: #888; margin-bottom: 6px; display: flex; justify-content: space-between; }
      .bar-wrap { position: relative; height: 22px; background: #2a2a2f; border-radius: 11px; overflow: hidden; }
      .bar { height: 100%; background: linear-gradient(90deg, #E82491 0%, #2BAF6A 100%); transition: width 0.5s; }
      .bar-text { position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); font-weight: 700; font-size: 0.85rem; color: #fff; text-shadow: 0 1px 2px rgba(0,0,0,0.5); }

      .flag-panel { background: #1a1a1f; border-radius: 12px; padding: 12px 16px; display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
      .flag-counter { font-size: 1.1rem; font-weight: 700; color: #FF6B6B; min-width: 120px; }
      .flag-counter .num { font-size: 1.5rem; }
      .flag-actions button { background: #2a2a2f; border: 1px solid #444; color: #fff; padding: 8px 14px; border-radius: 8px; font-size: 0.85rem; cursor: pointer; transition: background 0.15s; }
      .flag-actions button:hover { background: #3a3a3f; }
      .flag-actions button.primary { background: #FF6B6B; border-color: #FF6B6B; }
      .flag-actions button.primary:hover { background: #FF5252; }
      .flag-actions button.danger { background: transparent; color: #888; }
      .flag-actions button.danger:hover { color: #FF6B6B; }

      .filters { display: flex; gap: 12px; flex-wrap: wrap; margin-top: 12px; }
      .filters select, .filters input { background: #1a1a1f; border: 1px solid #333; color: #fff; padding: 8px 14px; border-radius: 8px; font-size: 0.85rem; }
      .filters label { font-size: 0.85rem; color: #888; display: flex; align-items: center; gap: 6px; }

      .adset-section { margin-bottom: 40px; }
      .section-header { display: flex; align-items: baseline; gap: 12px; margin-bottom: 14px; padding-bottom: 10px; border-bottom: 1px solid #2a2a2f; }
      .section-title { font-size: 1rem; font-weight: 700; color: #FCE4EE; letter-spacing: 0.03em; }
      .section-meta { font-size: 0.75rem; color: #555; font-family: monospace; }
      .section-added { font-size: 0.75rem; color: #888; margin-left: auto; font-family: monospace; }
      .section-count { font-size: 0.75rem; color: #666; }
      .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; }
      .card { background: #1a1a1f; border-radius: 12px; overflow: hidden; transition: transform 0.15s, box-shadow 0.15s; position: relative; }
      .card:hover { transform: translateY(-2px); box-shadow: 0 8px 20px rgba(232, 36, 145, 0.15); }
      .card.flagged { outline: 3px solid #FF6B6B; outline-offset: -3px; }
      .card.flagged .flag-btn { background: #FF6B6B; }
      .card.flagged .flag-btn::before { content: '🚩'; }
      .card .flag-btn { position: absolute; top: 8px; right: 8px; z-index: 2; background: rgba(0,0,0,0.6); border: none; color: #fff; width: 34px; height: 34px; border-radius: 50%; cursor: pointer; font-size: 1.1rem; transition: background 0.15s, transform 0.15s; line-height: 1; display: flex; align-items: center; justify-content: center; }
      .card .flag-btn:hover { transform: scale(1.1); background: #FF6B6B; }
      .card .flag-btn::before { content: '🏳️'; }
      .card.flagged .flag-btn { font-size: 0; }
      .card.flagged .flag-btn::before { font-size: 1.1rem; }
      .card .brand-tag { position: absolute; top: 8px; left: 8px; z-index: 2; color: #fff; padding: 3px 10px; border-radius: 4px; font-size: 0.7rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; }
      .card .country-tag { position: absolute; top: 34px; left: 8px; z-index: 2; background: #170c21; color: #fff; padding: 3px 8px; border-radius: 4px; font-size: 0.7rem; font-weight: 700; letter-spacing: 0.05em; border: 1px solid rgba(255,255,255,0.25); }
      .card img { width: 100%; display: block; aspect-ratio: 1 / 1; object-fit: cover; background: #fff; }
      .card-info { padding: 12px 14px; }
      .card-info h4 { font-size: 0.85rem; margin-bottom: 4px; color: #fff; }
      .var-badge { color: #fff; padding: 1px 6px; border-radius: 4px; font-size: 0.7rem; font-weight: 700; }
      .card-info .hl { font-size: 0.75rem; color: #bbb; margin-bottom: 4px; line-height: 1.4; }
      .card-info .meta { font-size: 0.7rem; color: #666; font-family: monospace; }

      .empty-state { text-align: center; padding: 60px 20px; color: #888; grid-column: 1 / -1; }

      /* Show-only-flagged toggle highlight */
      .filters label.active { color: #FF6B6B; font-weight: 700; }

      /* Toast notification */
      .toast { position: fixed; bottom: 24px; left: 50%; transform: translateX(-50%); background: #2BAF6A; color: #fff; padding: 12px 24px; border-radius: 8px; font-size: 0.9rem; font-weight: 600; box-shadow: 0 4px 12px rgba(0,0,0,0.5); opacity: 0; transition: opacity 0.3s, bottom 0.3s; pointer-events: none; z-index: 100; }
      .toast.show { opacity: 1; bottom: 40px; }

      /* Lightbox */
      .card-img-link { cursor: zoom-in; display: block; }
      .lightbox { position: fixed; inset: 0; background: rgba(0,0,0,0.92); z-index: 200; display: none; align-items: center; justify-content: center; }
      .lightbox.open { display: flex; }
      .lightbox .lb-img { max-width: 88vw; max-height: 86vh; object-fit: contain; border-radius: 8px; box-shadow: 0 10px 40px rgba(0,0,0,0.6); background: #fff; }
      .lightbox .lb-close { position: fixed; top: 18px; right: 24px; background: rgba(255,255,255,0.12); border: none; color: #fff; width: 44px; height: 44px; border-radius: 50%; font-size: 1.3rem; cursor: pointer; z-index: 201; }
      .lightbox .lb-close:hover { background: rgba(255,255,255,0.25); }
      .lightbox .lb-prev, .lightbox .lb-next { position: fixed; top: 50%; transform: translateY(-50%); background: rgba(255,255,255,0.12); border: none; color: #fff; width: 54px; height: 72px; border-radius: 10px; font-size: 2.4rem; cursor: pointer; line-height: 1; z-index: 201; }
      .lightbox .lb-prev { left: 20px; } .lightbox .lb-next { right: 20px; }
      .lightbox .lb-prev:hover, .lightbox .lb-next:hover { background: rgba(232,36,145,0.65); }
      .lightbox .lb-caption { position: fixed; bottom: 18px; left: 50%; transform: translateX(-50%); color: #fff; font-size: 0.85rem; background: rgba(0,0,0,0.55); padding: 8px 16px; border-radius: 8px; text-align: center; max-width: 84vw; }
      .lightbox .lb-flag { position: fixed; top: 18px; right: 78px; background: rgba(255,255,255,0.12); border: none; color: #fff; width: 44px; height: 44px; border-radius: 50%; font-size: 1.2rem; cursor: pointer; z-index: 201; line-height: 1; }
      .lightbox .lb-flag:hover { background: rgba(255,255,255,0.25); }
      .lightbox .lb-flag.on { background: #FF6B6B; }
    """

    js = """
      const STORAGE_KEY = 'ad-gen-flagged';
      const SEED = """ + flagged_seed_json + """;

      // Inicializácia z disku (ak existuje flagged.json) — pre-seed do localStorage
      if (Object.keys(SEED).length > 0 && !localStorage.getItem(STORAGE_KEY + '-seeded')) {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(SEED));
        localStorage.setItem(STORAGE_KEY + '-seeded', '1');
      }

      function getFlagged() {
        try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}'); }
        catch (e) { return {}; }
      }

      function saveFlagged(data) {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
        updateCounter();
      }

      function updateCounter() {
        const n = Object.keys(getFlagged()).length;
        document.getElementById('flag-counter-num').textContent = n;
      }

      function showToast(msg) {
        const t = document.getElementById('toast');
        t.textContent = msg;
        t.classList.add('show');
        setTimeout(() => t.classList.remove('show'), 2400);
      }

      function toggleFlag(card) {
        const id = card.dataset.bannerId;
        const flagged = getFlagged();
        if (flagged[id]) {
          delete flagged[id];
          card.classList.remove('flagged');
        } else {
          flagged[id] = {
            brand: card.dataset.brand,
            country: card.dataset.country,
            product: card.dataset.product,
            adset: card.dataset.adset,
            ad_id: card.dataset.adId,
            template_name: card.dataset.templateName,
            template_num: parseInt(card.dataset.templateNum) || 0,
            variation: card.dataset.variation,
            file: card.dataset.file,
            headline: card.dataset.headline,
            flagged_at: new Date().toISOString(),
          };
          card.classList.add('flagged');
        }
        saveFlagged(flagged);
      }

      function renderFlags() {
        const flagged = getFlagged();
        document.querySelectorAll('.card').forEach(card => {
          if (flagged[card.dataset.bannerId]) card.classList.add('flagged');
          else card.classList.remove('flagged');
        });
        updateCounter();
      }

      function exportFlagged() {
        const data = getFlagged();
        const arr = Object.entries(data).map(([id, v]) => ({ id, ...v }));
        const payload = {
          exported_at: new Date().toISOString(),
          count: arr.length,
          items: arr,
        };
        const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'flagged.json';
        a.click();
        URL.revokeObjectURL(url);
        showToast('flagged.json stiahnutý — ulož ho do ad-generator/');
      }

      async function copyFlagged() {
        const data = getFlagged();
        const arr = Object.entries(data).map(([id, v]) => ({ id, ...v }));
        const payload = { exported_at: new Date().toISOString(), count: arr.length, items: arr };
        try {
          await navigator.clipboard.writeText(JSON.stringify(payload, null, 2));
          showToast('JSON skopírovaný do clipboardu — vlož do chatu');
        } catch (e) {
          showToast('Clipboard zlyhal — použi Stiahnuť');
        }
      }

      function safeName(c) {
        return `${c.dataset.country || ''}_${c.dataset.brand || ''}_t${c.dataset.templateNum || ''}_${c.dataset.adId || 'banner'}.png`
          .replace(/[^\\w.\\-]+/g, '-');
      }
      async function downloadSelected() {
        const flagged = getFlagged();
        const ids = Object.keys(flagged);
        if (!ids.length) { showToast('Nič nie je označené'); return; }
        const cards = {};
        document.querySelectorAll('.card').forEach(c => cards[c.dataset.bannerId] = c);
        const list = ids.map(id => cards[id]).filter(Boolean);

        if (window.showDirectoryPicker) {
          let dir;
          try { dir = await window.showDirectoryPicker(); }
          catch (e) { return; }  // user zrušil
          let ok = 0, fail = 0;
          for (const c of list) {
            try {
              const resp = await fetch(c.dataset.file);
              const blob = await resp.blob();
              const fh = await dir.getFileHandle(safeName(c), { create: true });
              const w = await fh.createWritable();
              await w.write(blob); await w.close();
              ok++;
            } catch (e) { fail++; }
          }
          showToast(`Uložené ${ok} bannerov${fail ? ' · ' + fail + ' zlyhalo' : ''}`);
        } else {
          let ok = 0, fail = 0;
          for (const c of list) {
            try {
              const resp = await fetch(c.dataset.file);
              const blob = await resp.blob();
              const url = URL.createObjectURL(blob);
              const a = document.createElement('a');
              a.href = url; a.download = safeName(c); a.click();
              URL.revokeObjectURL(url); ok++;
              await new Promise(r => setTimeout(r, 150));
            } catch (e) { fail++; }
          }
          showToast(`Stiahnuté ${ok} (predvolený priečinok)${fail ? ' · ' + fail + ' zlyhalo' : ''}`);
        }
      }

      function clearFlags() {
        if (!confirm('Naozaj zrušiť všetky označenia?')) return;
        localStorage.removeItem(STORAGE_KEY);
        localStorage.removeItem(STORAGE_KEY + '-seeded');
        document.querySelectorAll('.card.flagged').forEach(c => c.classList.remove('flagged'));
        updateCounter();
        showToast('Všetky označenia zrušené');
      }

      // Lightbox
      let lbCards = [];
      let lbIndex = 0;
      let lbWheelLock = false;
      function showLightbox() {
        const card = lbCards[lbIndex];
        if (!card) return;
        document.getElementById('lb-img').src = card.dataset.file;
        document.getElementById('lb-caption').textContent =
          `${card.dataset.country || ''} · ${card.dataset.adId || ''} · ${card.dataset.headline || ''}  (${lbIndex + 1}/${lbCards.length})`;
        updateLbFlag();
      }
      function updateLbFlag() {
        const card = lbCards[lbIndex];
        const btn = document.getElementById('lb-flag');
        if (!card || !btn) return;
        const on = card.classList.contains('flagged');
        btn.classList.toggle('on', on);
        btn.textContent = on ? '🚩' : '🏳️';
      }
      function lbToggleFlag() {
        const card = lbCards[lbIndex];
        if (!card) return;
        toggleFlag(card);
        updateLbFlag();
      }
      function openLightbox(card) {
        lbCards = [...document.querySelectorAll('.card')].filter(c => c.style.display !== 'none');
        lbIndex = lbCards.indexOf(card);
        if (lbIndex < 0) { lbCards = [card]; lbIndex = 0; }
        showLightbox();
        document.getElementById('lightbox').classList.add('open');
      }
      function lbMove(d) {
        if (!lbCards.length) return;
        lbIndex = (lbIndex + d + lbCards.length) % lbCards.length;
        showLightbox();
      }
      function closeLightbox() { document.getElementById('lightbox').classList.remove('open'); }

      // Filter logic
      const filterCountry = document.getElementById('filter-country');
      const filterBrand = document.getElementById('filter-brand');
      const filterProduct = document.getElementById('filter-product');
      const filterOutputs = document.getElementById('filter-outputs');
      const filterSearch = document.getElementById('filter-search');
      const filterSort = document.getElementById('filter-sort');
      const filterFlagged = document.getElementById('filter-flagged');

      function applySort() {
        const mode = filterSort.value;
        const grid = document.getElementById('grid');
        const sections = [...grid.querySelectorAll('.adset-section')];
        sections.sort((a, b) => {
          if (mode === 'name') {
            const an = (a.dataset.brand + ' / ' + a.dataset.outputs).toLowerCase();
            const bn = (b.dataset.brand + ' / ' + b.dataset.outputs).toLowerCase();
            return an.localeCompare(bn);
          }
          const am = parseInt(a.dataset.mtime) || 0;
          const bm = parseInt(b.dataset.mtime) || 0;
          return mode === 'oldest' ? am - bm : bm - am;
        });
        sections.forEach(s => grid.appendChild(s));
      }

      function applyFilters() {
        const co = filterCountry.value.toUpperCase();
        const b = filterBrand.value.toLowerCase();
        const p = filterProduct.value.toLowerCase();
        const s = filterSearch.value.toLowerCase();
        const onlyFlagged = filterFlagged.checked;

        const flagLabel = document.querySelector('label[for=filter-flagged]') || filterFlagged.parentElement;
        flagLabel.classList.toggle('active', onlyFlagged);

        document.querySelectorAll('.card').forEach(card => {
          const cc = (card.dataset.country || '').toUpperCase();
          const cb = (card.dataset.brand || '').toLowerCase();
          const cp = (card.dataset.product || '').toLowerCase();
          const cv = (card.dataset.variant || '').toLowerCase();
          const ch = card.textContent.toLowerCase();
          const isFlagged = card.classList.contains('flagged');

          let show = true;
          if (co && cc !== co) show = false;
          if (b && cb !== b) show = false;
          if (p && cp !== p) show = false;
          if (s && !cv.includes(s) && !ch.includes(s)) show = false;
          if (onlyFlagged && !isFlagged) show = false;

          card.style.display = show ? '' : 'none';
        });

        // Filter na sekciu (priečinok) + schovaj sekcie bez viditeľných kariet
        const outSel = filterOutputs.value;
        document.querySelectorAll('.adset-section').forEach(section => {
          if (outSel && section.dataset.outputs !== outSel) {
            section.style.display = 'none';
            return;
          }
          const hasVisible = [...section.querySelectorAll('.card')].some(c => c.style.display !== 'none');
          section.style.display = hasVisible ? '' : 'none';
        });
      }

      // Wire up
      document.addEventListener('DOMContentLoaded', () => {
        renderFlags();

        // Lightbox: klik na obrázok otvorí prekrytie (nie nový tab)
        document.querySelectorAll('.card-img-link').forEach(a => {
          a.addEventListener('click', e => { e.preventDefault(); openLightbox(a.closest('.card')); });
        });
        document.getElementById('lb-close').addEventListener('click', closeLightbox);
        document.getElementById('lb-flag').addEventListener('click', lbToggleFlag);
        document.getElementById('lb-prev').addEventListener('click', () => lbMove(-1));
        document.getElementById('lb-next').addEventListener('click', () => lbMove(1));
        document.getElementById('lightbox').addEventListener('click', e => { if (e.target.id === 'lightbox') closeLightbox(); });
        document.getElementById('lightbox').addEventListener('wheel', e => {
          e.preventDefault();
          if (lbWheelLock) return;
          lbWheelLock = true;
          lbMove(e.deltaY > 0 ? 1 : -1);
          setTimeout(() => { lbWheelLock = false; }, 220);
        }, { passive: false });
        document.addEventListener('keydown', e => {
          if (!document.getElementById('lightbox').classList.contains('open')) return;
          if (e.key === 'Escape') closeLightbox();
          else if (e.key === 'ArrowRight') lbMove(1);
          else if (e.key === 'ArrowLeft') lbMove(-1);
          else if (e.key === 'f' || e.key === 'F') lbToggleFlag();
        });

        document.querySelectorAll('.flag-btn').forEach(btn => {
          btn.addEventListener('click', e => {
            e.preventDefault();
            e.stopPropagation();
            toggleFlag(btn.closest('.card'));
          });
        });

        document.getElementById('btn-download').addEventListener('click', downloadSelected);
        document.getElementById('btn-export').addEventListener('click', exportFlagged);
        document.getElementById('btn-copy').addEventListener('click', copyFlagged);
        document.getElementById('btn-clear').addEventListener('click', clearFlags);

        filterCountry.addEventListener('change', applyFilters);
        filterBrand.addEventListener('change', applyFilters);
        filterProduct.addEventListener('change', applyFilters);
        filterOutputs.addEventListener('change', applyFilters);
        filterSearch.addEventListener('input', applyFilters);
        filterSort.addEventListener('change', applySort);
        filterFlagged.addEventListener('change', applyFilters);

        // Predfilter z URL (?product=...&outputs=...&brand=...&country=...&search=...)
        const qp = new URLSearchParams(window.location.search);
        const setSel = (el, val) => {
          if (!val) return;
          const opt = [...el.options].find(o => o.value.toLowerCase() === val.toLowerCase());
          if (opt) el.value = opt.value;
        };
        setSel(filterBrand, qp.get('brand'));
        setSel(filterProduct, qp.get('product'));
        setSel(filterOutputs, qp.get('outputs'));
        setSel(filterCountry, qp.get('country'));
        if (qp.get('search')) filterSearch.value = qp.get('search');
        if (qp.has('brand') || qp.has('product') || qp.has('outputs') || qp.has('country') || qp.has('search')) applyFilters();
      });
    """

    # Build per-section HTML instead of flat grid
    sections = []
    for ad_set in items:
        section_cards = []
        section_mtime = 0
        for result in ad_set["manifest"].get("results", []):
            section_cards.append(build_card(result, ad_set))
            rel_str = relpath_from_root(result.get("file", ""))
            abs_path = ROOT / rel_str
            if abs_path.exists():
                section_mtime = max(section_mtime, int(abs_path.stat().st_mtime))
        if not section_cards:
            continue
        adset_label = ad_set["adset"]
        product_label = ad_set["product"]
        brand_label = ad_set["brand"]
        lang_label = ad_set.get("lang", "sk").upper()
        count = len(section_cards)
        outputs_label = ad_set.get("outputs", "")
        from datetime import datetime as _dt
        added_label = _dt.fromtimestamp(section_mtime).strftime("%d.%m. %H:%M") if section_mtime else "—"
        section_data_attrs = f'data-brand="{html_lib.escape(brand_label)}" data-adset="{html_lib.escape(adset_label)}" data-product="{html_lib.escape(product_label)}" data-outputs="{html_lib.escape(outputs_label)}" data-mtime="{section_mtime}"'
        section_html = f"""
  <section class="adset-section" {section_data_attrs}>
    <div class="section-header">
      <span class="section-title">📁 {html_lib.escape(outputs_label)}</span>
      <span class="section-meta">{html_lib.escape(brand_label)} · {html_lib.escape(product_label)} · {html_lib.escape(lang_label)}</span>
      <span class="section-added">🕒 {added_label}</span>
      <span class="section-count">{count} banner{"y" if 2 <= count <= 4 else "ov" if count >= 5 else ""}</span>
    </div>
    <div class="grid">
{"".join(section_cards)}
    </div>
  </section>"""
        sections.append((section_mtime, section_html))

    # Default: zoradené od najnovšieho po najstaršie
    sections.sort(key=lambda t: t[0], reverse=True)
    sections_html = [s[1] for s in sections]

    empty_msg = (
        '<div class="empty-state">'
        'Zatiaľ žiadne bannery.<br><br>'
        'Vygeneruj nejaké podľa workflow v <code>README.md</code> '
        '(Krok 6 — Image Generation). Dashboard auto-discoveruje všetko v '
        '<code>brands/*/products/*/product-image-ads/*/outputs*/manifest.json</code> '
        'a po novom builde sa tu objavia.'
        '</div>'
    )
    grid_content = "\n".join(sections_html) if sections_html else empty_msg

    return f"""<!DOCTYPE html>
<html lang="sk">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ad Generator — Multi-Brand Dashboard</title>
<style>{css}</style>
</head>
<body>

<header>
  <h1>Ad Generator — Dashboard</h1>
  <div class="subtitle">Aktualizované {timestamp} · {len(brands_set)} brandov · {total_done} bannerov</div>

  <div class="topbar">
    <div class="progress-global">
      <div class="progress-global-label">
        <span>Celkový progress</span>
        <span><strong>{total_done}</strong> / {total_attempted} vygenerovaných · {total_failed} fail</span>
      </div>
      <div class="bar-wrap"><div class="bar" style="width:{global_pct:.1f}%"></div><span class="bar-text">{global_pct:.1f}%</span></div>
    </div>

    <div class="flag-panel">
      <div class="flag-counter">🚩 <span class="num" id="flag-counter-num">0</span> <span style="font-size:0.85rem;color:#888">označených</span></div>
      <div class="flag-actions">
        <button id="btn-download" class="primary">⬇ Stiahnuť označené</button>
        <button id="btn-export">💾 flagged.json</button>
        <button id="btn-copy">📋 Skopírovať JSON</button>
        <button id="btn-clear" class="danger">✕ Zrušiť všetky</button>
      </div>
    </div>
  </div>

  <div class="filters">
    <label>Krajina: <select id="filter-country"><option value="">všetky</option>{country_options}</select></label>
    <label>Brand: <select id="filter-brand"><option value="">všetky</option>{brand_options}</select></label>
    <label>Produkt: <select id="filter-product"><option value="">všetky</option>{product_options}</select></label>
    <label>📁 Sekcia: <select id="filter-outputs"><option value="">všetky</option>{outputs_options}</select></label>
    <label>Hľadať: <input type="search" id="filter-search" placeholder="V1, BD01, hero, leto..." /></label>
    <label>Zoradiť: <select id="filter-sort"><option value="newest">🕒 Najnovšie</option><option value="oldest">Najstaršie</option><option value="name">Názov A–Z</option></select></label>
    <label for="filter-flagged"><input type="checkbox" id="filter-flagged"> 🚩 len označené</label>
  </div>
</header>

<div id="grid">
{grid_content}
</div>

<div class="lightbox" id="lightbox">
  <button class="lb-flag" id="lb-flag" title="Označiť / odznačiť (F)">🏳️</button>
  <button class="lb-close" id="lb-close" title="Zavrieť (Esc)">✕</button>
  <button class="lb-prev" id="lb-prev" title="Predošlý (←)">‹</button>
  <img class="lb-img" id="lb-img" src="" alt="">
  <button class="lb-next" id="lb-next" title="Ďalší (→)">›</button>
  <div class="lb-caption" id="lb-caption"></div>
</div>

<div class="toast" id="toast"></div>

<script>{js}</script>

</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description="Build multi-brand dashboard for ad-generator")
    ap.add_argument("--output", "-o", default=str(ROOT / "dashboard.html"), help="Output HTML path (default: ad-generator/dashboard.html)")
    ap.add_argument("--flagged-seed", default=str(ROOT / "flagged.json"), help="Path to existing flagged.json to pre-seed (default: ad-generator/flagged.json)")
    args = ap.parse_args()

    items = discover_all_brands()

    # Pre-seed flagged.json ak existuje
    flagged_seed = {}
    seed_path = Path(args.flagged_seed)
    if seed_path.exists():
        try:
            data = json.loads(seed_path.read_text(encoding="utf-8"))
            # Akceptujeme buď {items: [...]} alebo {id1: {...}, id2: {...}}
            if isinstance(data, dict) and "items" in data:
                for it in data["items"]:
                    if "id" in it:
                        flagged_seed[it["id"]] = {k: v for k, v in it.items() if k != "id"}
            elif isinstance(data, dict):
                flagged_seed = data
        except Exception as e:
            print(f"⚠ Nemôžem čítať {seed_path}: {e}")

    html_content = build_html(items, flagged_seed)
    output_path = Path(args.output)
    output_path.write_text(html_content, encoding="utf-8")

    brands = sorted({i["brand"] for i in items})
    total = sum(i["manifest"].get("total_generated", 0) for i in items)
    print(f"✓ Dashboard saved: {output_path}")
    print(f"  Brandy: {len(brands)} ({', '.join(brands)})")
    print(f"  Ad-sets: {len(items)}")
    print(f"  Total bannerov: {total}")
    if flagged_seed:
        print(f"  Pre-seeded flagy: {len(flagged_seed)}")


if __name__ == "__main__":
    main()
