#!/usr/bin/env python3
"""Generate static article pages only from explicitly verified official text records.

Input JSON: a list of records with:
system_slug, system_name, article_number, title, slug, official_text,
official_source_url, source_authority, verification_status="published",
last_verified (ISO date), canonical_base (optional).
Unverified research-dataset records are deliberately skipped.
"""
import argparse, html, json, re
from pathlib import Path
from urllib.parse import quote

def esc(value):
    return html.escape(str(value or ""), quote=True)

def valid_slug(value):
    value = str(value or "")
    if not re.fullmatch(r"[a-z0-9-]{1,100}", value):
        raise ValueError(f"Invalid slug: {value!r}")
    return value

def render(record, base):
    required = ["system_slug", "system_name", "article_number", "title",
                "slug", "official_text", "official_source_url",
                "source_authority", "last_verified"]
    missing = [key for key in required if not str(record.get(key, "")).strip()]
    if missing:
        raise ValueError("Missing required fields: " + ", ".join(missing))
    system_slug = valid_slug(record["system_slug"])
    slug = valid_slug(record["slug"])
    url = f"{base.rstrip('/')}/library/{system_slug}/articles/{slug}.html"
    text = str(record["official_text"]).strip()
    paragraphs = [p.strip() for p in re.split(r"\\n\\s*\\n", text) if p.strip()]
    body = "\\n".join(f"<p>{esc(p).replace(chr(10), '<br>')}</p>" for p in paragraphs)
    title = f"{record['title']} – {record['system_name']} | المكتبة القانونية"
    description = f"النص الرسمي لـ{record['article_number']} من {record['system_name']}، مع المصدر الحكومي وتاريخ آخر تحقق."
    return f\'''<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(description)}"><meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{esc(url)}"><meta property="og:type" content="article"><meta property="og:locale" content="ar_SA"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(description)}"><meta property="og:url" content="{esc(url)}">
<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@type":"Legislation","name":record["title"],"legislationIdentifier":record["article_number"],"legislationJurisdiction":{"@type":"AdministrativeArea","name":"المملكة العربية السعودية"},"url":url,"isPartOf":{"@type":"Legislation","name":record["system_name"]}},ensure_ascii=False)}</script>
<style>body{{margin:0;background:#f4f2eb;color:#24352b;font:16px/2 system-ui,Arial}}main{{max-width:850px;margin:35px auto;padding:0 18px}}article{{background:#fffefa;border:1px solid #e4dfd3;border-radius:8px;padding:25px}}h1,h2{{color:#35432f}}.source{{background:#f3ead8;padding:15px;margin:20px 0}}a{{color:#876b3f}}</style></head>
<body><main><nav><a href="../../{system_slug}.html">صفحة النظام</a> ← <a href="../../../index.html">المكتبة القانونية</a></nav>
<article><h1>{esc(record["title"])}</h1><p><strong>{esc(record["system_name"])} · {esc(record["article_number"])}</strong></p>
<h2>النص النظامي</h2>{body}
<div class="source"><strong>المصدر:</strong> {esc(record["source_authority"])}<br><strong>آخر تحقق:</strong> {esc(record["last_verified"])}<br><a href="{esc(record["official_source_url"])}" target="_blank" rel="noopener noreferrer">فتح النص الرسمي لدى الجهة المصدرة</a></div>
<p>يعرض النص أعلاه وفق سجل موثق للمصدر. يرجى الرجوع إلى الجهة الرسمية للتحقق من أي تعديل لاحق.</p></article></main></body></html>\'''

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("."))
    parser.add_argument("--base", default="https://hissah.sa")
    args = parser.parse_args()
    records = json.loads(args.input.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise SystemExit("Input must be a JSON array")
    made, skipped = 0, 0
    for record in records:
        if record.get("verification_status") != "published":
            skipped += 1
            continue
        target = args.output / "library" / valid_slug(record["system_slug"]) / "articles" / (valid_slug(record["slug"]) + ".html")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(record, args.base), encoding="utf-8")
        made += 1
    print(f"Generated: {made}; skipped unverified: {skipped}")

if __name__ == "__main__":
    main()
