const { evidence, verification, overview, conclusion, scope } = window.researchData;
const byId = (id) => document.getElementById(id);
const missing = '찾지 못함';
const papers = evidence.map((paper, index) => ({ ...paper, number: index + 1 }));
const papersByDoi = new Map(papers.map((paper) => [paper.doi, paper]));
const verificationByDoi = new Map(verification.papers.map((check) => [check.doi, check]));

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function link(text, url) {
  const anchor = element('a', text);
  anchor.href = url;
  anchor.target = '_blank';
  anchor.rel = 'noopener noreferrer';
  return anchor;
}

function doiLink(paper, text) {
  return link(text, `https://doi.org/${paper.doi}`);
}

const decisionFilter = byId('decision-filter');
const contextFilter = byId('context-filter');
const textFilter = byId('paper-filter');
const evidenceRows = byId('evidence-rows');
let selectedClaim = null;

function contextLabel(context) {
  return context === '초록에 없음' ? '언어 맥락 미확인' : context || missing;
}

for (const context of new Set(papers.map((paper) => paper.writing_context))) {
  contextFilter.add(new Option(contextLabel(context), context));
}

function paperRow(paper) {
  const row = element('tr');
  row.dataset.paper = paper.number;
  row.setAttribute('role', 'row');

  const study = row.insertCell();
  const title = element('strong', '', 'paper-title');
  title.append(paper.doi && paper.doi !== missing ? doiLink(paper, paper.title) : paper.title);
  study.append(element('span', `논문 ${paper.number} · ${paper.decision}`, 'paper-number'),
    title,
    element('p', `${paper.year || missing} · ${paper.publication_language || missing}`, 'meta'));

  const context = row.insertCell();
  context.append(element('span', '글쓰기 맥락 · ', 'row-label'),
    element('span', contextLabel(paper.writing_context)),
    element('p', paper.review_status || missing, 'meta'));

  const results = row.insertCell();
  results.append(element('span', '주요 결과', 'row-label'));
  if (paper.results?.length) {
    const findings = element('ul');
    for (const result of paper.results) {
      const finding = element('li', `${result.measure} · ${result.finding}`);
      if (result.abstract_quotes?.length) {
        const quotes = element('div', '', 'abstract-quotes');
        quotes.append(element('p', '초록의 근거 문장', 'abstract-quotes-label'));
        for (const quote of result.abstract_quotes) {
          quotes.append(element('blockquote', `“${quote}”`));
        }
        finding.append(quotes);
      }
      findings.append(finding);
    }
    results.append(findings);
  } else {
    results.append(element('p', paper.decision_reason || missing));
  }

  const details = element('details');
  details.append(element('summary', '연구 방법과 한계'));
  const fields = [
    ['표본', paper.participants], ['연구설계', paper.method], ['피드백', paper.feedback_type],
    ['비교 조건', paper.comparison], ['한계', paper.limitations], ['선정 사유', paper.decision_reason],
  ];
  for (const [label, value] of fields) details.append(element('p', `${label} · ${value || missing}`));
  results.append(details);

  const sources = row.insertCell();
  if (paper.doi && paper.doi !== missing) {
    const doi = doiLink(paper, `DOI ${paper.doi}`);
    doi.className = 'doi-link';
    sources.append(doi);
  } else {
    sources.append(element('p', `DOI · ${missing}`, 'meta'));
  }
  if (paper.eric_id && paper.eric_id !== missing) {
    sources.append(link(`ERIC ${paper.eric_id}`, `https://eric.ed.gov/?id=${paper.eric_id}`));
  } else {
    sources.append(element('p', `ERIC · ${missing}`, 'meta'));
  }
  if (paper.public_url?.startsWith('https://')) {
    sources.append(link(paper.review_status === missing ? '공개 서지 페이지' : '근거표 공개 자료', paper.public_url));
  }

  const check = verificationByDoi.get(paper.doi);
  if (check) {
    sources.append(element('p', `근거 대조 ${check.status} · ${check.access === '사람이 확인' ? 'DOI 직접 확인 필요' : 'DOI 자동 확인'}`, 'meta'));
    if (check.access === '사람이 확인') {
      for (const url of check.abstract_urls.filter((url) => url.startsWith('https://'))) {
        sources.append(link('초록 대조 주소', url));
        sources.append(document.createElement('br'));
      }
    }
  }
  for (const cell of row.cells) cell.setAttribute('role', 'cell');
  return row;
}

