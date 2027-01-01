'use strict';
// The guide format is deliberately small. Never insert Markdown or source
// metadata as HTML, resolve arbitrary paths, or fetch a citation on page load.
const $ = id => document.getElementById(id);
const make = (tag, text = '') => Object.assign(document.createElement(tag), {textContent:text});
const link = (text, href) => Object.assign(make('a', text), {href});
const slug = text => text.toLowerCase().replace(/[^\p{L}\p{N}\p{M} _-]/gu, '').replaceAll(' ', '-');
const fold = text => text.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase();
const route = (file, id) => '#' + file.slice(0,-3) + (id ? '/' + id : '');
// Markdown links often escape parentheses in archive filenames. Normalize
// only those two characters, keeping path separators and query data intact.
const sourceKey = href => href.replaceAll('%28','(').replaceAll('%29',')');
const pages = new Map(), sources = new Map(), gutenberg = new Map();
const article = $('reading'), query = $('find');
let objectURL;

function citation(parent, label, href) {
  const [file, id] = href.split('#');
  const anchor = make('a');
  inline(anchor,label);
  if (pages.has(file)) {
    anchor.href=route(file,id);
    parent.append(anchor);
    return;
  }
  let url;
  try { url = new URL(href) } catch {}
  if (!url || url.protocol !== 'https:' || url.username || url.password) {
    parent.append(label);
    return;
  }
  parent.append(Object.assign(anchor, {href:url.href,target:'_blank', rel:'noopener noreferrer'}));
  const pg = file.match(/^https:\/\/www\.gutenberg\.org\/(?:ebooks|cache\/epub|files)\/(\d+)(?:\/|$)/);
  const book = sources.get(sourceKey(file)) || (pg && gutenberg.get(pg[1]));
  if (book) {
    const params = new URLSearchParams({book:book.id});
    // PDF counters cannot be transferred between different digital copies.
    if (book.format === 'pdf' && sourceKey(book.url) === sourceKey(file) && /^page=[1-9]\d*$/.test(id)) params.set('page',id.slice(5));
    if (id && Object.hasOwn(book.sections || {},id)) {
      params.set('page',book.sections[id]);
      params.set('anchor',id);
    }
    const local = link('Read locally ↗', '/?' + params);
    local.className = 'local';
    local.setAttribute('aria-label','Read locally · ' + label);
    parent.append(local);
  }
}

