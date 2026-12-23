"""Build the public GitHub Pages copy of the tracker into ./docs.

The private catalog_data.js carries the maintainer's own collection (qty,
owned flags, and the AVA fields derived from them). The public copy blanks all
of that so every visitor starts from an empty collection.

Run after extract.py:   python build_public.py
"""
import json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "docs"

text = (ROOT / "catalog_data.js").read_text(encoding="utf-8")
m = re.search(r"const CATALOG_DATA = (\[.*\]);", text, re.S)
data = json.loads(m.group(1))

for r in data:
    r["have"] = False
    r["qty"] = 0
    r["painted"] = "Unpainted"
    r["ownedUnitTotal"] = 0      # derived from the maintainer's quantities
    r["avaStatus"] = ""          # ditto ("OVER AVA" etc.)
    r["reference"] = None

# Saved CSV/JSON files refer to models by id, so an id that has ever been
# published must stay in the catalog or be mapped to its replacement in
# id_aliases.js. Checked before anything in docs/ is touched.
LEDGER = ROOT / "published_ids.json"
ledger = json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.exists() else {}
aliases = json.loads(re.search(r"const ID_ALIASES = (\{.*\});", (ROOT / "id_aliases.js").read_text(encoding="utf-8"), re.S).group(1))
ids = [r["id"] for r in data]
current = set(ids)
problems = [f"duplicate id: {i}" for i in sorted(current) if ids.count(i) > 1]
problems += [f"published id missing: {i} ({ledger[i]})" for i in ledger if i not in current and i not in aliases]
problems += [f"alias target not in catalog: {a} -> {b}" for a, b in aliases.items() if b not in current]
problems += [f"alias would hide a live model: {a}" for a in aliases if a in current]
if problems:
    print("BUILD STOPPED - old CSV files would no longer match:")
    print("\n".join("  " + p for p in problems))
    print("Restore the id, or map it in id_aliases.js as \"OLD-ID\": \"NEW-ID\".")
    sys.exit(1)
for r in data:
    label = f"{r['unit']} | {r['sculpt'] or ''}"
    if ledger.get(r["id"], label) != label:
        print(f"CHECK: {r['id']} was '{ledger[r['id']]}', now '{label}' - must still be the same sculpt")
    ledger[r["id"]] = label
LEDGER.write_text(json.dumps(ledger, ensure_ascii=False, indent=0, sort_keys=True) + "\n", encoding="utf-8")

if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir()
(OUT / "catalog_data.js").write_text(
    "const CATALOG_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
    encoding="utf-8",
)
for f in ("index.html", "app.js", "id_aliases.js", "style.css"):
    shutil.copy(ROOT / f, OUT / f)
(OUT / "images").mkdir()
for name in {r["image"] for r in data if r["image"]}:   # only photos in use
    shutil.copy(ROOT / name, OUT / name)
(OUT / ".nojekyll").write_text("")

leaks = sum(1 for r in data if r["qty"] or r["have"] or r["ownedUnitTotal"])
print(f"public build: {len(data)} rows -> {OUT}  (owned-data leaks: {leaks})")
sys.exit(1 if leaks else 0)
