"""Audit or replace retired application identifiers in tracked source files."""
import argparse
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--rewrite", action="store_true")
args = parser.parse_args()
legacy = "ko" + "fad"
short = "k" + "fd"
retired = (legacy, "ko" + "pex", "ko" + "fex")
pattern = re.compile("|".join(retired) + r"|" + short + r"(?=[-_])", re.I)
files = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
changes = []
issues = []
for rel in filter(None, files):
    path = ROOT / rel
    if not path.is_file() or path.is_symlink():
        continue
    try:
        value = path.read_text(encoding="utf-8")
    except UnicodeError:
        continue
    if args.rewrite:
        original = value
        # Internal and public order identifiers, CSS selectors and JS hooks are
        # changed consistently. No database or transaction history is modified.
        value = re.sub(r"(?i)" + short + r"(?=[-_])", lambda m: "MO9" if m.group().isupper() else "mo9", value)
        value = re.sub(r"(?i)" + legacy + r"\s+impex\s+enterprise", "MONIC 09 Enterprise", value)
        value = re.sub(r"(?i)" + legacy + r"impex\.com", "monic09.invalid", value)
        value = re.sub(r"(?i)" + legacy, lambda m: "MONIC09" if m.group().isupper() else "monic09", value)
        value = value.replace("eugene@monic09.invalid", "legacy-management@monic09.invalid")
        if path.suffix.lower() in {".html", ".css", ".js", ".py"}:
            value = value.replace("chalin-checkout", "mo9-checkout").replace("chalin-single", "mo9-single").replace("chalin-total", "mo9-total").replace("chalin-balance", "mo9-balance")
        if original != value:
            path.write_text(value, encoding="utf-8")
            changes.append(rel)
    for number, line in enumerate(value.splitlines(), 1):
        if pattern.search(line):
            issues.append(f"{rel}:{number}")
    if pattern.search(rel):
        issues.append("retired path: " + rel)
print(f"Audited {len([x for x in files if x])} tracked paths; rewritten {len(changes)}.")
for rel in changes:
    print("Updated", rel)
for issue in issues:
    print("REVIEW", issue)
if issues:
    raise SystemExit("Retired application identifiers still need review.")
