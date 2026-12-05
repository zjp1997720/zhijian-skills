# wechat-article-search Changelog

## Unreleased

- Fix searches that always returned 0 results: Sogou moved WeChat article search from `weixin.sogou.com/weixin?type=2` (now an empty 200 page) to `www.sogou.com/iweixin`. The script now queries the new endpoint, parses its `<article>` result cards (title, summary, account, date via `data-log` link ids), dedupes repeated cards, and returns direct `mp.weixin.qq.com` links. The legacy `ul.news-list` parser is kept as a fallback.
- Report captcha / anti-spider pages explicitly with exit code 2 and a browser fallback URL instead of reporting them as zero results; the Skill never tries to bypass them.
- Add `scripts/extract_in_browser.js` (run in a browser on the result page) and `--html <file>` for offline parsing of a saved result page.

## 1.0.2 — 2026-07-17

- Publish and install exclusively through `zjp1997720/zhijian-skills`.

## 1.0.1 — 2026-07-17

- Add a brand-aligned light README hero and clearer bilingual discovery guidance.
- Correct the documented standalone mirror layout without changing search behavior.

## 1.0.0 — 2026-07-16

- Establish the first independently versioned governance baseline.
- Preserve the active local Node package and lockfile.
