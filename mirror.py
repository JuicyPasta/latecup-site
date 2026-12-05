"""Copy Latecup's pages from the pages repository into a site of their own.

usage: python mirror.py <checkout of juicypasta.github.io> <out folder>
       python mirror.py --fingerprint <out folder>
       python mirror.py --should-publish <out folder> <record file>

The pages are written and built in JuicyPasta/juicypasta.github.io, under
latecup/, and served at https://juicypasta.github.io/latecup/. This puts the
same files at the root of https://latecup.app/:

  * every file of latecup/ is copied as it is;
  * in text files, the old address of the pages becomes the new one
    (canonical links, og: tags, JSON-LD). The data feed's address
    (…/latecup-data/…) is another thing and is left alone;
  * sitemap.xml lists the Latecup pages of the source sitemap at the new
    address, and robots.txt points to it. A source entry may be at either
    address (the source sitemap moved to the new one on 2026-11-30);
  * the Google site-ownership file at the root of the source repo, if it is
    there, is copied as it is to the root of the site.

Nothing is fetched and nothing is decided here: what the source has is what
the site gets.

--fingerprint prints one sha256 for the whole site (each file's path and
bytes). --should-publish prints publish=true or publish=false for an hourly
run: false only when the record file (the line the last deploy wrote,
"<fingerprint> <unix time>") names this very site and is under 12 hours old.
"""
import hashlib
import re
import shutil
import sys
import time
from pathlib import Path

OLD = "https://juicypasta.github.io/latecup"
NEW = "https://latecup.app"
# the pages' own address, with or without a path after it; never "latecup-data", the feed
PAGES = re.compile(re.escape(OLD) + r"(?![-\w])(/?)")
# the same pages at the new address (what the source sitemap lists since 2026-11-30)
NEW_PAGES = re.compile(re.escape(NEW) + r"(?![-\w.])(/?)")
# Search Console's proof that latecup.app is Jackson's: a public file, served unchanged
OWNERSHIP = "google50d4be6eb4130c77.html"
TEXT = {".html", ".xml", ".json", ".js", ".css", ".txt", ".webmanifest", ".svg"}


def rewrite(text):
    """The pages' old address -> the new one: `…/latecup/x` -> `…/x`, and the address alone -> the site's root."""
    return PAGES.sub(NEW + "/", text)


def sitemap(source_xml):
    """The <url> entries of the source sitemap that are Latecup's, at the new address.

    An entry counts at the old address or at the new one, so the result is the same
    before and after the source moves; a page listed at both comes out once."""
    urls = re.findall(r"<url>\s*<loc>(.*?)</loc>(?:\s*<lastmod>(.*?)</lastmod>)?\s*</url>", source_xml, flags=re.S)
    rows, seen = [], set()
    for loc, lastmod in urls:
        loc = loc.strip()
        if PAGES.match(loc):
            new = rewrite(loc)
        elif NEW_PAGES.match(loc):
            new = NEW_PAGES.sub(NEW + "/", loc, count=1)
        else:
            continue
        if new in seen:
            continue
        seen.add(new)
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
    if (source / OWNERSHIP).is_file():
        shutil.copyfile(source / OWNERSHIP, out / OWNERSHIP)
    (out / ".nojekyll").write_text("")
    front = (out / "index.html").read_text(encoding="utf-8")
    if OLD + "/" in front.replace(OLD + "-data", ""):
        raise SystemExit("the front page still names the old address: nothing should be published")
    return files, changed, n


def fingerprint(folder):
    """One sha256 for the site in folder: every file's path inside it and its bytes, in path order."""
    folder, h = Path(folder), hashlib.sha256()
    for f in sorted((p for p in folder.rglob("*") if p.is_file()), key=lambda p: p.relative_to(folder).as_posix()):
        data = f.read_bytes()
        h.update(f"{f.relative_to(folder).as_posix()}\0{len(data)}\0".encode())
        h.update(data)
    return h.hexdigest()


REPUBLISH_AFTER = 12 * 3600  # an hourly run publishes at least this often, whatever the record says


def should_publish(digest, record, now):
    """(yes, why): should an hourly run publish the site whose fingerprint is digest?

    record is what the last deploy wrote, "<fingerprint> <unix time>", or None. Only the
    last site published counts: a site published before that (a revert) is published again."""
    parts = (record or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        return True, "no readable record of the last site published"
    last, when = parts[0], int(parts[1])
    if last != digest:
        return True, "the site is not the one published last"
    if now - when >= REPUBLISH_AFTER:
        return True, f"published {(now - when) // 3600} h ago: publishing it again"
    return False, f"latecup.app has this site, published {(now - when) // 3600} h ago"


def main(argv):
    if len(argv) == 2 and argv[0] == "--fingerprint":
        print(fingerprint(argv[1]))
        return
    if len(argv) == 3 and argv[0] == "--should-publish":
        record = Path(argv[2])
        yes, why = should_publish(fingerprint(argv[1]), record.read_text() if record.is_file() else None, int(time.time()))
        print(f"publish={'true' if yes else 'false'}")
        print(why, file=sys.stderr)
        return
    if len(argv) != 2 or argv[0].startswith("-"):
        raise SystemExit(__doc__)
    files, changed, n = mirror(argv[0], argv[1])
    print(f"{files} files, {changed} with the address rewritten, {n} pages in the sitemap"
          + (f", and {OWNERSHIP}" if (Path(argv[1]) / OWNERSHIP).is_file() else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
