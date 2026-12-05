const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const {
  extractRedirectUrlFromHtml,
  parseArticlesFromSearchHtml,
  parseCliArgs,
} = require('../scripts/search_wechat.js');

test('parses committed Sogou fixture without network access', () => {
  const fixture = fs.readFileSync(path.join(__dirname, 'fixtures/search-results.html'), 'utf8');
  const articles = parseArticlesFromSearchHtml(fixture, 10);
  assert.equal(articles.length, 1);
  assert.equal(articles[0].title, 'Codex 模型路由实战');
  assert.equal(articles[0].source, '智见 AI');
  assert.equal(articles[0].url, 'https://weixin.sogou.com/link?url=demo');
});

test('extracts both meta and assembled JavaScript redirect URLs', () => {
  assert.equal(
    extractRedirectUrlFromHtml('<meta http-equiv="refresh" content="0; url=https://mp.weixin.qq.com/s/a">'),
    'https://mp.weixin.qq.com/s/a',
  );
  assert.equal(
    extractRedirectUrlFromHtml("var url='';url += 'https://mp.weixin.';url += 'qq.com/s/b';window.location.replace(url)"),
    'https://mp.weixin.qq.com/s/b',
  );
});

test('parses CLI options deterministically', () => {
  assert.deepEqual(parseCliArgs(['Codex', '--num', '3', '--output', 'out.json', '--resolve-url']), {
    query: 'Codex',
    num: 3,
    output: 'out.json',
    resolveRealUrl: true,
  });
});

const {
  parseArticlesFromIweixinHtml,
  isBlockedResponse,
  buildSearchUrl,
} = require('../scripts/search_wechat.js');

test('parses the 2026-12 www.sogou.com/iweixin result page and dedupes repeated cards', () => {
  const fixture = fs.readFileSync(path.join(__dirname, 'fixtures/iweixin-results.html'), 'utf8');
  const articles = parseArticlesFromSearchHtml(fixture, 10);
  assert.equal(articles.length, 2);
  assert.equal(articles[0].title, '什么是WorkBuddy');
  assert.equal(articles[0].source, '小男孩儿技术分享');
  assert.equal(articles[0].date_description, '2026-11-27');
  assert.equal(articles[0].datetime, '2026-11-27 00:00:00');
  assert.equal(articles[0].summary, 'WorkBuddy 是腾讯出品的一款全场景 AI Agent 办公工作台。');
  assert.ok(articles[0].url.startsWith('https://mp.weixin.qq.com/s?src=11'));
  assert.equal(articles[1].summary, '');
  assert.equal(parseArticlesFromIweixinHtml(fixture, 1).length, 1);
});

test('flags captcha redirects and antispider pages as blocked, not as empty results', () => {
  assert.equal(isBlockedResponse(302, { location: 'https://www.sogou.com/captcha/?m=1' }, ''), true);
  assert.equal(isBlockedResponse(200, {}, '<link href="https://search.sogoucdn.com/anticaptcha/x.png">'), true);
  assert.equal(isBlockedResponse(200, {}, '<html><body>已经到底啦</body></html>'), false);
  assert.equal(
    buildSearchUrl('共智方舟'),
    'https://www.sogou.com/iweixin?tab=weixin_vertical&query=%E5%85%B1%E6%99%BA%E6%96%B9%E8%88%9F&s_from=input',
  );
});
