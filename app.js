'use strict';
const $ = id => document.getElementById(id);
const node = (tag, text) => Object.assign(document.createElement(tag), {textContent:text});
const button = (text, action) => Object.assign(node('button',text), {onclick:action});
const fold = s => s.normalize('NFD').replace(/(\p{Script=Latin})\p{Mark}+/gu,'$1').normalize('NFC').toLowerCase();
const languages = new Intl.DisplayNames(['en'],{type:'language'});
const languageName = code => (code||'und').split('; ').map(c=>{try{return languages.of(c)||c}catch{return c}}).join(' / ');
const credits = b => [b.author||'No named author',b.translator && 'Translated by '+b.translator].filter(Boolean).join(' · ');
let books=[], results=[], hits={}, book, frame, part, request=0, shown;
let hosted=false, publicWeb=false, cacheView=false, availability='all', detailReturn;
function chooseScope(scope){
  availability=scope;
  for(const btn of $('scope').querySelectorAll('button'))
    btn.setAttribute('aria-pressed',String(btn.dataset.scope===scope));
}
$('scope').onclick=e=>{
  const btn=e.target.closest('button');
  if(!btn)return;
  chooseScope(btn.dataset.scope);filter();
};
function describe(b){
  const d=$('edition-dialog');
  detailReturn=document.activeElement;
  $('edition-title').textContent=b.title;
  $('edition-author').textContent=credits(b);
  const art=jacket(b);
  $('edition-art').replaceChildren(art);
  $('edition-status').textContent=b.metadataOnly?'Catalog record · No local file':b.sample?'Open reading sample':'In your library';
  const external=$('edition-external');
  external.replaceChildren();
  const record=b.metadataOnly?b:b.record;
  const access=record?.operator&&record.access;
  if(access&&(access.url.startsWith('https://'+access.host+'/')||
      (access.sha256&&record.id.startsWith('peer-')&&access.url.startsWith(record.source+'/')))){
    const label=access.kind==='download'?'Download '+access.media.toUpperCase():
      access.kind==='lend'?'Check borrowing options':'View provider record';
    const control=node(access.sha256?'button':'a',label);
    external.append(control,node('small','Provider · '+access.host+' · '+record.operator+
      (access.rights?' · '+access.rights:'')));
    if(access.sha256){
      const status=node('small','Checked against the provider’s SHA-256 before saving.');
      status.setAttribute('role','status');
      external.append(status);
      PeerAssets.download(access,control,status);
    }else{
      control.href=access.url;
      control.target='_blank';
      control.rel='noopener noreferrer';
      control.referrerPolicy='no-referrer';
    }
  }
  if(b.official){
    $('edition-status').textContent=b.provider+' · '+(b.formats?.length?'Listed downloads':access?.kind==='lend'?'Borrowing':'Reference');
    PublicUI.offer(b);
  }
  external.hidden=!external.childElementCount;
  const fields=$('edition-facts');
  fields.replaceChildren();
  for(const [label,value] of [
    ['Passage match',hits[b.id]?.[1]],['Subjects',b.tags.map(t=>t[1]).join(' · ')],
    ['Edition',b.edition],[b.official==='zenodo'?'Deposit year':'Published',b.date==='undated'?'Date unknown':b.date],
    ['Language',languageName(b.language)],['Format',b.formats?.length?b.formats.join(' · ').toUpperCase():b.format==='work'?'Work record':b.format.toUpperCase()],
    ['ISBN',b.isbn],['DOI',b.doi],['Also indexed as',b.aliases?.join(' · ')],
    ['Cover','Typeset fallback'],['Indexed sources',b.provenance?.join(' · ')],['Reported by',b.sources?.join(' · ')],['Catalog operator',b.official?'':b.operator||b.record?.operator],['Metadata provider',b.official?'':b.provider||b.record?.provider],
    ['External availability',b.availability||b.record?.availability],
    ['Matched record',b.record?.source],['Metadata',b.metadata_license||b.record?.metadata_license],[b.official&&b.official!=='erara'?'Provider rights':'File & artwork',b.rights],
    ['Source',b.source||'Local edition'],['Provenance',b.cached?'Cached in this browser · '+new Date(b.cached).toLocaleString():b.official==='erara'?'Featured edition · e-rara catalog and IIIF manifest':b.official?'Provider API · results from this search':b.signer?'Signature verified on import · Claims supplied by the signer':b.key?'Live peer result · Provider claims unverified':b.metadataOnly?'Imported record · Publisher unverified':'Local catalog'],
    ['Signer',b.signer],['Event',b.eventId],['SHA-256',b.sha256]
  ]){
    if(!value)continue;
    const entry=node('dd',value);
    if(label==='External availability')entry.id='edition-availability';
    if(label==='Format')entry.id='edition-formats';
    if(label==='Source'&&!b.cached&&(!b.operator||b.official)&&/^https:\/\//.test(value)){
      const a=node('a',b.official?'View '+b.provider+' record ↗':value);a.href=value;a.target='_blank';a.rel='noopener noreferrer';
      entry.replaceChildren(a);
    }
    if(label==='Cover'){
      const update=()=>{
        entry.textContent=art.classList.contains('illustrated')?
          (b.official==='erara'?'e-rara · original title page, IIIF thumbnail':b.art?.official?b.art.provider+' · source thumbnail':b.art?'Provider illustration · '+b.art.provider+' · '+b.art.rights:'Local edition artwork'):
          'Typeset fallback'+(b.art&&!$('peer-covers').checked?' · Covers are off':'');
      };
      update();
      new MutationObserver(update).observe(art,{attributes:true,attributeFilter:['class']});
    }
    fields.append(node('dt',label),entry);
  }
  $('edition-read').hidden=!!b.metadataOnly;
  $('edition-read').onclick=()=>{d.close();openBook(b,hits[b.id]?.[0])};
  d.showModal();
  d.scrollTop=0;
}
$('edition-close').onclick=()=>$('edition-dialog').close();
$('edition-dialog').onclose=()=>{
  if(publicWeb)PublicUI.cancelDetail();
  const art=$('edition-art').firstElementChild;
  if(art)PeerAssets.discard(art);
  $('edition-art').replaceChildren();
  if(!$('browse').hidden)detailReturn?.focus({preventScroll:true});
  const url=new URL(location.href);
  url.searchParams.delete('edition');
  history.replaceState(history.state,'',url);
};
function detailsPage(b){
  if(b.cached||b.id.startsWith('peer-'))return describe(b);
  const url=new URL(location.href);
  url.searchParams.delete('book');url.searchParams.delete('page');
  url.searchParams.set('edition',b.id);
  history.replaceState(history.state,'',url);
  describe(b);
}
const CATEGORY_ORDER=['Esotericism','Mysticism','Religion','Philosophy','Newton & science','Paganism & folklore','Economics & politics'];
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
  if($('edition-dialog').open||immersion||!mobile.matches||rail.classList.contains('expanded'))return;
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
  if($('edition-dialog').open)return;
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
  const b=localBooks.find(x=>x.id===i);if(!b||b.metadataOnly)continue;
  const btn=button(b.title,()=>{closeMenu();if(discover)switchCatalog(false);openBook(b)});btn.className='recent-item';c.append(btn)
}if(!c.children.length)c.append(node('p','No books opened yet.'))}
function rememberRecent(b){localStorage.setItem('thoth-recent',JSON.stringify([b.id,...recentIds().filter(i=>i!==b.id)].slice(0,8)));recentNav()}
let discover=false,localBooks=[],peers=[],localQuery="";
const facets=['category','tradition','language','format','year','provider'];
const sourceName=b=>b.provider||(b.sample?'Reading sample':b.metadataOnly?'Open catalog':'Library');
const yearOf=b=>b.date&&b.date!=='undated'?b.date.slice(0,4):'undated';
const quantity=n=>n.toLocaleString('en-US');
function shelves(){
  const counts=new Map();
  for(const b of books)for(const key of new Set(b.tags.map(t=>t[0])))counts.set(key,(counts.get(key)||0)+1);
  const keys=[...counts.keys()].sort();
  return [...new Set([...CATEGORY_ORDER.filter(t=>counts.has(t)),...keys])].map(k=>[k,counts.get(k)]);
}
function navigateShelf(category,subject=''){
  if(!$('reading').hidden)$('back').click();
  $('category').value=category;
  chooseScope('all');traditions();$('tradition').value=subject;
  filter();closeMenu(true);window.scrollTo(0,0);
}
function populate(){
  $('shelf-nav').replaceChildren();
  const total=books.length;
  $('shelf-nav').hidden=publicWeb&&discover&&!total;
  const cats=shelves();
  for(const [key,n] of [['',total],...cats]){
    const btn=button('',()=>navigateShelf(key));
    btn.className='shelf-item';btn.dataset.shelf=key;
    btn.append(node('span',key||'All editions'),node('small',quantity(n)));
    $('shelf-nav').append(btn);
  }
  options('category',cats.map(x=>x[0]));
  traditions();
  for(const key of ['language','format','year','provider']){
    const field=b=>key==='provider'?sourceName(b):key==='year'?yearOf(b):b[key];
    options(key,key==='provider'?books.flatMap(b=>b.sources||[sourceName(b)]):
      key==='format'?books.flatMap(b=>b.formats?.length?b.formats:[b.format]):books.map(field));
  }
}
function shortcuts(){
  const current=$('category').value, sub=$('tradition').value;
  const list=$('shortcuts');
  if(!discover&&!current&&shelves().length<3){list.hidden=true;return}
  const key=JSON.stringify([discover,current]);
  if(list.dataset.key!==key){
    list.dataset.key=key;
    list.replaceChildren();
    let entries=shelves();
    if(current){
      const counts=new Map();
      for(const b of books)for(const name of new Set(b.tags.filter(t=>t[0]===current).map(t=>t[1])))
        counts.set(name,(counts.get(name)||0)+1);
      entries=[...counts];
      const back=button('‹ Categories',()=>navigateShelf(''));
      list.append(back);
    }
    for(const [name,n] of entries.sort((a,b)=>b[1]-a[1]).slice(0,20)){
      const btn=button(name,()=>current?navigateShelf(current,$('tradition').value===name?'':name):navigateShelf(name));
      btn.dataset.subject=name;
      btn.append(node('small',quantity(n)));
      list.append(btn);
    }
  }
  list.hidden=!list.children.length;
  for(const btn of list.querySelectorAll('[data-subject]'))btn.setAttribute('aria-pressed',String(!!current&&btn.dataset.subject===sub));
}
function renderShelves(){
  const current=$('category').value;
  for(const btn of $('shelf-nav').querySelectorAll('button')){
    if(btn.dataset.shelf===current)btn.setAttribute('aria-current','page');else btn.removeAttribute('aria-current');
  }
  $('shelf-title').textContent=current||(cacheView?'Cached records':discover?'Discover':'Catalog');
  const active=facets.some(id=>$(id).value)||$('full').checked;
  $('filter-toggle').classList.toggle('active',active);
  $('filter-toggle').textContent=active?'Filters •':'Filters';
  shortcuts();
}
function options(id, values) {
  const labels={category:'categories',tradition:'subjects',language:'languages',format:'formats',year:'years',provider:'sources'};
  const sorted=[...new Set(values)].sort();
  if(id==='year')sorted.reverse();
  $(id).replaceChildren(new Option('All '+labels[id],''),
    ...sorted.map(v=>new Option(id==='language'?languageName(v):v,v)));
}
function traditions(){
  const cat=$('category').value;
  options('tradition',
    books.flatMap(b=>b.tags.filter(([c])=>!cat||c===cat).map(t=>t[1])));
}
function switchCatalog(enabled,cached=false){
  if(!discover&&!cacheView)localQuery=$('query').value;
  discover=enabled;cacheView=cached;
  document.body.classList.toggle('cache-view',cached);
  $('cached-view').setAttribute('aria-pressed',String(cached));
  $('catalog-view').setAttribute('aria-pressed',String(!enabled&&!cached));
  $('index-view').setAttribute('aria-pressed',String(enabled));
  $('scope').hidden=enabled||cached;
  $('full').checked=false;
  $('full').parentElement.hidden=enabled||cached;
  $('peer-options').hidden=$('peer-status').hidden=!enabled;
  $('query').value=enabled||cached?'':localQuery;
  $('query').placeholder=enabled?'Search selected peers':'Title, author, ISBN or DOI';
  PeerSearch.clear();resetArt();
  selectionPages([]);
  books=cached?LocalCache.records():enabled?[]:localBooks;
  $('peer-status').textContent='Select peers, then submit a search. Leave blank for a sample.';
  $('filters').querySelector('[type=submit]').disabled=enabled&&!selected().length;
  if(publicWeb)PublicUI.visible(enabled);
  $('shortcuts').removeAttribute('data-key');
  chooseScope('all');
  populate();
  filter();
}