function renderEvidence() {
  const query = textFilter.value.trim().toLowerCase();
  const visible = papers.filter((paper) => {
    if (selectedClaim) return selectedClaim.dois.includes(paper.doi);
    return (!decisionFilter.value || paper.decision === decisionFilter.value)
      && (!contextFilter.value || paper.writing_context === contextFilter.value)
      && [paper.title, paper.doi, paper.eric_id].some((value) => value?.toLowerCase().includes(query));
  });
  evidenceRows.replaceChildren(...visible.map(paperRow));
  byId('evidence-status').textContent = visible.length ? `${visible.length}편 표시` : '조건에 맞는 논문이 없습니다.';
  byId('citation-filter').hidden = !selectedClaim;
  const filters = [decisionFilter, contextFilter, textFilter];
  for (const filter of filters) filter.disabled = Boolean(selectedClaim);
  if (selectedClaim) byId('citation-label').textContent = `‘${selectedClaim.title}’의 근거 논문`;
}

decisionFilter.addEventListener('change', renderEvidence);
contextFilter.addEventListener('change', renderEvidence);
textFilter.addEventListener('input', renderEvidence);
byId('clear-citation').addEventListener('click', () => {
  selectedClaim = null;
  renderEvidence();
  decisionFilter.focus();
});

function citationText(papers) {
  return `근거 논문 ${papers.map((paper) => `${paper.number}번`).join(', ')}`;
}

function citationButton(claim, label, className) {
  const button = element('button', label, className);
  button.type = 'button';
  button.addEventListener('click', () => {
    selectedClaim = claim;
    renderEvidence();
    byId('evidence-heading').focus();
  });
  return button;
}

for (const claim of overview) {
  const item = element('div', '', 'overview-item');
  const cited = claim.dois.map((doi) => papersByDoi.get(doi));
  item.append(element('p', claim.body),
    citationButton(claim, `${citationText(cited)} · 초록만 확인`, 'citation-button'));
  byId('overview').append(item);
}

function claimCard(claim) {
  const cited = claim.dois.map((doi) => papersByDoi.get(doi));
  const disclosure = element('details', '', 'claim');
  const summary = element('summary');
  const confidence = cited.every((paper) => paper.review_status === '초록만 확인')
    ? '제한적 · 공개 초록에 근거'
    : '근거 논문의 확인 범위 참고';
  summary.append(element('strong', claim.title), element('span', claim.body, 'claim-body'),
    element('span', `근거의 확실성 ${confidence}`, 'meta confidence'),
    element('span', `${citationText(cited)} · 펼쳐 보기`, 'meta'));

  const citations = element('div', '', 'claim-evidence');
  const list = element('ul');
  for (const paper of cited) {
    const item = element('li');
    item.append(element('strong', `${paper.number}번 `),
      doiLink(paper, paper.title),
      element('p', `DOI ${paper.doi}${paper.eric_id === missing ? '' : ` · ERIC ${paper.eric_id}`}`, 'meta'));
    list.append(item);
  }
  if (claim.review) citations.append(element('p', claim.review, 'meta'));
  citations.append(list, citationButton(claim, '근거표에서 이 논문만 보기', 'minor-button'));
  disclosure.append(summary, citations);
  return disclosure;
}

renderEvidence();
const claims = byId('claims');
claims.replaceChildren();
for (const [heading, entries] of Object.entries(conclusion)) {
  const review = heading === '의견이 갈린 지점과 판정';
  const section = element(review ? 'details' : 'section');
  if (heading !== '요약') section.append(element(review ? 'summary' : 'h3', heading));
  section.append(...entries.map(claimCard));
  claims.append(section);
}
const scopeDetails = element('details', '', 'scope');
scopeDetails.append(element('summary', '확인 범위와 열린 쟁점'),
  ...scope.split('\n\n').map((paragraph) => element('p', paragraph, 'meta')));
