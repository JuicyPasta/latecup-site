"""Copy Latecup's pages from the pages repository into a site of their own.

usage: python mirror.py <checkout of juicypasta.github.io> <out folder>

The pages are written and built in JuicyPasta/juicypasta.github.io, under
latecup/, and served at https://juicypasta.github.io/latecup/. This puts the
same files at the root of https://latecup.app/:

  * every file of latecup/ is copied as it is;
  * in text files, the old address of the pages becomes the new one
    (canonical links, og: tags, JSON-LD). The data feed's address
    (…/latecup-data/…) is another thing and is left alone;
  * sitemap.xml lists the Latecup pages of the source sitemap at the new
    address, and robots.txt points to it.

Nothing is fetched and nothing is decided here: what the source has is what
the site gets.
"""
import re
import shutil
import sys
from pathlib import Path

OLD = "https://juicypasta.github.io/latecup"
NEW = "https://latecup.app"
# the pages' own address, with or without a path after it; never "latecup-data", the feed
PAGES = re.compile(re.escape(OLD) + r"(?![-\w])(/?)")
TEXT = {".html", ".xml", ".json", ".js", ".css", ".txt", ".webmanifest", ".svg"}


def rewrite(text):
    """The pages' old address -> the new one: `…/latecup/x` -> `…/x`, and the address alone -> the site's root."""
    return PAGES.sub(NEW + "/", text)


def sitemap(source_xml):
    """The <url> entries of the source sitemap that are Latecup's, at the new address."""
    urls = re.findall(r"<url>\s*<loc>(.*?)</loc>(?:\s*<lastmod>(.*?)</lastmod>)?\s*</url>", source_xml, flags=re.S)
    rows = []
    for loc, lastmod in urls:
        if not PAGES.match(loc):
            continue
        new = rewrite(loc)
        rows.append(f"  <url><loc>{new}</loc>" + (f"<lastmod>{lastmod}</lastmod>" if lastmod else "") + "</url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(rows) + "\n</urlset>\n"), len(rows)


def mirror(source, out):
    source, out = Path(source), Path(out)
    pages = source / "latecup"
    if not (pages / "index.html").is_file():
        raise SystemExit(f"{pages}/index.html is not there: nothing is written")
    if out.exists():
        shutil.rmtree(out)
    files = changed = 0
    for f in sorted(p for p in pages.rglob("*") if p.is_file()):
        rel = f.relative_to(pages)
        if any(part.startswith(".") for part in rel.parts):
            continue
        to = out / rel
        to.parent.mkdir(parents=True, exist_ok=True)
        files += 1
        if f.suffix.lower() in TEXT:
            text = f.read_text(encoding="utf-8")
            new = rewrite(text)
            changed += new != text
            to.write_text(new, encoding="utf-8")
        else:
            shutil.copyfile(f, to)
    xml, n = sitemap((source / "sitemap.xml").read_text(encoding="utf-8")) if (source / "sitemap.xml").is_file() else ("", 0)
    if n:
        (out / "sitemap.xml").write_text(xml, encoding="utf-8")
        (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {NEW}/sitemap.xml\n", encoding="utf-8")
    (out / ".nojekyll").write_text("")
    front = (out / "index.html").read_text(encoding="utf-8")
    if OLD + "/" in front.replace(OLD + "-data", ""):
        raise SystemExit("the front page still names the old address: nothing should be published")
    return files, changed, n


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    files, changed, n = mirror(sys.argv[1], sys.argv[2])
    print(f"{files} files, {changed} with the address rewritten, {n} pages in the sitemap")
