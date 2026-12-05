# latecup-site

What serves [latecup.app](https://latecup.app/), the web map of [Latecup](https://latecup.app/): coffee shops that are open late.

There is no site in here. The pages are written and built in [juicypasta.github.io](https://github.com/JuicyPasta/juicypasta.github.io) under `latecup/`, and `mirror.py` copies them to the root of latecup.app, changing the address in their canonical links and nothing else. The workflow runs every hour at :25 UTC and publishes when the site differs from the one it published last, and at least every 12 hours (`mirror.py --should-publish`), so a change there, the App Store switch on the day Latecup goes on sale included, is on latecup.app within the hour. A deploy that fails is tried again a minute later, then by one or two follow-up runs it starts itself, then by the next hour's run. Since 2026-11-30 the pages and the sitemap there name latecup.app themselves, so there is usually nothing to rewrite; a sitemap entry is taken at either address. It also copies that repo's Google site-ownership file (`google50d4be6eb4130c77.html`) to the root. To change a page, change it there.

The data behind the map is in [latecup-data](https://github.com/JuicyPasta/latecup-data). If a café's hours are wrong, that repo's CONTRIBUTING.md is the place.

```sh
python mirror.py ../juicypasta.github.io out    # the site, as it would be published
python mirror.py --fingerprint out               # what the workflow compares with the last site it published
python mirror.py --should-publish out published.txt   # publish=true|false, as an hourly run decides
python -m pytest -q test_mirror.py
```