function selected(){
  return peers.filter((_,i)=>$('peer-list').children[i].querySelector('input').checked);
}
let canImport=false,exportPages=[],pins=[],savedPages=[];
function selectionPages(pages){
  exportPages=pages;
  canImport=!discover&&!cacheView&&pins.length>0;
  const options=canImport?pins:pages.map(p=>p.peer);
  $('selection').hidden=canImport?discover:!pages.length;
  $('selection-peer').replaceChildren(...options.map((p,i)=>new Option(
    p.name+(canImport?'':' · '+pages[i].records.length+' records'),String(i))));
  $('selection-file').hidden=!canImport;
  $('selection-file').value='';
  $('selection-note').textContent='Save one provider’s returned page for offline indexing. Includes up to 32 records, before local filters. No files, access links or query text.';
  $('selection').querySelector('summary').textContent=canImport?'Index a catalog page':'Save a metadata page';
  $('selection-action').textContent='Save metadata page';
  selectionReset();
}
function selectionReset(){
  if(canImport){
    const peer=pins[Number($('selection-peer').value)];
    const previous=savedPages.find(p=>p.origin===peer.origin);
    $('selection-action').textContent=previous?'Replace selected page':'Index selected page';
    $('selection-note').textContent=peer.origin+' · '+(previous?
      'Replaces '+previous.count+' records saved on '+previous.stamp.slice(0,10)+'.':'No page saved yet.')+
      ' Choose an authorized metadata page. No provider is contacted.';
  }
  $('selection-rights').checked=false;
  $('selection-action').disabled=true;
  $('selection-status').textContent='';
}
$('selection-peer').onchange=$('selection-file').onchange=selectionReset;
$('selection-rights').onchange=()=>{
  $('selection-action').disabled=!$('selection-rights').checked||(canImport&&!$('selection-file').files.length);
};
$('selection-action').onclick=async()=>{
  const i=Number($('selection-peer').value);
  if(!$('selection-rights').checked)return;
  selectionReset();
  try{
    if(canImport){
      const file=$('selection-file').files[0];
      if(!file||file.size>98304)throw Error();
      const name=pins[i].name;
      const page=JSON.parse(await file.text());
      if(page.peer.name!==name||page.peer.origin!==pins[i].origin)throw Error();
      const response=await fetch('/selected-page',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({name,authorized:true,page})});
      if(!response.ok)throw Error();
      location.reload();
    }else{
      const blob=new Blob([JSON.stringify(exportPages[i])],{type:'application/json'});
      if(blob.size>98304)throw Error();
      const link=node('a','');
      link.download='bibliotheca-page-'+(i+1)+'.json';
      link.href=URL.createObjectURL(blob);
      link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),1000);
      $('selection-status').textContent='Metadata prepared. Use the operator CLI or import it in Sol.';
    }
  }catch{
    $('selection-status').textContent='Could not process this page. Check the provider, file and limits.';
  }
};
function peerSetup(extra){
  const coverage=$('coverage').querySelector('dl');
  for(const [name,status] of Object.entries(extra.coverage||{})){
    const display=extra.publicSources?.find(p=>p.kind===name)?.name||({'z-library':'Z-Library','z-library-chinese':'Z-Library Chinese','ia':'Internet Archive','oclc':'WorldCat / OCLC'})[name]||name;
    coverage.append(node('dt',display),node('dd',status));
  }
  publicWeb=!!(extra.hosted&&extra.publicSources?.length&&typeof PublicUI!=='undefined');
  peers=[...(publicWeb?extra.publicSources:[]),...(extra.peers||[])];
  pins=extra.selectionPins||[];
  savedPages=extra.selections||[];
  selectionPages([]);
  $('views').hidden=!peers.length;
  for(const peer of peers){
    const label=node('label',''),box=node('input','');
    box.type='checkbox';
    box.checked=publicWeb&&['ia','zenodo'].includes(peer.kind);
    const text=node('span',peer.name);
    text.append(node('small',new URL(peer.origin).host+(peer.kind?' · '+peer.description:'')));
    label.append(box,text);
    $('peer-list').append(label);
    box.onchange=()=>{
      PeerSearch.clear();resetArt();
      selectionPages([]);
      $('filters').querySelector('[type=submit]').disabled=!selected().length;
      if(publicWeb)PublicUI.refresh();
      showPage([],publicWeb?$('peer-status').textContent:'Submit to search selected peers.');
    };
  }
  if(publicWeb)PublicUI.init();
  if(typeof LocalCache!=='undefined')LocalCache.init();
  $('index-view').onclick=()=>{if(!discover)switchCatalog(true)};
  $('catalog-view').onclick=()=>{if(discover||cacheView)switchCatalog(false)};
}
function resetArt(){
  PeerAssets.clear();
  $('peer-covers').checked=false;
  $('cover-opt').hidden=true;
}
$('peer-covers').onchange=()=>{
  if(!$('peer-covers').checked)PeerAssets.clear();
  filter();
};
function showPage(rows,status){
  const saved=facets.map(id=>[id,$(id).value]);
  books=publicWeb?PublicUI.group(rows):rows;populate();
  if(!publicWeb)$('cover-opt').hidden=!rows.some(b=>b.art);
  for(const [id,v] of saved){
    if(v&&[...$(id).options].some(o=>o.value===v))$(id).value=v;
    if(id==='category')traditions();
  }
  $('shortcuts').removeAttribute('data-key');
  $('peer-status').textContent=status;
  filter();
}
let policyBlocked=false;
document.addEventListener('securitypolicyviolation',event=>{
  if(discover&&event.effectiveDirective==='connect-src'){
    policyBlocked=true;
    $('peer-status').textContent='App policy blocks external search. Use hosted Discover or return to Library.';
  }
});
function submitPeers(number=1,chosen=selected(),previous=[]){
  const q=$('query').value.trim();
  if(!chosen.length)return;
  if(publicWeb&&!PublicUI.start(q))return;
  policyBlocked=false;
  if(number===1){
    selectionPages([]);
    showPage([],'Searching…');
  }else $('peer-status').textContent='Searching the next page…';
  PeerSearch.search(chosen,q,(rows,pending,failed,pages,errors,next)=>{
    if(previous.length)rows=PeerSearch.merge([previous,rows],q);
    if(!pending){
      if(number===1)selectionPages(pages);
      if(typeof LocalCache!=='undefined')LocalCache.capture(q,selected(),rows);
      if(publicWeb&&next.length&&number<3&&q===$('query').value.trim()){
        const more=$('next-page');
        more.hidden=false;
        more.textContent='More from '+next.map(p=>p.name).join(', ');
        more.onclick=()=>{if(q===$('query').value.trim())submitPeers(number+1,next,rows)};
      }
    }
    const n=chosen.length;
    if(publicWeb){
      $('cancel-query').hidden=!pending;
      const summary=n===1?chosen[0].name+(pending?' · Searching…':failed?'':' answered'):
        (n-pending-failed)+' of '+n+' sources answered'+(pending?' · Searching…':'');
      const state=(number>1?'Page '+number+' · ':'')+summary+
        (failed?' · Unavailable — '+errors.join(', '):'');
      showPage(rows,state);
      return;
    }
    const state=(n-pending-failed)+' of '+n+' peers answered'+(pending?' · Searching…':'')+(failed?' · '+failed+' unavailable':'');
    showPage(rows,policyBlocked?'App policy blocks external search. Use hosted Discover or return to Library.':state+' · Page counts only');
  },number);
}
// The adjacent title names the book. Keep decorative jackets out of the
// accessibility tree and reserve their space even while a slow scan renders.
function jacket(b){
  const cover=node('span','');
  cover.className='jacket';
  cover.dataset.edition=b.id;
  cover.setAttribute('aria-hidden','true');
  let tone=0;
  for(const c of (b.key||b.id))tone=(tone*31+c.codePointAt(0))%5;
  cover.dataset.tone=tone;
  if(b.title.length>26)cover.classList.add('long-title');
  cover.append(node('strong',b.title),node('span',b.author||b.edition||b.format.toUpperCase()));
  if(b.official==='erara'){
    const image=new Image();
    image.alt='';image.loading='lazy';
    image.onload=()=>cover.classList.add('illustrated');
    image.onerror=()=>image.remove();
    image.src='/atalanta-1617.jpg';
    cover.append(image);
    return cover;
  }
  if(b.metadataOnly||b.sample){
    if(b.art&&discover&&$('peer-covers').checked)PeerAssets.watch(cover,b.art);
    return cover;
  }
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
function addCards(existing=new Map()){
  for(const b of results.slice(shown,shown+60)){
    const cached=b.official&&existing.get(b.source);
    if(cached){
      cached.querySelector('.caption').onclick=()=>detailsPage(b);
      $('list').append(cached);continue;
    }
    const entry=node('article',''), hit=hits[b.id];
    if(b.official){entry.dataset.source=b.source;entry.dataset.covers=String($('peer-covers').checked)}
    let displayTitle=b.title;
    if(b.official==='ia'&&b.author&&fold(b.title).startsWith(fold(b.author)+' - '))
      displayTitle=b.title.slice(b.author.length+3)||b.title;
    const title=node('strong',displayTitle);
    const byline=b.author||b.translator||b.edition;
    const caption=button('',()=>detailsPage(b));
    caption.className='caption';
    caption.setAttribute('aria-haspopup','dialog');
    caption.title=[b.title,byline].filter(Boolean).join(' · ');
    if(b.metadataOnly){
      caption.setAttribute('aria-label',b.title);
      caption.setAttribute('aria-description','Catalog record. View edition details.');
      caption.append(jacket(b));
    }else{
      const read=button('',()=>openBook(b,hit?.[0]));
      read.className='read-cover';
      read.title=hit?'Read matching passage':'Open reader';
      read.setAttribute('aria-label',b.title);
      read.setAttribute('aria-description',read.title);
      read.append(jacket(b));
      entry.append(read);
      caption.setAttribute('aria-label','Details for '+b.title);
    }
    caption.append(title);
    if(byline)caption.append(node('span',byline));
    entry.append(caption);
    $('list').append(entry);
  }
  shown+=60;
  $('more').hidden=shown>=results.length;
}
async function filter(){
  const token=++request, q=discover?'':$('query').value.trim();
  hits={};renderShelves();
  if($('full').checked && q){
    $('count').textContent='Searching passages…';
    const query=new URLSearchParams({q,category:$('category').value,tradition:$('tradition').value,language:$('language').value,format:$('format').value});
    try{
      const response=await fetch('/search?'+query);
      const data=await response.json();
      if(token!==request)return;
      hits=data;
    }catch{
      if(token!==request)return;
      $('shelf-description').textContent='Passage index unavailable. Showing metadata matches.';
    }
  }
  let indexed=null;
  if(!discover&&!cacheView&&q&&books.some(b=>b.metadataOnly||b.record)){
    try{
      const response=await fetch('/discovery?'+new URLSearchParams({q}));
      indexed=new Set((await response.json()).records);
    }catch{indexed=null}
    if(token!==request)return;
  }
  const recent=recentIds();
  const matches=(id,v)=>!$(id).value||$(id).value===v;
  results=books.filter(b=>
    (availability==='all'||(availability==='read'&&!b.metadataOnly)||
      (availability==='metadata'&&b.metadataOnly)||(availability==='recent'&&!b.metadataOnly&&recent.includes(b.id)))&&
    (b.formats?.length?b.formats:[b.format]).some(f=>matches('format',f))&&matches('language',b.language)&&matches('year',yearOf(b))&&
    (b.sources||[sourceName(b)]).some(v=>matches('provider',v))&&
    b.tags.some(([c,t])=>matches('category',c)&&matches('tradition',t))&&
    (hits[b.id]||indexed?.has(b.id)||indexed?.has(b.record?.id)||fold([b.title,credits(b),b.edition,b.tags.flat(),b.id,b.isbn,b.doi,...(b.aliases||[])].join(' ')).includes(fold(q))));
  if(availability==='recent')results.sort((a,b)=>recent.indexOf(a.id)-recent.indexOf(b.id));
  $('count').textContent=cacheView?results.length+' of '+books.length+' cached':results.length+' of '+books.length+' editions'+(books.length||discover?'':' · Get books to start reading');
  const existing=new Map();
  if(publicWeb&&discover){
    $('count').textContent=results.length===books.length?quantity(books.length)+(books.length===1?' result':' results'):
      quantity(results.length)+' of '+quantity(books.length)+' results';
    const keep=new Set(results.slice(0,60).filter(r=>r.official).map(r=>r.source));
    for(const card of $('list').querySelectorAll('[data-source]')){
      if(keep.has(card.dataset.source)&&card.dataset.covers===String($('peer-covers').checked)){
        existing.set(card.dataset.source,card);card.remove();
      }
    }
  }
  for(const el of $('list').querySelectorAll('.jacket'))PeerAssets.discard(el);
  $('list').replaceChildren();
  shown=0;addCards(existing);
  if(publicWeb&&discover){
    const note=PublicUI.empty();
    if(!results.length&&note)$('list').append(node('p',note));
    return;
  }
  if(discover&&!books.length&&$('peer-status').textContent.includes('answered')&&!$('peer-status').textContent.includes('Searching'))$('list').append(node('p','No records returned.'));
  if(cacheView&&!books.length){$('list').append(node('p','The cache is empty. Search in Discover to keep results here.'));return}
  if(!results.length&&(!discover||books.length))$('list').append(node('p',availability==='recent'?'Open a book to start your reading shelf.':'No matching editions. Try fewer filters or a different spelling.'));
}
$('filter-toggle').onclick=()=>{
  const panel=$('facets');
  panel.hidden=!panel.hidden;
  $('filter-toggle').setAttribute('aria-expanded',String(!panel.hidden));
};
$('filters').onsubmit=e=>{e.preventDefault();discover?submitPeers():filter()};
$('filters').onreset=()=>setTimeout(()=>{chooseScope('all');traditions();filter()},0);
$('category').onchange=()=>{traditions();filter()};
for(const id of ['language','format','tradition','full','provider','year'])$(id).onchange=filter;
$('query').oninput=()=>{if(!discover&&!$('full').checked)filter()};
$('more').onclick=()=>addCards();
let scroll;
const pageTheme=()=> 'dark';

let pdfGeneration=0;
function openBook(b,n){
  if(b.metadataOnly)return detailsPage(b);
  $('cover-actions').hidden=!!b.sample;
  $('download').hidden=!!b.sample;
  if(!$('browse').hidden)scroll=window.scrollY;
  book=b;rememberRecent(b);closeMenu();
  $('reading').hidden=false;$('browse').hidden=true;
  $('title').textContent=b.title;
  $('edition-cover').replaceChildren(jacket(b));
  $('cover-status').textContent='';
  $('info').textContent=['ID '+b.id,credits(b),b.edition,b.date,b.language,b.rights,'SHA-256 '+b.sha256].filter(Boolean).join(' · ');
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
      d.addEventListener('keydown',keys);
      swipeEvents(d,true);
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
  $('pdf-viewport').replaceChildren();$('frame').replaceChildren();$('reading').hidden=true;$('browse').hidden=false;window.scrollTo(0,scroll);if(availability==='recent')filter();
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
Promise.all([fetch('/catalog').then(r=>r.json()),fetch('/discovery').then(r=>r.json()).catch(()=>({records:[],failed:true}))]).then(([data,extra])=>{
  hosted=extra.hosted;
  if(hosted){$('study-link').hidden=true;$('sidebar-tools').hidden=true}
  // A verified local identifier wins for reading. Never use a remote file URL.
  const ids=new Set(data.map(b=>b.id));
  const identifiers=b=>[b.isbn?.replace(/[ -]/g,''),b.doi?.toLowerCase().replace(/^https:\/\/doi.org\//,'')].filter(Boolean);
  const local=new Map();
  for(const b of data)for(const id of identifiers(b))local.set(id,b);
  books=[...data];
  for(const b of extra.records){
    if(ids.has(b.id))continue;
    const match=identifiers(b).map(id=>local.get(id)).find(v=>v&&v.language===b.language&&v.format===b.format&&fold(v.title)===fold(b.title));
    if(match){
      match.aliases=[...(match.aliases||[]),...b.aliases];
      match.record=b;
    }else books.push(b);
  }
  localBooks=books;peerSetup(extra);recentNav();
  if(publicWeb&&!localBooks.length)switchCatalog(true);
  else{populate();filter()}
  if(extra.failed)$('shelf-description').textContent='Shared metadata unavailable. Your books are still here.';
  const params=new URLSearchParams(location.search);
  const detail=books.find(b=>b.id===params.get('edition')||b.record?.id===params.get('edition'));
  if(publicWeb&&params.get('edition')===PublicUI.featured.id){describe(PublicUI.featured);return}
  if(detail){describe(detail);return}
  const requested=params.get('book');
  const chosen=requested&&books.find(b=>b.id===requested);
  if(chosen){
    const page=Number(new URLSearchParams(location.search).get('page'));
    openBook(chosen,Number.isInteger(page)&&page>0&&page<=chosen.parts.length?page-1:undefined);
  }
});
