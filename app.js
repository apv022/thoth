'use strict';
const $ = id => document.getElementById(id);
const node = (tag, text) => Object.assign(document.createElement(tag), {textContent:text});
const button = (text, action) => Object.assign(node('button',text), {onclick:action});
const fold = s => s.normalize('NFD').replace(/\p{Diacritic}/gu,'').toLowerCase();
const languages = new Intl.DisplayNames(['en'],{type:'language'});
const languageName = code => (code||'und').split('; ').map(c=>{try{return languages.of(c)||c}catch{return c}}).join(' / ');
const credits = b => [b.author||'No named author',b.translator && 'Translated by '+b.translator].filter(Boolean).join(' · ');
let books=[], results=[], hits={}, book, frame, part, request=0, shown;
const CATEGORY_ORDER=['Esotericism','Mysticism','Religion','Philosophy','Psychology','Mathematics','Newton & science','Natural science','Language & ideas','Paganism & folklore','Economics & politics'];
const menu=$('menu-toggle'), rail=$('library-sidebar'), mobile=matchMedia('(max-width:959px)');
const drawerClose=$('menu-close'), backdrop=$('drawer-backdrop'), main=$('main');
function closeMenu(restore=false){
  const wasOpen=rail.classList.contains('expanded');
  rail.classList.remove('expanded');menu.setAttribute('aria-expanded','false');backdrop.hidden=true;
  document.body.classList.remove('drawer-open');main.inert=false;menu.inert=false;
  rail.inert=mobile.matches;
  rail.removeAttribute('role');rail.removeAttribute('aria-modal');rail.removeAttribute('tabindex');
  if(restore&&wasOpen&&mobile.matches)requestAnimationFrame(()=>menu.focus({preventScroll:true}))
}
function openMenu(){
  if(immersion||!mobile.matches||rail.classList.contains('expanded'))return;
  rail.classList.add('expanded');menu.setAttribute('aria-expanded','true');backdrop.hidden=false;
  document.body.classList.add('drawer-open');main.inert=true;menu.inert=true;rail.inert=false;
  rail.setAttribute('role','dialog');rail.setAttribute('aria-modal','true');rail.tabIndex=-1;
  const focusDrawer=()=>{if(rail.classList.contains('expanded')&&!rail.contains(document.activeElement)){drawerClose.focus({preventScroll:true});if(!rail.contains(document.activeElement))rail.focus({preventScroll:true})}};
  requestAnimationFrame(focusDrawer);setTimeout(focusDrawer,220)
}
menu.onclick=openMenu;drawerClose.onclick=()=>closeMenu(true);backdrop.onclick=()=>closeMenu(true);
mobile.addEventListener('change',()=>closeMenu());closeMenu();
document.addEventListener('keydown',e=>{
  if(!rail.classList.contains('expanded'))return;
  if(e.key==='Escape'){e.preventDefault();closeMenu(true)}
  else if(e.key==='Tab'){
    const items=[...rail.querySelectorAll('button:not(:disabled),a[href]')].filter(el=>el.getClientRects().length);
    if(!items.length)return;
    if(!items.includes(document.activeElement)){e.preventDefault();(e.shiftKey?items.at(-1):items[0]).focus();return}
    if(e.shiftKey&&document.activeElement===items[0]){e.preventDefault();items.at(-1).focus()}
    else if(!e.shiftKey&&document.activeElement===items.at(-1)){e.preventDefault();items[0].focus()}
  }
});
// Keep the same document, selection and zoom. A text range follows reflow
// across widths, while an image position scales with the rendered PDF.
const reader=$('reading'), fullscreen=$('fullscreen');
let immersion=null;
function readingPoint(){
  const d=frame?.contentDocument;
  if(d){
    const scroller=d.scrollingElement;
    if(!scroller)return null;
    const x=scroller.clientWidth/2,y=16;
    const caret=d.caretPositionFromPoint?.(x,y);
    let range;
    if(caret){
      range=d.createRange();range.setStart(caret.offsetNode,caret.offset);range.collapse(true);
    }else range=d.caretRangeFromPoint?.(x,y);
    const top=range?.getClientRects()[0]?.top;
    const offset=scroller.scrollTop;
    return ()=>{
      const moved=range?.getClientRects()[0]?.top;
      scroller.scrollTop=offset && Number.isFinite(moved-top)?scroller.scrollTop+moved-top:offset;
    };
  }
  const text=$('pdf-text');
  if(text.open){
    const y=immersion?text.scrollTop:Math.max(0,-text.getBoundingClientRect().top);
    return ()=>{
      if(immersion)text.scrollTop=y;
      else if(y>0)window.scrollBy(0,text.getBoundingClientRect().top+y);
    };
  }
  const viewport=$('pdf-viewport'), image=viewport.firstElementChild;
  if(!image||!image.offsetWidth)return null;
  const x=viewport.scrollLeft/image.offsetWidth;
  const y=(immersion?viewport.scrollTop:Math.max(0,-image.getBoundingClientRect().top))/image.offsetWidth;
  return ()=>{
    viewport.scrollLeft=x*image.offsetWidth;
    if(immersion)viewport.scrollTop=y*image.offsetWidth;
    else if(y>0)window.scrollBy(0,image.getBoundingClientRect().top+y*image.offsetWidth);
  };
}
function readingSurface(){
  return frame?.contentDocument||($('pdf-text').open?$('pdf-text'):$('pdf-viewport').firstElementChild);
}
function readingOffset(surface){
  if(surface===$('pdf-text'))return surface.scrollTop;
  return (surface?.scrollingElement||$('pdf-viewport')).scrollTop;
}
function setImmersive(active){
  document.documentElement.classList.toggle('immersive',active);
  fullscreen.title=active?'Exit fullscreen':'Enter fullscreen';
  fullscreen.setAttribute('aria-label',fullscreen.title);
  fullscreen.focus({preventScroll:true});
}
async function leaveFullscreen(fromBack=false){
  if(!immersion)return;
  const previous=immersion, restore=readingPoint();
  const surface=readingSurface();
  const unchanged=previous.surface===surface && previous.top===readingOffset(surface)
    && previous.pan===$('pdf-viewport').scrollLeft;
  immersion=null;
  if(document.fullscreenElement===reader)await document.exitFullscreen().catch(()=>{});
  setImmersive(false);
  window.scrollTo(0,previous.scroll);
  if(unchanged){
    if(frame?.contentDocument?.scrollingElement)frame.contentDocument.scrollingElement.scrollTop=previous.offset;
    else $('pdf-viewport').scrollLeft=previous.left;
  }else restore?.();
  if(!fromBack&&history.state?.thothFullscreen&&previous.entry===history.length){
    window.addEventListener('popstate',()=>setTimeout(()=>{history.scrollRestoration=previous.scrollRestoration},0),{once:true});
    history.back();
  }else if(previous.scrollRestoration)history.scrollRestoration=previous.scrollRestoration;
}
fullscreen.onclick=async()=>{
  if(immersion)return leaveFullscreen();
  const restore=readingPoint();
  const session=immersion={scroll:window.scrollY,left:$('pdf-viewport').scrollLeft,
    surface:readingSurface(),
    offset:frame?.contentDocument?.scrollingElement?.scrollTop};
  try{
    session.scrollRestoration=history.scrollRestoration;
    history.scrollRestoration='manual';
    history.pushState({thothFullscreen:true},'');
    session.entry=history.length;
  }catch{/* Embedded hosts may restrict history. */}
  setImmersive(true);
  restore?.();
  session.pan=$('pdf-viewport').scrollLeft;
  session.top=readingOffset(session.surface);
  if(document.fullscreenEnabled && reader.requestFullscreen){
    try{
      await reader.requestFullscreen({navigationUI:'hide'});
      if(!immersion&&document.fullscreenElement===reader)await document.exitFullscreen();
    }catch{/* Keep the in-app view when the host rejects native fullscreen. */}
  }
};
document.addEventListener('fullscreenchange',()=>{
  if(!document.fullscreenElement)leaveFullscreen();
});
window.addEventListener('popstate',()=>leaveFullscreen(true));
function selectedText(d){return Boolean(d.getSelection()?.toString().trim())}
function interactive(target){return Boolean(target?.closest?.('input,textarea,select,button,a,summary,[contenteditable]:not([contenteditable="false"]),[role="textbox"]'))}
function turn(delta){
  if($('reading').hidden||!book||rail.classList.contains('expanded'))return;
  const n=part+delta;if(n<0||n>=book.parts.length)return;
  go(n)
}
function keys(e){
  if(immersion&&e.key==='Escape'){e.preventDefault();leaveFullscreen();return}
  if(e.defaultPrevented||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey||e.repeat||e.target?.closest?.('input,textarea,select,[contenteditable]:not([contenteditable="false"]),[role="textbox"]')||selectedText(e.target?.ownerDocument||document)||selectedText(document)|| (frame&&selectedText(frame.contentDocument)))return;
  if(!['ArrowLeft','ArrowRight'].includes(e.key)||$('reading').hidden||rail.classList.contains('expanded'))return;
  e.preventDefault();turn(e.key==='ArrowLeft'?-1:1)
}
document.addEventListener('keydown',keys);
function swipeEvents(d,chapter=false){
  let start=null;
  const cancel=()=>{start=null};
  d.addEventListener('touchstart',e=>{
    cancel();if((!mobile.matches&&!immersion)||e.touches.length!==1||selectedText(d)||(window.visualViewport?.scale||1)>1.01)return;
    const t=e.touches[0], drawer=rail.classList.contains('expanded'), edge=!immersion&&t.clientX+(chapter?(frame?.getBoundingClientRect().left||0):0)<=24;
    if(!drawer&&!edge&&interactive(e.target))return;
    const text=chapter||Boolean(e.target.closest?.('#pdf-text-body'));
    // Horizontal panning at PDF magnification must not turn a page.
    if(!drawer&&!edge&&!text&&(!e.target.closest?.('#pdf-viewport')||$('pdf-zoom').value!=='100'))return;
    start={x:t.clientX,y:t.clientY,id:t.identifier,at:Date.now(),kind:drawer?'drawer':edge?'edge':'page'}
  },{passive:true});
  d.addEventListener('touchmove',e=>{if(e.touches.length!==1||(window.visualViewport?.scale||1)>1.01)cancel()},{passive:true});
  d.addEventListener('touchcancel',cancel,{passive:true});
  d.addEventListener('touchend',e=>{
    const begin=start;cancel();if(!begin||e.touches.length||selectedText(d)||Date.now()-begin.at>900)return;
    const t=[...e.changedTouches].find(t=>t.identifier===begin.id);if(!t)return;
    const dx=t.clientX-begin.x,dy=t.clientY-begin.y;
    if(Math.abs(dx)<65||Math.abs(dx)<1.6*Math.abs(dy))return;
    if(begin.kind==='drawer'){if(dx<0)closeMenu(true)}
    else if(begin.kind==='edge'){if(dx>0)openMenu();else if(chapter)turn(1)}
    else turn(dx<0?1:-1)
  },{passive:true})
}
swipeEvents(document);
document.documentElement.dataset.theme='dark';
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
    const btn=button('',()=>{if(!$('reading').hidden)$('back').click();$('category').value=key;traditions();filter();closeMenu(true);window.scrollTo(0,0)});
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
// The adjacent title names the book. Keep decorative jackets out of the
// accessibility tree and reserve their space even while a slow scan renders.
function jacket(b){
  const cover=node('span','');
  cover.className='jacket';
  cover.dataset.edition=b.id;
  cover.setAttribute('aria-hidden','true');
  let tone=0;
  for(const c of b.id)tone=(tone*31+c.codePointAt(0))%5;
  cover.dataset.tone=tone;
  cover.append(node('strong',b.title),node('span',b.author||b.edition||b.format.toUpperCase()));
  const img=new Image();
  img.alt='';img.loading='lazy';img.decoding='async';
  img.onload=()=>cover.classList.add('illustrated');
  img.onerror=()=>img.remove();
  img.src='/cover/'+encodeURIComponent(b.id)+'?v='+(b.coverVersion||0);
  cover.append(img);
  return cover;
}
async function changeCover(action){
  const edition=book;
  const buttons=$('cover-actions').querySelectorAll('button');
  buttons.forEach(btn=>btn.disabled=true);
  $('cover-status').textContent='Updating cover…';
  try{
    const response=await fetch('/cover',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({id:edition.id,action})});
    if(!response.ok)throw Error();
    edition.coverVersion=(edition.coverVersion||0)+1;
    for(const cover of document.querySelectorAll('.jacket')){
      if(cover.dataset.edition===edition.id)cover.replaceWith(jacket(edition));
    }
    if(book===edition)$('cover-status').textContent=action==='type'?'Using typography.':
      response.status===204?'No usable local artwork. Using typography.':'Cover refreshed from this edition.';
  }catch{
    if(book===edition)$('cover-status').textContent='Could not update this cover. Try again.';
  }finally{buttons.forEach(btn=>btn.disabled=false)}
}
$('refresh-cover').onclick=()=>changeCover('refresh');
$('type-cover').onclick=()=>changeCover('type');
function addCards(){
  for(const b of results.slice(shown,shown+60)){
    const card=node('article',''), hit=hits[b.id];
    const cover=jacket(b), details=node('div','');
    const open=()=>openBook(b,hit?.[0]);
    card.onclick=e=>{if(e.target.closest('.jacket'))open()};
    card.append(cover,details);
    details.append(node('small',languageName(b.language).toUpperCase()+'   /   '+b.format.toUpperCase()+'   /   '+b.date.slice(0,4)),
      button(b.title,open),node('div',credits(b)),node('p',b.tags.map(t=>t[1]).join(' · ')));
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
    (hits[b.id]||fold([b.title,b.work,credits(b),b.edition,b.tags.flat(),b.id].join(' ')).includes(fold(q))));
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
const pageTheme=()=> 'dark';

let pdfGeneration=0;
function openBook(b,n,preview=false,anchor=''){
  if(!$('browse').hidden)scroll=window.scrollY;
  book=b;rememberRecent(b);closeMenu();
  $('reading').hidden=false;$('browse').hidden=true;
  $('title').textContent=b.title;
  $('edition-cover').replaceChildren(jacket(b));
  $('cover-status').textContent='';
  $('info').textContent=['ID '+b.id,credits(b),b.edition,b.date,b.language,b.rights,'SHA-256 '+b.sha256].filter(Boolean).join(' · ');
  const permissions=$('edition-links');
  permissions.replaceChildren();
  permissions.hidden=!/^https:\/\//.test(b.license||'');
  if(!permissions.hidden)permissions.append(Object.assign(node('a','Rights and terms ↗'),{
    href:b.license,target:'_blank',rel:'noopener noreferrer'}));
  const editions=$('other-editions');
  const companions=b.work?books.filter(x=>x.id!==b.id && x.work===b.work):[];
  editions.hidden=!companions.length;
  editions.open=false;
  editions.querySelector('summary').textContent='Other local volumes and editions · '+companions.length;
  editions.querySelector('div').replaceChildren(...companions.map(x=>button(
    [x.title,languageName(x.language),x.translator,x.date,x.format.toUpperCase(),x.id].filter(Boolean).join(' · '),()=>openBook(x))));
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
  $('epub-actions').hidden=b.format==='pdf';$('reader-actions').open=false;
  if(b.format==='epub') $('chapter').replaceChildren(...b.parts.map((_,i)=>
    new Option((i+1)+' / '+b.parts.length+(b.headings?.[i]?' · '+b.headings[i]:''),i)));
  const remembered=localStorage.getItem('position:'+b.id);
  const first=Math.max(0,b.parts.findIndex(p=>!p.includes('/wrap0000.')));
  go(n??Number(remembered??first),null,{opening:n==null&&remembered==null,preview,anchor});
  window.scrollTo(0,0);
}
function position(n,preview=false){
  part=n;
  $('chapter').value=n;
  $('prev').disabled=!n;
  $('next').disabled=n>=book.parts.length-1;
  if(!preview)localStorage.setItem('position:'+book.id,n);
}
function go(n,focus,{opening=false,preview=false,anchor=''}={}){
  position(Math.min(book.parts.length-1,Math.max(n,0)),preview);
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
    frame.src='/epub/'+book.id+'/'+book.parts[part]+(anchor?'#'+encodeURIComponent(anchor):'');
    frame.onload=()=>{
      if(frame!==chapterFrame||book!==chapterBook)return;
      const d=chapterFrame.contentDocument;
      if(!d?.documentElement||!d.head)return;
      d.documentElement.setAttribute('data-thoth-theme',pageTheme());
      d.documentElement.toggleAttribute('data-thoth-plates',!!chapterBook.illustrated);
      const index=book.parts.indexOf(decodeURIComponent(d.location.pathname.split('/').slice(3).join('/')));
      const target=preview && index===part && anchor ? d.getElementById(anchor) : null;
      if(index>=0)position(index,preview && index===part);
      preview=false;
      d.addEventListener('keydown',keys);
      swipeEvents(d,true);
      d.addEventListener('click',e=>{
        const a=e.target.closest('a');
        if(a && !a.href.startsWith(location.origin+'/epub/'+book.id+'/'))e.preventDefault();
      });
      const css=d.createElement('link');
      css.rel='stylesheet';
      css.href='/epub-theme.css';
      css.onload=css.onerror=()=>{
        if(frame!==chapterFrame||chapterFrame.contentDocument!==d)return;
        // The theme changes line breaks and plate sizes after native fragment navigation.
        if(target){
          const w=chapterFrame.contentWindow;
          w.scrollTo(0,w.scrollY+target.getBoundingClientRect().top-8);
        }
        chapterFrame.dataset.ready='';
      };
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
  if(!immersion)$('pdf-text').open=false;
  $('pdf-text').scrollTop=0;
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
  if($('pdf-text').open)$('pdf-text').ontoggle();
}
$('pdf-prev').onclick=()=>go(part-1);
$('pdf-next').onclick=()=>go(part+1);
$('pdf-page').onchange=e=>go(Number(e.target.value||part+1)-1);
$('pdf-zoom').onchange=e=>{const v=$('pdf-viewport');v.style.setProperty('--pdf-zoom',e.target.value+'%');v.classList.toggle('zoomed',e.target.value!=='100')};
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
  const url=new URL(location.href);
  const requested=url.searchParams.get('book');
  const chosen=requested&&books.find(b=>b.id===requested);
  if(chosen){
    const page=Number(url.searchParams.get('page'));
    // A citation preview leaves the reader's place intact. Older EPUB links
    // from personal study still select a saved section without an anchor.
    const validPage=Number.isInteger(page)&&page>0&&page<=chosen.parts.length;
    const target=url.searchParams.get('anchor')||'';
    const anchor=validPage&&chosen.format==='epub'&&/^[a-zA-Z0-9_.:-]+$/.test(target)?target:'';
    const preview=validPage&&(chosen.format==='pdf'||!!anchor);
    url.searchParams.delete('book');
    url.searchParams.delete('page');
    if(anchor)url.searchParams.delete('anchor');
    try{history.replaceState(history.state,'',url)}catch{/* Embedded hosts may restrict history. */}
    openBook(chosen,validPage?page-1:undefined,preview,anchor);
  }
});
