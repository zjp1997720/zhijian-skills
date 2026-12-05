// 浏览器兜底：脚本被搜狗验证码拦下时，用浏览器工具打开
//   https://www.sogou.com/iweixin?tab=weixin_vertical&query=<关键词>&s_from=input
// 页面加载完成后，把下面整段作为表达式在页面里执行（如 javascript_exec），返回与脚本相同字段的 JSON。
// 浏览器里若也出现验证码，停下交给用户本人处理，不要尝试自动通过。
(() => {
  const pick = (root, id) => [...root.querySelectorAll('a')].find((a) => (a.getAttribute('data-log') || '').includes(`"linkid":"${id}"`));
  const seen = new Set();
  const articles = [];
  for (const el of document.querySelectorAll('article')) {
    const t = pick(el, 'title');
    if (!t) continue;
    const title = t.innerText.trim();
    const url = t.href.replace(/^http:\/\/mp\.weixin/, 'https://mp.weixin');
    const meta = pick(el, 'metainfo');
    const spans = meta ? [...meta.querySelectorAll('span')].map((s) => s.innerText.trim()).filter(Boolean) : [];
    const source = spans[0] || '';
    const key = `${title}|${source}`;
    if (seen.has(url) || seen.has(key)) continue;
    seen.add(url);
    seen.add(key);
    const summaryEl = pick(el, 'summary');
    articles.push({
      title,
      url,
      summary: summaryEl ? summaryEl.innerText.replace(/\s+/g, ' ').trim() : '',
      date_description: spans[1] || '',
      source,
    });
  }
  const blocked = /captcha|antispider/i.test(location.href);
  return { query: new URL(location.href).searchParams.get('query'), blocked, total: articles.length, articles };
})()