function inline(parent, text) {
  const tokens = /\[([^\]\n]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)|``(.+?)``|`([^`]+)`|\*\*(.+?)\*\*|\*([^*\n]+)\*/g;
  let from = 0;
  for (const token of text.matchAll(tokens)) {
    parent.append(text.slice(from,token.index));
    const [,label,href,longCode,code,strong,em] = token;
    if (href) citation(parent,label,href);
    else if (code || longCode) parent.append(make('code',code || longCode));
    else {
      const part = make(strong ? 'strong' : 'em');
      inline(part, strong || em);
      parent.append(part);
    }
    from = token.index + token[0].length;
  }
  parent.append(text.slice(from));
}

function blocks(markdown) {
  const items = [];
  let previous = null, section = '';
  const ids = new Set();
  for (const raw of markdown.split('\n')) {
    const line = raw.trim();
    if (!line) { previous = null; continue }
    const heading = line.match(/^(#{1,3}) (.+)/);
    const bullet = line.match(/^(-|\d+\.) (.+)/);
    if (!heading && !bullet && previous?.type === 'p') {
      previous.text += ' ' + line;
      continue;
    }
    const type = heading ? 'h' + heading[1].length : bullet ? (bullet[1] === '-' ? 'ul' : 'ol') : 'p';
    const text = (heading || bullet)?.[2] || line;
    if (heading) {
      section = slug(text);
      for (let n = 1; ids.has(section); ++n) section = slug(text) + '-' + n;
      ids.add(section);
    }
    previous = {type,text,section};
    items.push(previous);
  }
  return items;
}

function read() {
  const [key, id] = decodeURIComponentSafe(location.hash.slice(1)).split('/');
  const file = (key && key !== 'reading' ? key : 'index') + '.md', page = pages.get(file);
  article.replaceChildren();
  $('headings').replaceChildren();
  $('download').hidden = true;
  if (!page) {
    $('outline').hidden = true;
    article.append(make('h1','Guide unavailable'), link('Return to study guides','#index'));
    return;
  }
  document.title = page.title + ' · Thoth';
  let target;
  for (const {type,text,section,plain} of page.blocks) {
    let element;
    if (type === 'ol' || type === 'ul') {
      if (article.lastElementChild?.localName !== type) article.append(make(type));
      element = make('li');
      article.lastElementChild.append(element);
    } else {
      element = make(type);
      article.append(element);
    }
    inline(element,text);
    if (type.startsWith('h')) {
      element.id = 'section-' + section;
      if (section === id) target = element;
      if (type === 'h2') {
        const a = link(plain,route(file,section));
        if (section === id) a.setAttribute('aria-current','location');
        $('headings').append(a);
      }
    }
  }
  $('outline').hidden = !$('headings').children.length;
  $('outline').open = !matchMedia('(max-width:780px)').matches;
  if (objectURL) URL.revokeObjectURL(objectURL);
  objectURL = URL.createObjectURL(new Blob([page.source],{type:'text/markdown;charset=utf-8'}));
  Object.assign($('download'),{href:objectURL,download:file,hidden:false});
  if (target) {
    target.tabIndex = -1;
    target.focus({preventScroll:true});
    target.scrollIntoView();
  } else {
    article.focus({preventScroll:true});
    window.scrollTo(0,0);
  }
}

function decodeURIComponentSafe(text) {
  try { return decodeURIComponent(text) } catch { return '' }
}

function search() {
  const q = fold(query.value.trim());
  $('matches').hidden = !q;
  $('results').replaceChildren();
  if (!q) return;
  let matches = 0;
  for (const [file,page] of pages) {
    const found = new Set();
    for (const {plain:text,section} of page.blocks) {
      const pos = fold(text).indexOf(q);
      if (pos < 0 || found.has(section)) continue;
      found.add(section);
      if (++matches > 40) continue;
      const item = make('li'), a = link(page.title,route(file,section));
      const start = Math.max(0,pos-32);
      a.append(make('small',(start ? '…' : '') + text.slice(start,start+120) + (text.length > start+120 ? '…' : '')));
      item.append(a);
      $('results').append(item);
    }
  }
  $('count').textContent = matches + (matches === 1 ? ' section' : ' sections') + (matches > 40 ? ' · first 40 shown' : '');
}

async function openGuides() {
  const response = await fetch('/guides.json',{cache:'no-store'});
  if (!response.ok) throw Error();
  const data = await response.json();
  if (data.setup) {
    $('workspace').href='/library';
    $('workspace').textContent='Get books';
  }
  for (const [file,source] of Object.entries(data.pages)) {
    const parts = blocks(source);
    pages.set(file,{source,blocks:parts,title:parts[0].text});
  }
  // Match the words a reader sees, without Markdown destinations or the
  // host-specific shortcuts added beside citations below.
  for (const page of pages.values()) {
    for (const part of page.blocks) {
      const sample = make('span');
      inline(sample,part.text);
      part.plain = sample.textContent;
    }
    page.title = page.blocks[0].plain;
  }
  for (const book of data.available) {
    // An archive item can contain more than one manuscript. Only its
    // individual file link can then identify an edition unambiguously.
    if (book.source) {
      const key = sourceKey(book.source);
      sources.set(key,sources.has(key)?null:book);
    }
    if (book.url) sources.set(sourceKey(book.url),book);
    const match = book.source?.match(/^https:\/\/www\.gutenberg\.org\/ebooks\/(\d+)$/);
    if (match) gutenberg.set(match[1],book);
  }
  document.querySelector('.skip').onclick = e => {
    e.preventDefault();
    article.focus();
    article.scrollIntoView();
  };
  query.oninput = search;
  $('results').onclick = e => {
    const a = e.target.closest('a');
    if (!a) return;
    query.value = '';
    search();
    if (a.hash === location.hash) read();
  };
  window.onhashchange = read;
  read();
}

openGuides().catch(() => {
  article.replaceChildren(make('h1','Guides unavailable'),make('p','Reload the local reading room to try again.'));
});
