"""Generate offline JS lookup from the same reviewed catalogue."""
import json
from pathlib import Path
root = Path(__file__).resolve().parents[1]
table = {}
for row in (root / "core/language_catalog.tsv").read_text(encoding="utf-8").splitlines():
    if not row or row.startswith("#"):
        continue
    source, tw, fr = row.split("\t")
    table[source] = {"tw": tw, "fr": fr}
out = root / "static/mo9-language.js"
out.write_text("(() => { const table = "+json.dumps(table, ensure_ascii=False)+"; window.mo9Text = (text) => Object.hasOwn(table,text) ? (table[text][document.documentElement.lang] || text) : text; })();\n", encoding="utf-8")

with out.open("a", encoding="utf-8") as stream:
    stream.write("document.addEventListener(\"DOMContentLoaded\",()=>{document.querySelectorAll(\"[data-language-switch]\").forEach(form=>{const select=form.querySelector(\"select[name=language]\");if(!select)return;form.dataset.enhanced=\"true\";select.addEventListener(\"change\",()=>{if(form.dataset.submitting)return;form.dataset.submitting=\"true\";form.requestSubmit();});});});\n")
