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
