"""mirror.py: the pages' address is rewritten, the feed's is not, and the sitemap is Latecup's alone."""
import time
from pathlib import Path

import mirror


def test_the_pages_address_becomes_the_new_one():
    assert mirror.rewrite('<link rel="canonical" href="https://juicypasta.github.io/latecup/">') == \
        '<link rel="canonical" href="https://latecup.app/">'
    assert mirror.rewrite('content="https://juicypasta.github.io/latecup/nyc/chelsea/"') == \
        'content="https://latecup.app/nyc/chelsea/"'
    assert mirror.rewrite('"url":"https://juicypasta.github.io/latecup"') == '"url":"https://latecup.app/"'
    assert mirror.rewrite("https://juicypasta.github.io/latecup/og.png") == "https://latecup.app/og.png"


def test_the_feed_and_other_sites_are_left_alone():
    for same in ["https://juicypasta.github.io/latecup-data/v1/", "https://juicypasta.github.io/latecupx/",
                 "https://juicypasta.github.io/jetcalm/", "https://juicypasta.github.io/", "https://example.com/latecup/"]:
        assert mirror.rewrite(same) == same


def test_a_folder_is_copied_with_its_sitemap(tmp_path):
    src, out = tmp_path / "src", tmp_path / "out"
    (src / "latecup" / "nyc" / "chelsea").mkdir(parents=True)
    (src / "latecup" / "index.html").write_text(
        '<link rel="canonical" href="https://juicypasta.github.io/latecup/"><script src="config.js"></script>')
    (src / "latecup" / "config.js").write_text('FEED = "https://juicypasta.github.io/latecup-data/v1/";')
    (src / "latecup" / "nyc" / "chelsea" / "index.html").write_text(
        '<link rel="canonical" href="https://juicypasta.github.io/latecup/nyc/chelsea/">')
    (src / "latecup" / "icon.png").write_bytes(b"\x89PNG\r\n")
    (src / "sitemap.xml").write_text(
        "<urlset>\n  <url><loc>https://juicypasta.github.io/</loc><lastmod>2026-11-27</lastmod></url>\n"
        "  <url><loc>https://juicypasta.github.io/jetcalm/</loc></url>\n"
        "  <url><loc>https://juicypasta.github.io/latecup/</loc><lastmod>2026-11-24</lastmod></url>\n"
        "  <url><loc>https://juicypasta.github.io/latecup/nyc/chelsea/</loc><lastmod>2026-11-27</lastmod></url>\n</urlset>\n")
    files, changed, pages = mirror.mirror(src, out)
    assert (files, changed, pages) == (4, 2, 2)
    assert (out / "index.html").read_text().startswith('<link rel="canonical" href="https://latecup.app/">')
    assert "latecup-data/v1/" in (out / "config.js").read_text()
    assert (out / "icon.png").read_bytes() == b"\x89PNG\r\n"
    sm = (out / "sitemap.xml").read_text()
    assert "<loc>https://latecup.app/</loc><lastmod>2026-11-24</lastmod>" in sm
    assert "<loc>https://latecup.app/nyc/chelsea/</loc>" in sm and "jetcalm" not in sm and "juicypasta" not in sm
    assert "Sitemap: https://latecup.app/sitemap.xml" in (out / "robots.txt").read_text()
    assert (out / ".nojekyll").exists()


def test_nothing_is_written_when_the_pages_are_not_there(tmp_path):
    (tmp_path / "src").mkdir()
    try:
        mirror.mirror(tmp_path / "src", tmp_path / "out")
    except SystemExit as e:
        assert "nothing is written" in str(e)
    else:
        raise AssertionError("it wrote a site from nothing")
    assert not (tmp_path / "out").exists()


