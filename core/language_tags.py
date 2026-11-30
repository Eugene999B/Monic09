"""Explicit interface translations only; never translate customer or product data."""
from django import template
from django.utils.html import escape
from django.utils.translation import get_language
from .language_catalog import lookup
register = template.Library()

@register.simple_tag(takes_context=True)
def mo9_text(context, source):
    return escape(lookup(source, context.get("mo9_language", "en")))

@register.filter
def mo9_translate(source):
    return lookup(source, (get_language() or "en").split("-")[0])


@register.filter
def mo9_day(value):
    return lookup(str(value), (get_language() or "en").split("-")[0])

@register.filter
def mo9_date(value):
    from django.utils.formats import date_format
    code = (get_language() or "en").split("-")[0]
    if not value:
        return ""
    if code != "tw":
        return date_format(value, "l, j F Y")
    weekdays = ("Dwoada", "Benada", "Wukuada", "Yawda", "Fida", "Memeneda", "Kwasiada")
    months = ("Ɔpɛpɔn", "Ɔgyefoɔ", "Ɔbɛnem", "Oforisuo", "Kɔtɔnimma", "Ayɛwohomumu", "Kitawonsa", "Ɔsanaa", "Ɛbɔ", "Ahinime", "Obubuo", "Ɔpɛnimma")
    return f"{weekdays[value.weekday()]}, {value.day} {months[value.month-1]} {value.year}"
