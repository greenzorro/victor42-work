#!/usr/bin/env python3
"""Pre-render static profile, product cards, and JSON-LD into index.html from data.json."""

from __future__ import annotations

import argparse
import html
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data.json"
INDEX_PATH = ROOT / "index.html"
SITE_ORIGIN = "https://victor42.work"


def get_zh(obj: object) -> str:
    if isinstance(obj, dict):
        val = obj.get("zh") or ""
        return str(val)
    return ""


def to_absolute_url(path: str) -> str:
    if not path:
        return ""
    if re.match(r"^https?://", path, re.I):
        return path
    normalized = path.removeprefix("./").lstrip("/")
    return f"{SITE_ORIGIN}/{normalized}"


def build_structured_data(data: dict, date_modified: str) -> str:
    products = data["products"]
    desc_zh = get_zh(data.get("description"))
    profile = data["profile"]
    items = []
    for idx, product in enumerate(products, start=1):
        item: dict = {
            "@type": "SoftwareApplication",
            "name": get_zh(product.get("name")),
            "description": get_zh(product.get("description")),
            "url": product.get("url", ""),
            "applicationCategory": "WebApplication",
            "operatingSystem": "Web",
        }
        if product.get("image"):
            item["image"] = to_absolute_url(str(product["image"]))
        items.append({"@type": "ListItem", "position": idx, "item": item})

    payload = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "Victor42的创造营地",
        "alternateName": "Victor42 Work Tools",
        "url": f"{SITE_ORIGIN}/",
        "description": desc_zh,
        "author": {
            "@type": "Person",
            "name": "Victor42",
            "url": f"{SITE_ORIGIN}/",
            "image": to_absolute_url(str(profile.get("avatar", ""))),
            "jobTitle": "UI/UX Designer & Developer",
            "description": get_zh(profile.get("bio")),
        },
        "publisher": {
            "@type": "Person",
            "name": "Victor42",
            "url": f"{SITE_ORIGIN}/",
        },
        "inLanguage": "zh-CN",
        "copyrightYear": "2011",
        "dateModified": date_modified,
        "mainEntity": {
            "@type": "ItemList",
            "name": "小玩意工具集合",
            "description": desc_zh,
            "numberOfItems": len(products),
            "itemListElement": items,
        },
    }
    raw_json = json.dumps(payload, ensure_ascii=False, indent=2)
    indented = "\n".join(f"    {line}" for line in raw_json.splitlines())
    return (
        '<script type="application/ld+json" id="structured-data">\n'
        f"{indented}\n"
        "    </script>"
    )


def render_profile_inner(profile: dict, title: str) -> str:
    avatar = html.escape(str(profile.get("avatar", "")), quote=True)
    bio = html.escape(get_zh(profile.get("bio")))
    website = profile.get("website", {})
    site_url = html.escape(str(website.get("url", "")), quote=True)
    site_title = html.escape(get_zh(website.get("title")))
    escaped_title = html.escape(title)
    return "\n".join(
        [
            f'                    <div class="profile-avatar"><img src="{avatar}" alt="Victor42头像" loading="lazy" itemprop="image"></div>',
            f'                    <div class="profile-name" itemprop="name">{escaped_title}</div>',
            f'                    <div class="profile-bio" itemprop="description">{bio}</div>',
            f'                    <a href="{site_url}" target="_blank" rel="noopener noreferrer" class="profile-button" itemprop="url">{site_title} →</a>',
        ]
    )


def render_product_card(product: dict) -> str:
    has_image = bool(product.get("image"))
    card_size = "large" if has_image else "small"
    url = html.escape(str(product.get("url", "")), quote=True)
    name = html.escape(get_zh(product.get("name")))
    desc = html.escape(get_zh(product.get("description")))
    emoji = html.escape(str(product.get("emoji", "")))
    aria_label = html.escape(f"访问 {get_zh(product.get('name'))}: {get_zh(product.get('description'))}", quote=True)

    lines = [
        f'                        <a class="product-card {card_size}-card" href="{url}" target="_blank" rel="noopener noreferrer" itemscope="" itemtype="https://schema.org/SoftwareApplication" itemprop="itemListElement" aria-label="{aria_label}">',
    ]
    if has_image:
        img_src = html.escape(str(product["image"]), quote=True)
        img_alt = html.escape(f"{get_zh(product.get('name'))} - {get_zh(product.get('description'))}", quote=True)
        lines.append(
            f'                            <div class="product-image"><img src="{img_src}" alt="{img_alt}" loading="lazy" itemprop="image"></div>'
        )
    lines.extend(
        [
            '                            <div class="product-content">',
            f'                                <div class="product-emoji" aria-hidden="true">{emoji}</div>',
            f'                                <h3 class="product-name" itemprop="name">{name}</h3>',
            f'                                <p class="product-description" itemprop="description">{desc}</p>',
            f'                                <meta itemprop="url" content="{url}">',
            '                                <meta itemprop="applicationCategory" content="WebApplication">',
            "                            </div>",
            "                        </a>",
        ]
    )
    return "\n".join(lines)


