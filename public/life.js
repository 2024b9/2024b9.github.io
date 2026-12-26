'use strict';
const $ = selector => document.querySelector(selector);
const main = $('main');
const dialog = $('dialog');
const input = $('#query');
const hits = $('#hits');
const batch = 20;
const escapeHTML = value => String(value ?? '').replace(/[&<>"']/g, c => ({
  '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
})[c]);
const page = document.body.dataset.page;
const offline = location.protocol === 'file:';
const root = new URL(document.body.dataset.root, location.href);
const pageURL = path => new URL(path + (offline ? 'index.html' : ''), root);
const notesURL = pageURL('notes/');
const searchURL = pageURL('search/');
const linkFor = note => {
  const url = pageURL(note.local ? 'notes/local/' : 'notes/' + encodeURIComponent(note.id) + '/');
  if (note.local) url.searchParams.set('id', note.id);
  return url.href;
};

// Directory links work on static hosts. Local files need an explicit filename.
if (offline) {
  for (const link of document.querySelectorAll('a[href$="/"]')) {
    if (link.protocol === 'file:') link.href += 'index.html';
  }
} else if (location.pathname.endsWith('/index.html')) {
  history.replaceState(history.state, '', location.pathname.slice(0, -10) + location.search + location.hash);
}

// ISO dates represent calendar days, independent of the reader’s time zone.
function dateFormatter(options) {
  const formatter = new Intl.DateTimeFormat('en-US', {timeZone:'UTC', ...options});
  return date => formatter.format(new Date(date));
}
const monthName = dateFormatter({month:'long', year:'numeric'});
const dayName = dateFormatter({month:'short', day:'numeric'});
const weekday = dateFormatter({weekday:'short'});
const dateName = dateFormatter({month:'long', day:'numeric', year:'numeric'});

// Keep earlier local notes readable without modifying the browser's stored data.
function localNotes() {
  try {
    const data = JSON.parse(localStorage.getItem('life:entries') || '[]');
    if (!Array.isArray(data)) return [];
    return data.filter(note => note?.local && /^local-\d+$/.test(note.id) &&
      typeof note.body === 'string' && typeof note.date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(note.date) &&
      Number.isFinite(Date.parse(note.date))
    ).map(note => ({...note, photo: /^data:image\/(jpeg|png|webp|gif|avif);base64,/.test(note.photo) ? note.photo : ''}));
  } catch { return []; }
}

const notes = [
  ...localNotes(),
  ...POSTS
].sort((a,b) => (b.date + (b.time || '')).localeCompare(a.date + (a.time || '')));

function preview(note) {
  const {date, title, body, photo} = note;
  return `<li><a class="row" href="${linkFor(note)}">
    <time datetime="${date}" aria-label="${dateName(date)}"><b>${dayName(date)}</b> ${weekday(date)}</time>
    <div class="excerpt" lang="${note.local ? '' : 'zh-CN'}">
      ${title ? `<h3>${escapeHTML(title)}</h3>` : ''}
      <p>${escapeHTML(note.summary || body.split('\n')[0])}</p>
    </div>
    ${photo ? `<img class="thumb" src="${escapeHTML(new URL(photo, root).href)}" loading="lazy" alt="">` : ''}
  </a></li>`;
}

function journal() {
  const limit = history.state?.limit || batch;
  const groups = new Map();
  for (const note of notes.slice(0, limit)) {
    const month = monthName(note.date);
    if (!groups.has(month)) groups.set(month, []);
    groups.get(month).push(note);
  }
  return '<h1 class="sr">Notes</h1>' + [...groups].map(([month, group]) =>
    `<section class="month"><h2>${month}</h2><ul>${group.map(preview).join('')}</ul></section>`
  ).join('') + (limit < notes.length ? '<button class="more" data-action="more">Load more notes</button>' : '');
}

function localDetail(note) {
  const back = `<a class="back" href="${notesURL.href}">${icon('arrow-left')} Back to notes</a>`;
  if (!note) return back + '<p>Note not found.</p>';
  const title = note.title || dateName(note.date);
  const meta = [
    note.title && dateName(note.date), note.time, note.place, note.local && 'Local note'
  ].filter(Boolean).map(escapeHTML).join(' · ');
  return `<article class="detail">${back}
    <h1>${escapeHTML(title)}</h1>
    ${meta ? `<div class="meta">${meta}</div>` : ''}
    <div class="prose">${note.body.split(/\n\n+/).map((text, i) => `
      <p>${escapeHTML(text)}</p>
      ${i === 0 && note.photo ? `<img src="${escapeHTML(note.photo)}" alt="${escapeHTML(note.alt || title)}">` : ''}`
    ).join('')}</div>
  </article>`;
}

if (page === 'journal' || page === 'search') {
  main.innerHTML = journal();
} else if (page === 'local') {
  const id = new URLSearchParams(location.search).get('id');
  const note = notes.find(n => n.local && n.id === id);
  main.innerHTML = localDetail(note);
  document.title = (note ? note.title || dateName(note.date) : 'Note not found') + ' · 2024b9';
}

