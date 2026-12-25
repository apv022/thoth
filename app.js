'use strict';
const $ = id => document.getElementById(id);
const node = (tag, text) => Object.assign(document.createElement(tag), {textContent:text});
const button = (text, action) => Object.assign(node('button',text), {onclick:action});
const fold = s => s.normalize('NFD').replace(/\p{Diacritic}/gu,'').toLowerCase();
const languages = new Intl.DisplayNames(['en'],{type:'language'});
const languageName = code => (code||'und').split('; ').map(c=>{try{return languages.of(c)||c}catch{return c}}).join(' / ');
const credits = b => [b.author||'No named author',b.translator && 'Translated by '+b.translator].filter(Boolean).join(' · ');
let books=[], results=[], hits={}, book, frame, part, request=0, shown;
const CATEGORY_ORDER=['Esotericism','Mysticism','Religion','Philosophy','Newton & science','Paganism & folklore','Economics & politics'];
const menu=$('menu-toggle'), rail=document.querySelector('header');
function closeMenu(){rail.classList.remove('expanded');menu.setAttribute('aria-expanded','false')}
menu.onclick=()=>{const expanded=rail.classList.toggle('expanded');menu.setAttribute('aria-expanded',String(expanded))};
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&rail.classList.contains('expanded')){closeMenu();menu.focus()}});
const appTheme=$('app-theme');
const knownTheme=localStorage.getItem('app-theme');
appTheme.value=['dark','light','system'].includes(knownTheme)?knownTheme:'dark';
function applyAppTheme(){document.documentElement.dataset.theme=appTheme.value==='system'?(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'):appTheme.value}
appTheme.onchange=()=>{localStorage.setItem('app-theme',appTheme.value);applyAppTheme()};
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',applyAppTheme);applyAppTheme();
function recentIds(){try{const a=JSON.parse(localStorage.getItem('thoth-recent')||'[]');return Array.isArray(a)?a.filter(x=>typeof x==='string').slice(0,8):[]}catch{return []}}
function recentNav(){const c=$('recent-nav');c.replaceChildren();for(const i of recentIds()){
  const b=books.find(x=>x.id===i);if(!b)continue;
  const btn=button(b.title,()=>{closeMenu();openBook(b)});btn.className='recent-item';c.append(btn)
}if(!c.children.length)c.append(node('p','No books opened yet.'))}
function rememberRecent(b){localStorage.setItem('thoth-recent',JSON.stringify([b.id,...recentIds().filter(i=>i!==b.id)].slice(0,8)));recentNav()}
function categoryNames(){const found=new Set(books.flatMap(b=>b.tags.map(t=>t[0])));return [...CATEGORY_ORDER,...[...found].filter(x=>!CATEGORY_ORDER.includes(x)).sort()]}
function renderShelves(){const c=$('shelf-nav'), current=$('category').value, cats=categoryNames();
  if(!c.children.length)for(const [key,label] of [['','All books'],...cats.map(x=>[x,x])]){
    const n=key?books.filter(b=>b.tags.some(t=>t[0]===key)).length:books.length;
    const btn=button('',()=>{if(!$('reading').hidden)$('back').click();$('category').value=key;traditions();filter();closeMenu();window.scrollTo(0,0)});
    btn.className='shelf-item';btn.dataset.shelf=key;btn.append(node('span',label),node('small',String(n)));
    c.append(btn)
  }
  for(const btn of c.querySelectorAll('button')){if(btn.dataset.shelf===current)btn.setAttribute('aria-current','page');else btn.removeAttribute('aria-current')}
  $('shelf-title').textContent=current||'Reading room';
  $('shelf-description').textContent=current?'Browse and search this collection.':'Your private offline library.';
}
function options(id, values) {
  $(id).replaceChildren(new Option('All '+({category:'categories',tradition:'traditions',language:'languages',format:'formats'})[id],''),
    ...[...new Set(values)].sort().map(v=>new Option(id==='language'?languageName(v):v,v)));
}
function traditions(){
  options('tradition',books.flatMap(b=>b.tags.filter(([c])=>!$('category').value||c===$('category').value).map(t=>t[1])));
}
function addCards(){
  for(const b of results.slice(shown,shown+60)){
    const card=node('article',''), hit=hits[b.id];
    card.append(node('small',languageName(b.language).toUpperCase()+'   /   '+b.format.toUpperCase()+'   /   '+b.date.slice(0,4)),
      button(b.title,()=>openBook(b,hit?.[0])),node('div',credits(b)),node('p',b.tags.map(t=>t[1]).join(' · ')));
    if(hit)card.append(node('div',hit[1]));
    $('list').append(card);
  }
  shown+=60;
  $('more').hidden=shown>=results.length;
}
async function filter(){
  const token=++request, q=$('query').value.trim();
  hits={};renderShelves();
  if($('full').checked && q){
    $('count').textContent='Searching passages…';
    const query=new URLSearchParams({q,category:$('category').value,tradition:$('tradition').value,language:$('language').value,format:$('format').value});
    const response=await fetch('/search?'+query);
    const data=await response.json();
    if(token!==request)return;
    hits=data;
  }
  const matches=(id,v)=>!$(id).value||$(id).value===v;
  results=books.filter(b=>matches('format',b.format)&&matches('language',b.language)&&
    b.tags.some(([c,t])=>matches('category',c)&&matches('tradition',t))&&
    (hits[b.id]||fold([b.title,credits(b),b.edition,b.tags.flat(),b.id].join(' ')).includes(fold(q))));
  $('count').textContent=results.length+' of '+books.length+' editions'+(books.length?'':' · Get books to start reading');
  $('list').replaceChildren();
  shown=0;addCards();
}
$('filters').onsubmit=e=>{e.preventDefault();filter()};
$('filters').onreset=()=>setTimeout(()=>{traditions();filter()},0);
$('category').onchange=()=>{traditions();filter()};
for(const id of ['language','format','tradition','full'])$(id).onchange=filter;
$('query').oninput=()=>{if(!$('full').checked)filter()};
$('more').onclick=addCards;
let scroll;
const appearance = $('reader-appearance');
const systemDark = matchMedia('(prefers-color-scheme: dark)');
const pageTheme = () => appearance.value==='system' ? (systemDark.matches?'dark':'light') : appearance.value;
const savedAppearance = localStorage.getItem('reader-appearance');
appearance.value=['system','light','dark'].includes(savedAppearance) ? savedAppearance : 'system';
function changePageTheme(){
  const current=pageTheme();
  const previous=$('reading').dataset.pageTheme;
  $('reading').dataset.pageTheme=current;
  if(!book||$('reading').hidden||current===previous)return;
  if(book.format==='pdf')go(part);
  else frame?.contentDocument?.documentElement?.setAttribute('data-thoth-theme',current);
}
appearance.onchange=()=>{
  localStorage.setItem('reader-appearance',appearance.value);
  changePageTheme();
};
systemDark.addEventListener('change',changePageTheme);

let pdfGeneration=0;
function openBook(b,n){
  if(!$('browse').hidden)scroll=window.scrollY;
  book=b;rememberRecent(b);closeMenu();
  $('reading').hidden=false;$('browse').hidden=true;
  $('title').textContent=b.title;
  $('info').textContent=[credits(b),b.edition,b.date,b.language,b.rights,'SHA-256 '+b.sha256].filter(Boolean).join(' · ');
  $('source').hidden=!/^https?:\/\//.test(b.source||'');
  if(!$('source').hidden)$('source').href=b.source;
  $('download').href='/file/'+b.id;
  $('download').download=b.id+'.'+b.format;
  $('download').textContent=b.format.toUpperCase()+' ↓';
  $('related').replaceChildren();
  for(const other of books.filter(x=>x.related===b.id||b.related===x.id)){
    $('related').append(button((other.format==='pdf'?'Related scan ':'Read EPUB ')+other.date+' · '+other.id,()=>openBook(other)));
  }
  $('saved').hidden=true;
  $('reading').dataset.pageTheme=pageTheme();
  $('controls').hidden=b.format==='pdf';
  if(b.format==='epub') $('chapter').replaceChildren(...b.parts.map((_,i)=>
    new Option((i+1)+' / '+b.parts.length+(b.headings?.[i]?' · '+b.headings[i]:''),i)));
  const remembered=localStorage.getItem('position:'+b.id);
  const first=Math.max(0,b.parts.findIndex(p=>!p.includes('/wrap0000.')));
  go(n??Number(remembered??first),null,n==null&&remembered==null);
  window.scrollTo(0,0);
}
function position(n){
  part=n;
  $('chapter').value=n;
  $('prev').disabled=!n;
  $('next').disabled=n>=book.parts.length-1;
  localStorage.setItem('position:'+book.id,n);
}
function go(n,focus,opening=false){
  position(Math.min(book.parts.length-1,Math.max(n,0)));
  ++pdfGeneration;
  const darkPdf=book.format==='pdf' && pageTheme()==='dark';
  $('pdf-dark').hidden=!darkPdf;
  if(darkPdf){
    $('frame').replaceChildren();
    frame=null;
    showDarkPdf();
    return;
  }
  frame=document.createElement('iframe');
  frame.title=book.title;
  if(book.format==='pdf')frame.src='/file/'+book.id+'#page='+(part+1);
  else{
    frame.sandbox='allow-same-origin';
    frame.className='thoth-epub';
    const chapterFrame=frame, chapterBook=book;
    frame.src='/epub/'+book.id+'/'+book.parts[part];
    frame.onload=()=>{
      if(frame!==chapterFrame||book!==chapterBook)return;
      const d=chapterFrame.contentDocument;
      if(!d?.documentElement||!d.head)return;
      d.documentElement.setAttribute('data-thoth-theme',pageTheme());
      const index=book.parts.indexOf(decodeURIComponent(d.location.pathname.split('/').slice(3).join('/')));
      if(index>=0)position(index);
      d.addEventListener('click',e=>{
        const a=e.target.closest('a');
        if(a && !a.href.startsWith(location.origin+'/epub/'+book.id+'/'))e.preventDefault();
      });
      const css=d.createElement('link');
      css.rel='stylesheet';
      css.href='/epub-theme.css';
      css.onload=()=>{if(frame===chapterFrame)chapterFrame.dataset.ready='';};
      css.onerror=()=>{if(frame===chapterFrame)chapterFrame.dataset.ready='';};
      d.head.append(css);
      if(opening){
        opening=false;
        const header=d.getElementById('pg-header');
        if(header && header.nextElementSibling) header.nextElementSibling.scrollIntoView();
        else if(header && part+1<book.parts.length && !header.nextSibling?.textContent.trim()) return go(part+1);
      }
      paint(focus);
      focus=null;
    };
  }
  $('frame').replaceChildren(frame);
}
function showDarkPdf(){
  const generation=pdfGeneration, page=part+1, id=encodeURIComponent(book.id);
  const src='/pdf-page/'+id+'?page='+page;
  const viewport=$('pdf-viewport');
  $('pdf-page').max=book.parts.length;
  $('pdf-page').value=page;
  $('pdf-count').textContent='of '+book.parts.length;
  $('pdf-prev').disabled=page===1;
  $('pdf-next').disabled=page===book.parts.length;
  $('pdf-original').href='/file/'+id+'#page='+page;
  $('pdf-text').open=false;
  $('pdf-text-body').textContent='';
  $('pdf-status').textContent='Rendering page '+page+'…';
  const image=new Image();
  image.alt='PDF page '+page+' of '+book.parts.length;
  image.onload=()=>{if(generation===pdfGeneration)$('pdf-status').textContent='';};
  image.onerror=()=>{
    if(generation!==pdfGeneration)return;
    viewport.replaceChildren();
    $('pdf-status').textContent='Dark preview unavailable. Open the original PDF. The Thoth host needs Poppler’s pdftoppm for dark previews.';
  };
  viewport.replaceChildren(image);
  viewport.scrollTo(0,0);
  image.src=src;
  $('pdf-text').ontoggle=async()=>{
    if(!$('pdf-text').open||generation!==pdfGeneration)return;
    const target=$('pdf-text-body');
    target.textContent='Loading…';
    try{
      const response=await fetch(src+'&text=1');
      if(!response.ok)throw Error('No page text');
      const passage=await response.text();
      if(generation===pdfGeneration)target.textContent=passage.trim()||'No indexed text for this page.';
    }catch{
      if(generation===pdfGeneration)target.textContent='No indexed text for this page.';
    }
  };
}
$('pdf-prev').onclick=()=>go(part-1);
$('pdf-next').onclick=()=>go(part+1);
$('pdf-page').onchange=e=>go(Number(e.target.value||part+1)-1);
$('pdf-zoom').onchange=e=>$('pdf-viewport').style.setProperty('--pdf-zoom',e.target.value+'%');
const marks=()=>JSON.parse(localStorage.getItem('marks:'+book.id)||'[]');
function store(data){
  localStorage.setItem('marks:'+book.id,JSON.stringify(data));
  paint();showNotes();
}
function paint(focus){
  const d=frame.contentDocument, w=frame.contentWindow;
  if(!w.CSS.highlights)return;
  const walker=d.createTreeWalker(d.body,NodeFilter.SHOW_TEXT);
  const nodes=[];
  let offset=0;
  while(walker.nextNode()){
    const t=walker.currentNode;
    nodes.push([t,offset]);offset+=t.length;
  }
  const group=new w.Highlight();
  for(const m of marks().filter(m=>m.part===part)){
    const r=d.createRange();
    for(const [t,start] of nodes){
      if(start<=m.start&&start+t.length>m.start)r.setStart(t,m.start-start);
      if(start<m.end&&start+t.length>=m.end)r.setEnd(t,m.end-start);
    }
    group.add(r);
    if(m.start===focus)w.scrollBy(0,r.getBoundingClientRect().top-100);
  }
  w.CSS.highlights.set('saved',group);
}
function showNotes(){
  $('saved').replaceChildren(node('p','Saved in this browser'));
  const data=marks();
  data.forEach((m,i)=>{
    const row=node('div','');
    row.append(button((m.part+1)+' · '+m.text,()=>go(m.part,m.start)),
      button('Remove',()=>store(data.filter((_,j)=>i!==j))));
    $('saved').append(row);
  });
}
$('highlight').onclick=()=>{
  const s=frame.contentWindow.getSelection();
  if(!s.toString().trim())return alert('Select text in the book first.');
  const r=s.getRangeAt(0), before=r.cloneRange();
  before.selectNodeContents(frame.contentDocument.body);
  before.setEnd(r.startContainer,r.startOffset);
  const start=before.toString().length;
  store([...marks(),{part,start,end:start+r.toString().length,text:r.toString()}]);
  s.removeAllRanges();
};
$('notes').onclick=()=>{showNotes();$('saved').hidden=!$('saved').hidden};
$('chapter').onchange=()=>go(Number($('chapter').value));
$('prev').onclick=()=>go(part-1);
$('next').onclick=()=>go(part+1);
$('back').onclick=()=>{
  ++pdfGeneration;frame=null;
  $('pdf-viewport').replaceChildren();$('frame').replaceChildren();$('reading').hidden=true;$('browse').hidden=false;window.scrollTo(0,scroll);
};
$('cite').onclick=()=>{
  const b=book;
  const names=v=>v?v.split('; ').map(literal=>({literal})):[];
  const citation={id:b.id,type:'book',title:b.title,author:names(b.author),translator:names(b.translator),
    language:b.language,edition:b.edition};
  if(/^\d{4}/.test(b.date||''))citation.issued={'date-parts':[[+b.date.slice(0,4)]]};
  if(b.source)citation.URL=b.source;
  const a=node('a','');
  a.href=URL.createObjectURL(new Blob([JSON.stringify([citation],null,2)],{type:'application/json'}));
  a.download=b.id+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
fetch('/catalog').then(r=>r.json()).then(data=>{
  books=data;
  options('category',categoryNames());recentNav();
  traditions();
  for(const key of ['format','language'])options(key,books.map(b=>b[key]));
  filter();
  const requested=new URLSearchParams(location.search).get('book');
  const chosen=requested&&books.find(b=>b.id===requested);
  if(chosen)openBook(chosen);
});