def replace_block(content: str, pattern: str, replacement: str, label: str) -> str:
    updated, count = re.subn(pattern, lambda _: replacement, content, count=1, flags=re.S)
    if count != 1:
        raise ValueError(f"Expected 1 match for {label}, got {count}")
    return updated


def prerender(bump_date: bool = False) -> bool:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    products = data.get("products")
    if not isinstance(products, list):
        raise SystemExit("data.json: missing products array")

    original_html = INDEX_PATH.read_text(encoding="utf-8")

    # Preserve existing dateModified unless --bump-date is explicitly requested.
    date_modified = date.today().isoformat() if bump_date else "2026-09-28"
    if not bump_date:
        ld_match = re.search(
            r'<script type="application/ld\+json" id="structured-data">\s*(.*?)\s*</script>',
            original_html,
            flags=re.S,
        )
        if ld_match:
            try:
                existing_ld = json.loads(ld_match.group(1))
                if isinstance(existing_ld.get("dateModified"), str):
                    date_modified = existing_ld["dateModified"]
            except json.JSONDecodeError:
                pass

    updated_html = replace_block(
        original_html,
        r'<script type="application/ld\+json" id="structured-data">.*?</script>',
        build_structured_data(data, date_modified),
        "structured-data",
    )

    profile_inner = render_profile_inner(data["profile"], get_zh(data.get("title")))
    updated_html = replace_block(
        updated_html,
        r'<aside class="profile-section" id="profile-section" itemscope itemtype="https://schema.org/Person">.*?</aside>',
        (
            '<aside class="profile-section" id="profile-section" itemscope itemtype="https://schema.org/Person">\n'
            f"{profile_inner}\n"
            "                </aside>"
        ),
        "profile-section",
    )

    desc_zh = html.escape(get_zh(data.get("description")))
    updated_html = replace_block(
        updated_html,
        r'<p id="description">.*?</p>',
        f'<p id="description">{desc_zh}</p>',
        "description",
    )

    cards_html = "\n".join(render_product_card(p) for p in products)
    updated_html = replace_block(
        updated_html,
        r'(?:<!-- 静态预渲染卡片：[^\n]*\n\s*)?<div class="products-grid" id="products-grid" itemscope itemtype="https://schema.org/ItemList">.*?</div>(?=\s*</section>)',
        (
            '<!-- 静态预渲染卡片：供无 JS 环境与搜索引擎抓取；main.js 加载 data.json 后 replaceChildren 重绘 -->\n'
            '                    <div class="products-grid" id="products-grid" itemscope itemtype="https://schema.org/ItemList">\n'
            f"{cards_html}\n"
            "                    </div>"
        ),
        "products-grid",
    )

    footer_html = (
        '<p id="footer-text">Created by '
        '<a href="https://victor42.work/" target="_blank" rel="noopener noreferrer">Victor42</a> &amp; '
        '<a href="https://github.com/agent-vik/about-me" target="_blank" rel="noopener noreferrer">Vik</a> | '
        '<a href="https://github.com/greenzorro/victor42-work" target="_blank" rel="noopener noreferrer">Code</a>'
        "</p>"
    )
    updated_html = replace_block(
        updated_html,
        r'<p id="footer-text">.*?</p>',
        footer_html,
        "footer-text",
    )

    noscript_tag = '<noscript><style>#content{display:block!important}#loading{display:none!important}</style></noscript>'
    if noscript_tag not in updated_html:
        updated_html = replace_block(
            updated_html,
            r'\s*</body>',
            f"\n    {noscript_tag}\n    </body>",
            "noscript-fallback",
        )

    changed = updated_html != original_html
    if changed:
        INDEX_PATH.write_text(updated_html, encoding="utf-8")
    return changed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bump-date", action="store_true", help="Update JSON-LD dateModified to today.")
    args = parser.parse_args()
    changed = prerender(bump_date=args.bump_date)
    status = "updated" if changed else "unchanged"
    print(f"index.html {status}")


if __name__ == "__main__":
    main()
