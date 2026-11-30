from pathlib import Path

CATALOG = {}
for row in Path(__file__).with_name("language_catalog.tsv").read_text(encoding="utf-8").splitlines():
    if not row or row.startswith("#"):
        continue
    source, tw, fr = row.split("\t")
    CATALOG[source] = {"tw": tw, "fr": fr}

def lookup(source, code):
    original = str(source or "")
    if code not in ("tw", "fr"):
        return original
    return CATALOG.get(original, {}).get(code, original)


def tr(source):
    from django.utils.translation import get_language
    return lookup(source, (get_language() or "en").split("-")[0])
