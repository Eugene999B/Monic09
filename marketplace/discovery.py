"""Truthful, host-aware public discovery markup for MO9's indexable pages.

No fabricated reviews, corporate registration, worldwide shipping or locations.
The site name and product data come from actual public pages and listings.
"""
import json
from decimal import Decimal, InvalidOperation

from django.conf import settings

ORG = "https://monic09.invalid/#organization"
PAGE_NAMES = {
    "/": "MONIC 09 Enterprise",
    "/about/": "About MO9",
    "/wholesale/": "Wholesale & bulk supply",
    "/faq/": "Help and frequently asked questions",
    "/delivery/": "Delivery and collection",
    "/returns-policy/": "Returns and refunds",
    "/contact/": "Contact MO9",
    "/terms/": "Terms of service",
    "/privacy/": "Privacy notice",
    "/market/": "MO9 Market",
}


def page_title(path, title, category_name=None, listing=None):
    if path == "/":
        return "MONIC 09 Enterprise | Retail & Wholesale Shopping in Ghana"
    if path == "/market/":
        return "MO9 Market | Shop Retail & Wholesale Products in Ghana"
    if path == "/wholesale/":
        return "Wholesale & Bulk Supply in Ghana | MO9"
    if category_name:
        return f"{category_name} Products in Ghana | MO9 Market"
    if listing:
        return f"{listing.display_name} | MO9 Market Ghana"
    return f"{title or PAGE_NAMES.get(path, 'MO9')} | MONIC 09 Enterprise"


def description(path, page=None, listing=None, category_name=None):
    if listing:
        return ((listing.description or "") or
                f"{listing.display_name} at MO9 Market. See current pricing, "
                "selling unit and availability before ordering in Ghana.")[:180]
    if category_name:
        return (f"Browse {category_name} products listed at MO9 Market in Ghana. "
                "Check current prices, pack sizes and availability before ordering.")[:180]
    if path == "/":
        return ("MONIC 09 Enterprise serves retail and wholesale buyers in Ghana. "
                "Browse MO9 Market for current products, pack sizes and prices; "
                "ask about bulk supply, delivery or collection.")
    if path == "/market/":
        return ("Shop available retail and wholesale products at MO9 Market in Ghana. "
                "Explore current categories, prices in Ghana cedis, pack sizes and "
                "delivery or collection options.")
    if path == "/wholesale/":
        return ("Ask MONIC 09 Enterprise about wholesale quantities, business "
                "restocking and bulk orders in Ghana. Request availability, pack sizes "
                "and a quotation before placing a special order.")
    return ((page or {}).get("intro") or
            "Explore retail and wholesale shopping, delivery and customer support "
            "from MONIC 09 Enterprise in Ghana.")[:180]


def _breadcrumb(url, path, name, category_name=None):
    if path == "/":
        return None
    items = [
        {"@type": "ListItem", "position": 1,
         "name": "Home", "item": settings.PUBLIC_SITE_ORIGIN + "/"},
    ]
    if path.startswith("/market/") and path != "/market/":
        items.append({
            "@type": "ListItem", "position": 2, "name": "MO9 Market",
            "item": settings.MARKET_SITE_ORIGIN + "/market/",
        })
    items.append({"@type": "ListItem", "position": len(items) + 1,
                  "name": category_name or name, "item": url})
    return {"@type": "BreadcrumbList", "itemListElement": items}


def structured_data(path, url, title, summary, listing=None, category_name=None):
    """Return safely JSON-encoded schema markup only for an indexable public page."""
    company = settings.PUBLIC_SITE_ORIGIN
    market = settings.MARKET_SITE_ORIGIN
    market_page = path.startswith("/market/")
    brand = {
        "@type": "Organization", "@id": ORG, "name": "MONIC 09 Enterprise",
        "alternateName": "MONIC 09", "url": company + "/",
        "logo": company + "/static/brand/monic09-logo-transparent.png",
        "description": "Retail and wholesale shopping and customer support in Ghana.",
        "areaServed": {"@type": "Country", "name": "Ghana"},
    }
    graph = []
    if path == "/":
        graph.append(brand)
    if path in {"/", "/market/"}:
        graph.append({
            "@type": "WebSite",
            "@id": (market if market_page else company) + "/#website",
            "name": "MO9 Market" if market_page else "MONIC 09 Enterprise",
            "alternateName": "MO9" if not market_page else "MONIC 09 Market",
            "url": (market if market_page else company) + "/",
            "publisher": {"@id": ORG}, "inLanguage": "en-GH",
        })
    page_type = "CollectionPage" if market_page and not listing else "WebPage"
    page_node = {
        "@type": page_type, "@id": url + "#webpage", "url": url,
        "name": title, "description": summary, "inLanguage": "en-GH",
        "isPartOf": {"@id": (market if market_page else company) + "/#website"},
    }
    graph.append(page_node)
    crumb = _breadcrumb(url, path, PAGE_NAMES.get(path, title), category_name)
    if crumb:
        graph.append(crumb)
    if listing:
        node = {
            "@type": "Product", "@id": url + "#product",
            "name": str(listing.display_name),
            "description": str(listing.description or
                               "See current pricing, unit and availability at MO9 Market."),
            "category": str(listing.product.category or "Products"),
            "sku": str(listing.product.sku),
        }
        if listing.image_data:
            node["image"] = market + f"/market/products/{listing.pk}/image/large/"
        try:
            price = Decimal(str(listing.market_price_value))
        except (InvalidOperation, AttributeError, TypeError):
            price = Decimal("-1")
        if price >= 0 and price.is_finite():
            node["offers"] = {
                "@type": "Offer", "url": url, "priceCurrency": "GHS",
                "price": format(price, ".2f"),
                "availability": ("https://schema.org/InStock" if
                                 listing.available_sell_qty else
                                 "https://schema.org/OutOfStock"),
                "seller": {"@id": ORG},
            }
        graph.append(node)
    # No user-provided strings can terminate the JSON-LD script element.
    return json.dumps({"@context": "https://schema.org", "@graph": graph},
                      ensure_ascii=True, separators=(",", ":")).replace(
                          "<", "\\u003c").replace(">", "\\u003e").replace(
                              "&", "\\u0026")
