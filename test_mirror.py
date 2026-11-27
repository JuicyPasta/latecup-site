"""mirror.py: the pages' address is rewritten, the feed's is not, and the sitemap is Latecup's alone."""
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