SOURCE_OLD = (
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    "  <url><loc>https://juicypasta.github.io/</loc><lastmod>2026-11-27</lastmod></url>\n"
    "  <url><loc>https://jetcalm.app/</loc><lastmod>2026-11-30</lastmod></url>\n"
    "  <url><loc>https://juicypasta.github.io/latecup/</loc><lastmod>2026-11-24</lastmod></url>\n"
    "  <url><loc>https://juicypasta.github.io/latecup/privacy.html</loc><lastmod>2026-11-25</lastmod></url>\n"
    "  <url><loc>https://juicypasta.github.io/latecup/nyc/chelsea/</loc><lastmod>2026-11-30</lastmod></url>\n"
    "  <url><loc>https://juicypasta.github.io/latecup-data/v1/manifest.json</loc></url>\n"
    "</urlset>\n")
SOURCE_NEW = SOURCE_OLD.replace("https://juicypasta.github.io/latecup/", "https://latecup.app/")


def test_the_sitemap_takes_a_latecup_entry_at_either_address():
    old, n_old = mirror.sitemap(SOURCE_OLD)
    new, n_new = mirror.sitemap(SOURCE_NEW)
    assert (new, n_new) == (old, n_old) == (old, 3)
    assert "<loc>https://latecup.app/privacy.html</loc><lastmod>2026-11-25</lastmod>" in new
    assert "juicypasta" not in new and "jetcalm" not in new
    # a page listed at both addresses (a source caught halfway) comes out once
    both = SOURCE_OLD.replace("</urlset>", SOURCE_NEW.split("<urlset", 1)[1].split(">", 1)[1])
    assert mirror.sitemap(both) == (old, 3)


def test_the_sitemap_is_never_empty_when_the_source_has_latecup_entries():
    for loc in ["https://juicypasta.github.io/latecup", "https://juicypasta.github.io/latecup/",
                "https://juicypasta.github.io/latecup/nyc/", "https://latecup.app", "https://latecup.app/",
                "https://latecup.app/chicago/"]:
        xml, n = mirror.sitemap(f"<urlset>\n  <url><loc>{loc}</loc></url>\n</urlset>\n")
        assert n == 1 and "<loc>https://latecup.app/" in xml, loc
    for other in ["https://latecup.app.example.com/", "https://latecup.application/",
                  "https://juicypasta.github.io/latecup-data/v1/", "https://example.com/latecup/"]:
        assert mirror.sitemap(f"<urlset>\n  <url><loc>{other}</loc></url>\n</urlset>\n")[1] == 0, other


def site(tmp_path, name, sitemap_xml, ownership=True):
    src = tmp_path / name
    (src / "latecup" / "nyc" / "chelsea").mkdir(parents=True)
    (src / "latecup" / "index.html").write_text('<link rel="canonical" href="https://juicypasta.github.io/latecup/">')
    (src / "latecup" / "nyc" / "chelsea" / "index.html").write_text(
        '<link rel="canonical" href="https://juicypasta.github.io/latecup/nyc/chelsea/">')
    (src / "sitemap.xml").write_text(sitemap_xml)
    if ownership:
        (src / mirror.OWNERSHIP).write_bytes(b"google-site-verification: google50d4be6eb4130c77.html")
    return src


def test_a_source_already_at_the_new_address_gives_the_same_site(tmp_path):
    before, after = tmp_path / "before", tmp_path / "after"
    assert mirror.mirror(site(tmp_path, "old", SOURCE_OLD), before)[2] == 3
    new_src = site(tmp_path, "new", SOURCE_NEW)
    for f in new_src.rglob("index.html"):
        f.write_text(mirror.rewrite(f.read_text()))
    assert mirror.mirror(new_src, after)[2] == 3
    files = sorted(str(p.relative_to(before)) for p in before.rglob("*") if p.is_file())
    assert files == sorted(str(p.relative_to(after)) for p in after.rglob("*") if p.is_file())
    for f in files:
        assert (before / f).read_bytes() == (after / f).read_bytes(), f


