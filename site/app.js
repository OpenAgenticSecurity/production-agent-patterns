const english = {
  quickstart: 'Quickstart', splitPage: 'How this differs from agentic-sdlc →',
  pillars: 'Pillars', catalog: 'Pattern search',
  lead: 'An unknown result is not success.',
  deck: 'The model proposes. Deterministic code decides, and executes.',
  aside: 'The model call is a small part of the runtime. The rest is state, scheduling, sandboxes, authority, and budget.',
  trace: 'One write', traceIntro: 'Refuse what is out of scope. Keep a lost receipt unknown. Confirm it with a separate read. The same request does not write a second row.',
  scope: 'Out of scope', lost: 'Receipt lost', read: 'A separate read', repeat: 'Same request',
  guide: 'Run the example and apply it →',
  illustration: 'This illustrates PAT-10-01 and PAT-06-04. It is not a probe. It drops the reply after the write and does not record an intent first.',
  copy: 'Copy',
  breaks: 'Where it breaks',
  pillarIntro: 'A demo often gets through these. Production stops here.',
  p01n: 'Runtime', p01f: 'An empty response, a buffered stream, or a protocol change stops the loop',
  p02n: 'Context', p02f: 'Untrusted text and policy share one prompt',
  p03n: 'Queue', p03f: 'Idle work fills the database, and a blocking call stalls the loop',
  p04n: 'Orchestration', p04f: 'A group chat amplifies one mistake, and approval becomes a rubber stamp',
  p05n: 'Durable execution', p05f: 'The plan lives in memory and dies on disconnect',
  p06n: 'Retry', p06f: 'Writing again after an unknown result writes twice',
  p07n: 'Consistency', p07f: 'A lock held across a remote call, then a stale worker overwrites the new owner',
  p08n: 'Sandbox', p08f: 'A wrapper per engine, and the isolation still lets a command read a secret',
  p09n: 'Tools', p09f: 'Too many endpoints, and one error traps the agent in place',
  p10n: 'Authority', p10f: 'The model holds authority, and untrusted content steers it',
  p11n: 'Observation', p11f: 'Fan-out multiplies cost, and a broken number is shown as zero',
  p12n: 'Evaluation', p12f: 'One metric gets gamed, and a learned rule widens authority',
  full: 'Start from a defect →',
  catalogIntro: 'Search by failure, ID, or keyword. Defects and patterns both appear.',
  search: 'Search', level: 'Level', all: 'All levels', more: 'Show more',
  position: 'Evidence limits',
  evidence: 'Entries are candidates, with no independent replications recorded. Three of the 73 checks ship executable probes. Uncited numbers come from one system.',
};
const chinese = Object.fromEntries([...document.querySelectorAll('[data-text]')]
  .map((node) => [node.dataset.text, node.textContent]));
const get = (id) => document.getElementById(id);
const query = get('query');
const level = get('level');
const list = get('results');
const status = get('results-status');
const more = get('more');
const requestedLanguage = new URLSearchParams(location.search).get('lang');
let language = ['en', 'zh'].includes(requestedLanguage) ? requestedLanguage : readLanguage() || 'zh';
let catalog;
let failed = false;
let visibleCount = 12;

function pageSuffix() {
  return language === 'en' ? '.html' : '.zh.html';
}

function renderCatalog() {
  list.replaceChildren();
  more.hidden = true;
  if (!catalog) {
    status.textContent = failed
      ? (language === 'en' ? 'Catalog unavailable. Open the full catalog above.' : '暂时无法加载搜索目录，请打开上方完整目录。')
      : (language === 'en' ? 'Loading patterns…' : '正在加载模式…');
    return;
  }
  const terms = query.value.toLocaleLowerCase().trim().split(/\s+/).filter(Boolean);
  const matches = catalog.entries.filter((entry) => (!level.value || entry.levels.includes(level.value)) &&
    terms.every((term) => entry.search.includes(term)));
  status.textContent = language === 'en' ? `${matches.length} matches` : `找到 ${matches.length} 条`;
  more.hidden = matches.length <= visibleCount;
  for (const entry of matches.slice(0, visibleCount)) {
    const row = document.createElement('li');
    const link = document.createElement('a');
    const detail = document.createElement('small');
    const kind = language === 'en'
      ? (entry.kind === 'defect' ? 'Defect' : 'Pattern')
      : (entry.kind === 'defect' ? '缺陷' : '模式');
    link.href = entry.href(language);
    link.textContent = `${entry.id} · ${language === 'en' ? entry.title : entry.title_zh}`;
    detail.textContent = [kind, entry.level, entry.meta].filter(Boolean).join(' · ');
    row.append(link, detail);
    list.append(row);
  }
}

