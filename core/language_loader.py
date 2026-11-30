"""Instrument reviewed static UI labels when compiling Django templates.

Template variables, form values, scripts, URLs and business records are untouched.
A single compiled template serves every language; selection happens at render time.
"""
import html
import json
import re
from django.template.loaders.filesystem import Loader as FS
from django.template.loaders.app_directories import Loader as Apps
from .language_catalog import CATALOG

TOKEN = re.compile(r"({%.*?%}|{{.*?}}|{#.*?#})", re.S)
TAG = re.compile(r"<!--[\s\S]*?-->|<(?:[^<>\"']|\"[^\"]*\"|'[^']*')*>")
MARK = re.compile(r"(\x01\d+\x02)")
ATTR = re.compile(r"""(\b(?:placeholder|aria-label|title)\s*=\s*)(["'])(.*?)\2""", re.S)

def instrument(source, missing=None):
    # Protect Django tokens so quoted arguments cannot break HTML tokenization.
    tokens = []
    def save(match):
        tokens.append(match.group(0))
        return "\x01"+str(len(tokens)-1)+"\x02"
    masked = TOKEN.sub(save, source)
    def tag_for(raw):
        normalized = " ".join(html.unescape(raw.strip()).split())
        if normalized not in CATALOG:
            if missing is not None and re.search(r"[A-Za-z]{2,}", normalized):
                missing.add(normalized)
            return raw
        lead = raw[:len(raw)-len(raw.lstrip())]
        trail = raw[len(raw.rstrip()):]
        return lead + "{% mo9_text " + json.dumps(normalized, ensure_ascii=False) + " %}" + trail
    result = []
    pos = 0
    protected = []
    for match in TAG.finditer(masked):
        chunk = masked[pos:match.start()]
        result.append(chunk if protected else "".join(tag_for(part) if not MARK.fullmatch(part) else part for part in MARK.split(chunk)))
        raw = match.group(0)
        info = re.match(r"<(/?)([a-zA-Z][\w:-]*)", raw)
        if info:
            closing, name = info.group(1), info.group(2).lower()
            if closing and protected and protected[-1] == name:
                protected.pop()
            elif not closing and (name in ("script","style","textarea","pre","code","svg") or (name == "option" and not re.search(r"\bvalue\s*=",raw))):
                protected.append(name)
            if not protected and not closing:
                def attribute(a):
                    value = " ".join(html.unescape(a.group(3)).split())
                    if value not in CATALOG:
                        if missing is not None and re.search(r"[A-Za-z]{2,}", value) and not MARK.search(value):
                            missing.add(value)
                        return a.group(0)
                    # Django tag quoting is independent of the surrounding HTML.
                    return a.group(1)+a.group(2)+"{% mo9_text "+json.dumps(value,ensure_ascii=False)+" %}"+a.group(2)
                raw = ATTR.sub(attribute,raw)
        result.append(raw)
        pos = match.end()
    chunk=masked[pos:]
    result.append(chunk if protected else "".join(tag_for(part) if not MARK.fullmatch(part) else part for part in MARK.split(chunk)))
    return MARK.sub(lambda m:tokens[int(m.group(0)[1:-1])],"".join(result))

class FilesystemLoader(FS):
    def get_contents(self, origin):
        return instrument(super().get_contents(origin))

class AppDirectoriesLoader(Apps):
    def get_contents(self, origin):
        source=super().get_contents(origin)
        # Do not modify third-party/Django admin templates.
        return instrument(source) if "/marketplace/templates/" in str(origin.name).replace("\\","/") or "/core/templates/" in str(origin.name).replace("\\","/") else source