main.addEventListener('click', event => {
  const back = event.target.closest('.back');
  if (back && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey &&
      history.length > 1 && document.referrer === notesURL.href) {
    event.preventDefault();
    history.back();
  }
  if (event.target.closest('[data-action="more"]')) {
    const count = main.querySelectorAll('.row').length;
    history.replaceState({...history.state, limit:count + batch}, '', location.href);
    const y = window.scrollY;
    main.innerHTML = journal();
    main.querySelectorAll('.row')[count]?.focus({preventScroll:true});
    window.scrollTo(0,y);
  }
});

// Match a day as a whole so that "Dec 25" never matches the year 2025 alone.
function dateSuffix(query) {
  const parts = query.match(/^([a-z]+)\s+(\d{1,2})(?:,?\s+(\d{4}))?$/);
  if (!parts) return '';
  const [, name, day, year = ''] = parts;
  const months = 'january february march april may june july august september october november december'.split(' ');
  const month = months.findIndex(m => name === m || name === m.slice(0, 3)) + 1;
  return month ? [year, String(month).padStart(2, '0'), day.padStart(2, '0')].join('-') : '';
}

function search() {
  const query = input.value.trim().toLowerCase();
  const suffix = dateSuffix(query);
  const words = query.split(/\s+/);
  const results = query ? notes.filter(note => {
    const content = [note.title, note.summary, note.body, note.place, note.tag].join(' ').toLowerCase();
    if (suffix) return note.date.endsWith(suffix) || content.includes(query);
    const text = [content, note.date, dateName(note.date)].join(' ').toLowerCase();
    return words.every(word => text.includes(word));
  }) : notes.slice(0,5);
  $('#summary').textContent = !query ? 'Recent notes'
    : results.length === 0 ? 'No matching notes. Try another keyword.'
    : results.length === 1 ? '1 note found' : `${results.length} notes found`;
  hits.innerHTML = results.map(note => `<a href="${linkFor(note)}">
    ${icon(note.photo ? 'image' : 'note')}
    <span>${escapeHTML(note.title || note.body.split('\n')[0])}</span>
    <time>${note.date}</time>
  </a>`).join('');
  hits.scrollTop = 0;
}

const pageTitle = document.title;

function showSearch(query) {
  input.value = query;
  search();
  document.title = 'Search · 2024b9';
  if (!dialog.open) dialog.showModal();
  input.focus();
}

function openSearch() {
  if (!offline) history.pushState({overlay:true}, '', searchURL);
  showSearch('');
}

function syncSearch() {
  if (location.pathname === searchURL.pathname) {
    showSearch(new URLSearchParams(location.search).get('q') || '');
  } else {
    if (dialog.open) dialog.close();
    document.title = pageTitle;
  }
}

function closeSearch() {
  if (history.state?.overlay && history.length > 1) {
    history.back();
  } else if (page === 'search') {
    location.replace(notesURL);
  } else {
    dialog.close();
    document.title = pageTitle;
  }
}

$('[data-action="search"]').addEventListener('click', openSearch);
$('dialog button').addEventListener('click', closeSearch);
dialog.addEventListener('cancel', event => {
  event.preventDefault();
  closeSearch();
});
input.addEventListener('input', () => {
  search();
  if (offline) return;
  const url = new URL(searchURL);
  if (input.value) url.searchParams.set('q', input.value);
  // Update the current history entry instead of adding one per keystroke.
  history.replaceState(history.state, '', url);
});
window.addEventListener('popstate', syncSearch);
window.addEventListener('pageshow', syncSearch);
dialog.addEventListener('click', event => {
  if (event.target !== dialog) return;
  const {top, bottom, left, right} = dialog.getBoundingClientRect();
  if (event.clientY < top || event.clientY > bottom || event.clientX < left || event.clientX > right) closeSearch();
});
document.addEventListener('keydown', event => {
  if (event.isComposing || event.altKey || event.metaKey || event.ctrlKey) return;
  if (!dialog.open && event.key === '/') {
    event.preventDefault();
    openSearch();
  } else if (dialog.open && event.key === 'Escape') {
    event.preventDefault();
    closeSearch();
  } else if (dialog.open && event.key === 'Enter' && event.target === input) {
    event.preventDefault();
    hits.querySelector('a')?.click();
  } else if (dialog.open && ['ArrowDown','ArrowUp'].includes(event.key)) {
    event.preventDefault();
    const links = [input, ...hits.querySelectorAll('a')];
    const next = links.indexOf(event.target) + (event.key === 'ArrowDown' ? 1 : -1);
    links[(next + links.length) % links.length].focus();
  }
});

for (const el of document.querySelectorAll('[data-icon]')) el.innerHTML = icon(el.dataset.icon);
$('#count').textContent = notes.length;