function renderPillars() {
  const suffix = pageSuffix();
  for (const link of document.querySelectorAll('.pillar-link')) link.href = './' + link.dataset.file + suffix;
  const counts = get('level-counts');
  if (!catalog) {
    counts.textContent = '';
    return;
  }
  const tally = { L1: 0, L2: 0, L3: 0 };
  for (const entry of catalog.entries) {
    if (entry.kind === 'pattern' && tally[entry.level] !== undefined) tally[entry.level] += 1;
  }
  const body = ['L1', 'L2', 'L3'].map((name) => `${name} ${tally[name]}`).join(' · ');
  counts.textContent = language === 'en' ? `Assigned so far: ${body}` : `目前分配：${body}`;
}

function renderLanguage() {
  const en = language === 'en';
  document.documentElement.lang = en ? 'en' : 'zh-CN';
  document.title = en ? 'An unknown result is not success' : '未知结果不是成功';
  for (const node of document.querySelectorAll('[data-text]')) node.textContent = (en ? english : chinese)[node.dataset.text];
  get('language').textContent = en ? '中文' : 'English';
  get('language').lang = en ? 'zh-CN' : 'en';
  get('copy-status').textContent = '';
  const suffix = pageSuffix();
  const splitHref = './docs/companions' + suffix;
  get('site-nav').setAttribute('aria-label', en ? 'Site navigation' : '站点导航');
  get('quickstart-nav').href = './docs/quickstart' + suffix;
  get('split-page').href = splitHref;
  get('guide').href = './docs/quickstart' + suffix;
  get('full-catalog').href = './docs/catalog' + suffix;
  get('pillar-catalog').href = './docs/catalog' + suffix;
  renderPillars();
  renderCatalog();
}

get('language').addEventListener('click', () => {
  language = language === 'en' ? 'zh' : 'en';
  const url = new URL(location.href);
  url.searchParams.set('lang', language);
  history.replaceState(null, '', url);
  rememberLanguage(language);
  renderLanguage();
});
get('copy').addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText('python3 examples/ticket_workflow.py');
    get('copy-status').textContent = language === 'en' ? 'Copied.' : '已复制。';
  } catch {
    get('copy-status').textContent = language === 'en' ? 'Select and copy the command above.' : '可直接选中上方命令复制。';
  }
});
for (const control of [query, level]) control.addEventListener('input', () => { visibleCount = 12; renderCatalog(); });
more.addEventListener('click', () => { visibleCount += 12; renderCatalog(); });

renderLanguage();
fetch('./catalog.json').then((response) => {
  if (!response.ok) throw new Error('Catalog unavailable');
  return response.json();
}).then((data) => {
  const pillars = new Map(data.pillars.map((item) => [item.id, item]));
  const defects = new Map(data.defects.map((item) => [item.id, item]));
  const patterns = new Map(data.patterns.map((item) => [item.id, item]));
  const href = (pillar, id, lang) => './' + (lang === 'en' ? pillar.path : pillar.path_zh).replace(/\.md$/, '.html') + '#' + id;
  const defectEntries = data.defects.map((item) => {
    const pillar = pillars.get(item.pillar);
    const titles = item.fixed_by.flatMap((id) => [id, patterns.get(id)?.title, patterns.get(id)?.title_zh]);
    return {
      kind: 'defect', id: item.id, title: item.title, title_zh: item.title_zh, level: '',
      levels: item.fixed_by.map((id) => patterns.get(id)?.level).filter(Boolean),
      meta: item.fixed_by.join(' '),
      href: (lang) => href(pillar, item.id, lang),
      search: [item.id, item.title, item.title_zh, ...titles].join(' ').toLocaleLowerCase(),
    };
  });
  const patternEntries = data.patterns.map((item) => {
    const pillar = pillars.get(item.pillar);
    const titles = item.fixes.flatMap((id) => [id, defects.get(id)?.title, defects.get(id)?.title_zh]);
    return {
      kind: 'pattern', id: item.id, title: item.title, title_zh: item.title_zh, level: item.level,
      levels: [item.level], meta: item.checks.join(' '),
      href: (lang) => href(pillar, item.id, lang),
      search: [item.id, item.title, item.title_zh, ...item.checks, ...titles].join(' ').toLocaleLowerCase(),
    };
  });
  catalog = { pillars: data.pillars, entries: [...defectEntries, ...patternEntries] };
}).catch(() => { failed = true; }).finally(renderLanguage);