claims.append(scopeDetails);
const includedCount = papers.filter((paper) => paper.decision === '포함').length;
byId('research-counts').textContent = `· 후보 ${papers.length}편 · 포함 ${includedCount}편`;

const searchDialog = byId('search-dialog');
const mobileLayout = matchMedia('(width < 744px)');
const searchForms = [...document.querySelectorAll('[data-eric-form]')];
const searchViews = [...document.querySelectorAll('[data-eric-results]')];
let searching = false;

document.querySelector('.search-entry').addEventListener('click', () => searchDialog.showModal());
mobileLayout.addEventListener('change', ({ matches }) => {
  if (!matches && searchDialog.open) {
    searchDialog.close();
    searchForms[0].querySelector('input').focus();
  }
});

function updateSearchButtons() {
  for (const form of searchForms) {
    form.querySelector('button').disabled = searching || !form.querySelector('input').value.trim();
  }
}

function ericSearchQuery(keyword) {
  // Quote each word separately so ERIC treats the input as literal search terms.
  return keyword.split(/\s+/u)
    .map((word) => `"${word.replace(/[\\"]/g, '\\$&')}"`)
    .join(' AND ');
}

const titleEntityDecoder = document.createElement('textarea');

function decodeEricTitle(title) {
  // Give the HTML parser only entity references. Titles are rendered as text.
  return title.replace(/&(?:#[0-9]+|#x[\da-f]+|[a-z][\da-z]*);/gi, (entity) => {
    titleEntityDecoder.innerHTML = entity;
    return titleEntityDecoder.value;
  });
}

function showSearch(message, records = [], failed = false) {
  for (const view of searchViews) {
    const status = view.querySelector('[role="status"]');
    status.textContent = message;
    status.toggleAttribute('data-error', failed);
    view.querySelector('ul')?.remove();
    if (!records.length) continue;

    const list = element('ul', '', 'search-list');
    for (const record of records) {
      const item = element('li');
      const id = /^E[JD]\d+$/.test(record.id) ? record.id : null;
      const title = typeof record.title === 'string' ? decodeEricTitle(record.title) : '';
      item.append(element('strong', title || '제목 정보 없음'),
        element('p', `${record.publicationdateyear || '연도 정보 없음'}${id ? ` · ${id}` : ''}`, 'meta'));
      if (id) item.append(link('ERIC 공개 초록', `https://eric.ed.gov/?id=${id}`));
      list.append(item);
    }
    view.append(list);
  }
}

async function searchEric(event) {
  event.preventDefault();
  const keyword = event.currentTarget.querySelector('input').value.trim();
  if (!keyword || searching) return;
  searching = true;
  updateSearchButtons();
  showSearch('ERIC에서 검색 중입니다…');
  const url = new URL('https://api.ies.ed.gov/eric/');
  url.search = new URLSearchParams({ search: ericSearchQuery(keyword), format: 'json', rows: '20' });
  try {
    const response = await fetch(url, {
      credentials: 'omit', cache: 'no-store', referrerPolicy: 'no-referrer',
      signal: AbortSignal.timeout(12000),
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const { response: result } = await response.json();
    if (!Array.isArray(result?.docs) || !Number.isInteger(result.numFound)) throw new Error('Invalid ERIC response');
    if (!result.docs.length) {
      showSearch('검색 결과가 없습니다. 다른 검색어를 입력해 보세요.');
    } else {
      showSearch(`ERIC 검색 후보 ${result.numFound.toLocaleString('ko-KR')}건 중 ${result.docs.length}건 표시 · 선정 기준 검토 전`, result.docs);
    }
  } catch {
    showSearch('ERIC 검색 결과를 불러오지 못했습니다. 잠시 후 다시 검색해 주세요.', [], true);
  } finally {
    searching = false;
    updateSearchButtons();
  }
}

for (const view of searchViews) {
  const status = element('p', '', 'search-status');
  status.setAttribute('role', 'status');
  view.append(status);
}
for (const form of searchForms) {
  form.addEventListener('submit', searchEric);
  form.querySelector('input').addEventListener('input', (event) => {
    for (const other of searchForms) {
      if (form !== other) other.querySelector('input').value = event.target.value;
    }
    updateSearchButtons();
  });
}
updateSearchButtons();
