"""Report candidate untranslated UI fragments across first-party templates. No business data."""
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE","config.settings")
import django
django.setup()
from core.language_loader import instrument
root=Path(__file__).resolve().parents[1]
report={}
for folder in ("templates","marketplace/templates"):
    for path in sorted((root/folder).rglob("*.html")):
        missing=set()
        instrument(path.read_text(encoding="utf-8"),missing)
        if missing:
            report[str(path.relative_to(root))]=sorted(missing)
print(json.dumps(report,ensure_ascii=False,indent=2))
print(f"\n{len(report)} templates contain untranslated candidates.",file=__import__("sys").stderr)