def test_the_ownership_file_is_copied_as_it_is(tmp_path):
    out = tmp_path / "out"
    src = site(tmp_path, "src", SOURCE_OLD)
    mirror.mirror(src, out)
    assert (out / mirror.OWNERSHIP).read_bytes() == (src / mirror.OWNERSHIP).read_bytes()
    out2 = tmp_path / "out2"
    mirror.mirror(site(tmp_path, "bare", SOURCE_OLD, ownership=False), out2)
    assert not (out2 / mirror.OWNERSHIP).exists()


def test_the_fingerprint_is_the_site_as_published(tmp_path):
    """The hourly run publishes only when this changes: any page, any name, nothing else."""
    a, b = tmp_path / "a", tmp_path / "b"
    mirror.mirror(site(tmp_path, "src", SOURCE_OLD), a)
    mirror.mirror(tmp_path / "src", b)
    assert mirror.fingerprint(a) == mirror.fingerprint(b), "the same source gives the same site, wherever it is built"
    assert len(mirror.fingerprint(a)) == 64
    page = b / "nyc" / "chelsea" / "index.html"
    was = page.read_text()
    page.write_text(was + "<p>Latecup is on the App Store.</p>")
    assert mirror.fingerprint(a) != mirror.fingerprint(b), "a page changed"
    page.write_text(was)
    assert mirror.fingerprint(a) == mirror.fingerprint(b)
    page.rename(b / "nyc" / "chelsea" / "old.html")
    assert mirror.fingerprint(a) != mirror.fingerprint(b), "a page moved"
    page.parent.joinpath("old.html").rename(page)
    (b / "nyc" / "new").mkdir()
    (b / "nyc" / "new" / "index.html").write_text("")
    assert mirror.fingerprint(a) != mirror.fingerprint(b), "a page added, even an empty one"


def test_the_fingerprint_from_the_command_line(tmp_path, capsys):
    out = tmp_path / "out"
    mirror.mirror(site(tmp_path, "src", SOURCE_OLD), out)
    mirror.main(["--fingerprint", str(out)])
    assert capsys.readouterr().out == mirror.fingerprint(out) + "\n"


def test_an_hourly_run_publishes_unless_the_site_is_the_one_published_last():
    """The record is the line the last deploy wrote: '<fingerprint> <unix time>'."""
    a, b, now = "a" * 64, "b" * 64, 1_765_000_000
    assert mirror.should_publish(a, None, now)[0], "no record"
    for broken in ["", "garbage", f"{a}", f"{a} yesterday", "\n"]:
        assert mirror.should_publish(a, broken, now)[0], broken
    assert mirror.should_publish(a, f"{a} {now - 3600}\n", now) == (False, "latecup.app has this site, published 1 h ago")
    assert mirror.should_publish(b, f"{a} {now - 3600}\n", now)[0], "the site changed"
    # A, then B (a bad page), then A again (the revert): the last site published is B, so A is published again
    published = None
    for site in [a, b, a]:
        yes, _ = mirror.should_publish(site, published, now)
        assert yes, site
        published = f"{site} {now}"
    assert not mirror.should_publish(a, published, now + 60)[0]
    # whatever the record says, an hourly run publishes again after 12 hours
    assert not mirror.should_publish(a, f"{a} {now - mirror.REPUBLISH_AFTER + 1}", now)[0]
    assert mirror.should_publish(a, f"{a} {now - mirror.REPUBLISH_AFTER}", now)[0]


def test_should_publish_from_the_command_line(tmp_path, capsys):
    out, record = tmp_path / "out", tmp_path / "published.txt"
    mirror.mirror(site(tmp_path, "src", SOURCE_OLD), out)
    mirror.main(["--should-publish", str(out), str(record)])
    assert capsys.readouterr().out == "publish=true\n", "no record file"
    record.write_text(f"{mirror.fingerprint(out)} {int(time.time())}\n")
    mirror.main(["--should-publish", str(out), str(record)])
    assert capsys.readouterr().out == "publish=false\n"
    (out / "index.html").write_text("changed")
    mirror.main(["--should-publish", str(out), str(record)])
    assert capsys.readouterr().out == "publish=true\n"
