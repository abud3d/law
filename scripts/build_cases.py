#!/usr/bin/env python3
"""Build verified case pages and their sitemap from cases/data/cases.json."""
import html, json, re
from urllib.parse import urlparse
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"cases/data/cases.json"
TEMPLATE=(ROOT/"cases/_template.html").read_text(encoding="utf-8")
CATEGORIES=json.loads((ROOT/"cases/data/categories.json").read_text(encoding="utf-8"))
BASE="https://hissah.sa/cases/"
def esc(v): return html.escape(str(v or ""), quote=True)
def block(v):
    if isinstance(v,list): return "<ul>"+ "".join("<li>"+esc(x)+"</li>" for x in v)+"</ul>" if v else "<p>لم ترد تفاصيل موثقة في المصدر المنشور.</p>"
    if not v: return "<p>لم ترد تفاصيل موثقة في المصدر المنشور.</p>"
    # Content fields are authored HTML in the reviewed dataset; escape plain text by default.
    return str(v) if re.search(r"</?(p|ul|ol|li|a|strong|em|blockquote|h[3-6])(?:\s|>)",str(v),re.I) else "<p>"+esc(v)+"</p>"
def link_list(items):
    return "".join('<li><a href="'+esc(x["url"])+'">'+esc(x["title"])+'</a></li>' for x in items) or "<li>لا توجد روابط إضافية موثقة حالياً.</li>"
def main():
    rows=json.loads(DATA.read_text(encoding="utf-8"))
    cats={c["id"]:c["name"] for c in CATEGORIES}
    valid=[c for c in rows if c.get("published") is True and c.get("verified") is True]
    slugs=set()
    for c in valid:
        required=["id","slug","title","meta_title","meta_description","summary","type","categories"]
        missing=[k for k in required if not c.get(k)]
        if missing: raise SystemExit(f'{c.get("id","?")}: missing {missing}')
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",c["slug"]): raise SystemExit("Invalid slug: "+c["slug"])
        if c["slug"] in slugs: raise SystemExit("Duplicate slug: "+c["slug"])
        slugs.add(c["slug"])
        if c["type"] not in ("official_decision","educational_case_study"): raise SystemExit("Unknown case type: "+c["slug"])
        if len(str(c["summary"])) < 80: raise SystemExit("Summary too short for publication: "+c["slug"])
        substantive=("facts","claims","legal_issue","arguments","reasons","outcome","legal_references","lessons")
        if sum(bool(c.get(k)) for k in substantive) < 3: raise SystemExit("Insufficient substantive sections: "+c["slug"])
        if c["type"]=="official_decision" and not c.get("source_url"): raise SystemExit("Official case requires source_url: "+c["slug"])
        if c.get("source_url") and urlparse(c["source_url"]).scheme != "https": raise SystemExit("Source URL must use HTTPS: "+c["slug"])
        if c["type"]=="educational_case_study" and len(str(c.get("educational_notice",""))) < 25: raise SystemExit("Educational notice is too short: "+c["slug"])
        if c["type"]=="educational_case_study" and not c.get("educational_notice"): raise SystemExit("Educational case requires explicit notice: "+c["slug"])
        for item in c.get("library_links",[]):
            if not item.get("title") or not item.get("url") or urlparse(item["url"]).scheme not in ("https",""): raise SystemExit("Invalid library link: "+c["slug"])
    urls=[]
    for c in valid:
        related=[x for x in valid if x["id"]!=c["id"] and set(x.get("categories",[]))&set(c.get("categories",[]))]
        related=related[:6]
        labels=[cats[x] for x in c["categories"] if x in cats]
        canonical=BASE+c["slug"]+"/"
        ld={"@context":"https://schema.org","@type":"Article","headline":c["title"],"description":c["meta_description"],"inLanguage":"ar","mainEntityOfPage":canonical,"author":{"@type":"Organization","name":"حصة عبدالعزيز آل علي"},"publisher":{"@type":"Organization","name":"حصة عبدالعزيز آل علي"}}
        if c.get("date_published"): ld["datePublished"]=c["date_published"]
        if c.get("date_modified"): ld["dateModified"]=c["date_modified"]
        crumbs={"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"الرئيسية","item":"https://hissah.sa/"},{"@type":"ListItem","position":2,"name":"موسوعة القضايا","item":BASE},{"@type":"ListItem","position":3,"name":c["title"],"item":canonical}]}
        jsonld=json.dumps([ld,crumbs],ensure_ascii=False).replace("</","<\\/")
        replacements={
          "META_TITLE":esc(c["meta_title"]),"META_DESCRIPTION":esc(c["meta_description"]),"ROBOTS":"index,follow" if c.get("indexable") is True else "noindex,follow",
          "CANONICAL":canonical,"JSON_LD":jsonld,"TITLE":esc(c["title"]),"SUMMARY":block(c["summary"]),
          "BREADCRUMB_TITLE":esc(c["title"]),"CATEGORY_LABELS":"".join('<span class="tag">'+esc(x)+'</span>' for x in labels),
          "EDUCATIONAL_NOTICE":'<div class="notice">'+esc(c["educational_notice"])+'</div>' if c["type"]=="educational_case_study" else "",
          "FACTS":block(c.get("facts")),"CLAIMS":block(c.get("claims")),"LEGAL_ISSUE":block(c.get("legal_issue")),
          "ARGUMENTS":block(c.get("arguments")),"REASONS":block(c.get("reasons")),"OUTCOME":block(c.get("outcome")),
          "LEGAL_REFERENCES":block(c.get("legal_references")),"LESSONS":block(c.get("lessons")),
          "SOURCE_BLOCK":(('<a href="'+esc(c["source_url"])+'" rel="nofollow noopener">'+esc(c.get("source_title") or c["source_url"])+'</a><br>') if c.get("source_url") else "")+esc(c.get("source_locator",""))+' · تاريخ الاطلاع: '+esc(c.get("accessed_at","")),
          "RELATED_CASES":link_list([{"title":x["title"],"url":"../"+x["slug"]+"/"} for x in related]),
          "LIBRARY_LINKS":link_list(c.get("library_links",[])),
          "CATEGORY_LINKS":link_list([{"title":cats[x],"url":"../?category="+x} for x in c["categories"] if x in cats]),
          "YEAR":str(date.today().year)}
        page=TEMPLATE
        for key,value in replacements.items(): page=page.replace("{{"+key+"}}",value)
        out=ROOT/"cases"/c["slug"]/"index.html";out.parent.mkdir(parents=True,exist_ok=True);out.write_text(page,encoding="utf-8")
        if c.get("indexable") is True: urls.append(canonical)
    if valid: urls.insert(0, BASE)
    xml='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join("  <url><loc>"+html.escape(u)+"</loc></url>\n" for u in urls)+"</urlset>\n"
    (ROOT/"sitemap-cases.xml").write_text(xml,encoding="utf-8")
    index_path=ROOT/"cases/index.html"
    index_html=index_path.read_text(encoding="utf-8")
    index_html=re.sub(r'<meta name="robots" content="[^"]+">', '<meta name="robots" content="'+("index,follow" if valid else "noindex,follow")+'">', index_html, count=1)
    index_path.write_text(index_html,encoding="utf-8")
    print(f"Built {len(valid)} verified case pages; {len(urls)} indexable URLs.")
if __name__=="__main__": main()
