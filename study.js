'use strict';
const $ = id => document.getElementById(id);
const page = $('page'), rail = $('rail'), query = $('query');
const inReader = new URLSearchParams(location.search).has('thoth');
$('library').hidden = !inReader;
const el = (tag, text='', className='') =>
  Object.assign(document.createElement(tag), {textContent:text, className});
const link = (text, href) => Object.assign(el('a',text),{href});
const btn = (text, onclick) => Object.assign(el('button',text),{onclick});
const label = text => el('p',text,'label');
const fold = s => s.normalize('NFD').replace(/\p{Diacritic}/gu,'').toLowerCase();
let sources, topics, claims, books = new Map(), stale=false;
const prefix = 'wireframes:v1:';
function get(key){
  try{return localStorage.getItem(prefix+key)||''}catch{return ''}
}
function set(key,value){
  try{localStorage.setItem(prefix+key,value);return true}
  catch{alert('Browser storage unavailable. Changes were not saved.');return false}
}
function drawer(open){
  rail.classList.toggle('open',open);
  $('toggle').setAttribute('aria-expanded',String(open));
  if(open)query.focus();
}
$('toggle').onclick=()=>drawer(!rail.classList.contains('open'));
document.addEventListener('keydown',e=>{if(e.key==='Escape')drawer(false)});
page.addEventListener('click',()=>drawer(false));
rail.addEventListener('click',e=>{if(e.target.closest('a'))drawer(false)});
function item(path,title,detail){
  const a=link('','#'+path), span=el('span',title);
  a.className='item';
  span.append(el('small',detail));
  a.append(span,el('span','→','arrow'));
  return a;
}
function card(t){
  return item('topic/'+t.id,t.title,[t.category,t.claims.length+' readings',
    get('saved/'+t.id)&&'Saved',get('done/'+t.id)&&'Read'].filter(Boolean).join(' · '));
}
function trail(t){
  page.append(el('h2','Next questions'));
  for(const id of t.links)page.append(card(topics.get(id)));
}
function external(s,c){
  const url=new URL(s.url);
  if(url.protocol!=='https:'||url.username||url.password)throw Error();
  if(c?.fragment)url.hash=':~:text='+encodeURIComponent(c.fragment).replaceAll('-','%2D');
  return Object.assign(link('Source →',url.href),{target:'_blank',rel:'noopener noreferrer'});
}
function reading(s,c){
  const row=el('div','','row'), b=books.get(s.catalog);
  row.append(external(s,c));
  if(inReader && b){
    const valid=c?.page && c.page<=b.parts.length;
    const params=new URLSearchParams({book:b.id});
    if(valid)params.set('page',c.page);
    row.append(link(valid?'Open page '+c.page:'Open local edition','/?'+params));
    if(c?.fragment && b.format==='epub'){
      const find=btn('Find local passage',async()=>{
        find.disabled=true;
        try{
          const hits=await (await fetch('/search?'+new URLSearchParams({q:c.fragment}))).json();
          const section=hits[b.id]?.[0];
          if(Number.isInteger(section)&&section>=0&&section<b.parts.length){
            params.set('page',section+1);
            location.assign('/?'+params);
            return;
          }
        }catch{}
        find.textContent='No indexed match';
      });
      row.append(find);
    }
    if(c?.page&&!valid)row.append(el('small','Page missing in this copy'));
  }else if(inReader && s.catalog)row.append(el('small','Edition not cached'));
  else row.append(el('small','Online reference'));
  return row;
}
function evidence(c){
  const s=sources.get(c.source), a=el('article');
  a.append(label(s.tradition),el('p',c.body),el('small',c.kind+' · '+c.confidence+' confidence in reading'),
    el('p'),link(s.title,'#source/'+s.id),el('p',c.anchor+(c.line?' · line '+c.line:''),'muted'));
  const row=reading(s,c);
  row.append(link('Citation','#claim/'+c.id));
  a.append(row);
  if(c.lead)a.append(el('p','Research lead · '+c.lead,'muted'));
  return a;
}
function topic(t){
  set('last',t.id);
  page.append(label(t.category+' / '+t.status),el('h1',t.title));
  const actions=el('div','','row');
  for(const [key,on,off] of [['saved/','★ Saved','☆ Save'],['done/','✓ Read','Mark read']]){
    const id=key+t.id;
    const toggle=btn(get(id)?on:off,()=>{
      if(set(id,get(id)?'':'1'))toggle.textContent=get(id)?on:off;
    });
    actions.append(toggle);
  }
  page.append(actions,el('h2','Where readings differ'),el('p',t.tension,'lead'),el('h2','Read in sequence'));
  for(const c of t.claims)page.append(evidence(c));
  const notes=el('textarea'), key='notes/'+t.id;
  notes.value=get(key);
  notes.placeholder='Record your reading…';
  notes.setAttribute('aria-label','Private notes');
  const status=el('small','Only in this browser profile. Never exported.');
  notes.oninput=()=>{status.textContent=set(key,notes.value)?'Saved in this browser profile':'Unsaved'};
  page.append(el('h2','Work with the passages'),el('p',t.exercise),notes,status);
  trail(t);
  if(workspace)researchPanel(t,actions);
}
function source(s){
  page.append(label(s.tradition),el('h1',s.title),el('p',s.language),el('p',s.quality+' · '+s.scope),
    el('p',s.rights,'muted'),reading(s));
  if(s.sha256)page.append(el('small','SHA-256 · '+s.sha256));
  page.append(el('h2','Cited passages'));
  for(const [c,t] of claims.values())if(c.source===s.id)page.append(item('claim/'+c.id,c.anchor,t.title));
}
let workspace=null;
function when(value){return new Date(value).toLocaleString()}
async function editStudy(op,args,destination){
  try{
    const r=await fetch('/study-edit',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({op,revision:workspace.revision,...args})});
    if(!r.ok)throw Error();
    await load();
    if(destination)location.hash=destination;
  }catch{alert('The edit could not be saved. Reload and check for another edit or an unfinished pass.')}
}
function newQuestion(parent=''){
  const form=el('form','','draft-form'), title=el('input'),category=el('input');
  title.placeholder='Your question';title.required=true;title.maxLength=300;
  title.setAttribute('aria-label','New question');
  category.placeholder='Category';category.value=topics.get(parent)?.category||'Inquiry';
  category.maxLength=70;category.required=true;category.setAttribute('aria-label','Question category');
  form.append(title,category,el('button',parent?'Add linked draft':'Create draft'));
  form.onsubmit=e=>{e.preventDefault();editStudy('create',{title:title.value.trim(),category:category.value.trim(),parent},'work')};
  return form;
}
function passControl(id){
  const active=workspace.jobs.find(j=>j.topic===id&&j.status!=='completed');
  if(active)return link('View '+active.status+' pass','#pass/'+active.id);
  const row=el('div','','row'),limit=el('select');
  limit.setAttribute('aria-label','Maximum readings');
  for(let n=topics.has(id)?1:2;n<=5;n++)limit.add(new Option('Up to '+n+' reading'+(n===1?'':'s'),n,false,n===3));
  row.append(limit,btn('Queue pass',()=>editStudy('queue',{topic:id,limit:Number(limit.value)},'work')));
  return row;
}
function researchPanel(t,actions){
  const reviewed=t.status==='reviewed';
  actions.append(btn(reviewed?'Reopen draft':'Mark reviewed',()=>{
    if(confirm(reviewed?'Return this topic to draft?':'Have you checked the passages, edition, rights and comparison? Approve this revision?'))
      editStudy(reviewed?'reopen':'review',{topic:t.id});
  }),link('Add to canvas','#canvas/topic/'+t.id));
  page.append(el('h2','Continue research'),passControl(t.id),newQuestion(t.id));
  for(const q of workspace.questions.filter(q=>q.parent===t.id))page.append(item('work',q.title,'Linked draft'));
  for(const child of topics.values())if(child.links.includes(t.id)&&!t.links.includes(child.id))page.append(card(child));
  for(const j of workspace.jobs.filter(j=>j.topic===t.id))page.append(jobCard(j));
}
function jobCard(j){return item('pass/'+j.id,j.title,j.status+' · '+when(j.updated)+' · '+(j.worker||'Awaiting worker'))}
function workPage(){
  page.append(label('Anchor / Private'),el('h1','Research passes'),newQuestion(),
    el('p','Queue one question at a time. An authorized worker must claim it. Reload to see its progress.','muted'));
  if(workspace.questions.length)page.append(el('h2','Draft questions'));
  for(const q of [...workspace.questions].reverse()){
    const a=el('article');
    a.append(label(q.category),el('strong',q.title),el('p',when(q.created),'muted'));
    if(q.parent)a.append(link('From '+topics.get(q.parent).title,'#topic/'+q.parent));
    if(q.context)appendContext(a,q.context);
    a.append(passControl(q.id));
    page.append(a);
  }
  page.append(el('h2','Passes'));
  for(const j of [...workspace.jobs].reverse())page.append(jobCard(j));
  if(!workspace.jobs.length)page.append(el('p','No passes yet.'));
  page.append(el('h2','Recent activity'));
  for(const h of workspace.history.slice(0,40)){
    const p=el('p',when(h.at)+' · '+h.actor+' · '+h.op+' · revision '+h.revision,'muted');
    if(h.changes.topic&&topics.has(h.changes.topic))p.append(' ',link(topics.get(h.changes.topic).title,'#topic/'+h.changes.topic));
    page.append(p);
  }
}
function appendContext(parent,context){
  parent.append(label('Shared canvas context'));
  if(context.ref)parent.append(link(context.ref,'#'+context.ref));
  for(const edge of context.edges){
    const line=el('p',edge.label+' → ');
    line.append(edge.ref?link(edge.title,'#'+edge.ref):edge.title);
    parent.append(line);
  }
}
function passPage(j){
  page.append(link('← Research passes','#work'),label(j.status+' / '+j.id),el('h1',j.title),
    el('p','Up to '+j.limit+' readings · '+(j.worker||'Awaiting worker')+' · updated '+when(j.updated),'muted'));
  if(j.context)appendContext(page,j.context);
  if(j.reason)page.append(el('p',j.reason));
  if(['failed','running'].includes(j.status))page.append(btn('Resume pass',()=>{
    if(confirm('Return to queue, retaining checkpoints and staged evidence? The current claim will expire.'))editStudy('resume',{job:j.id});
  }));
  if(j.result){
    const r=j.result;
    page.append(el('h2',j.status==='completed'?'Changes applied to draft':'Staged changes'),
      el('p',r.claims.length+' readings · '+r.sources.length+' new edition records · '+r.links.length+' proposed links'));
    if(j.before){
      const old=el('details');
      old.append(el('summary','Before this pass'),el('p',j.before.tension),el('p',j.before.exercise));
      page.append(old);
    }
    page.append(el('p',r.tension,'lead'),el('p',r.exercise));
    for(const c of r.claims){
      const s=r.sources.find(x=>x.id===c.source)||sources.get(c.source);
      const a=el('article');
      a.append(label(s.tradition+' / '+c.kind+' / '+c.confidence),el('p',c.body),el('p',s.title+' · '+c.anchor,'muted'),external(s,c));
      page.append(a);
    }
    for(const id of r.links)if(topics.has(id))page.append(card(topics.get(id)));
  }
  if(topics.has(j.topic))page.append(card(topics.get(j.topic)));
  page.append(el('h2','Checkpoints and history'));
  for(const h of workspace.history.filter(h=>h.changes.id===j.id)){
    page.append(el('p',when(h.at)+' · '+h.actor+' · '+h.op+' · '+(h.changes.progress||h.changes.reason||''),'muted'));
  }
}

function render(){
  if(!topics)return;
  const [route,id]=location.hash.slice(1).split('/');
  page.replaceChildren();
  if(stale)page.append(el('p','Refresh failed. Showing the last index loaded in this tab.'));
  for(const a of $('menu').children){
    if(a.hash===(location.hash||'#home'))a.setAttribute('aria-current','page');
    else a.removeAttribute('aria-current');
  }
  document.body.classList.toggle('drawing',route==='canvas'&&!!workspace);
  if(workspace){
    if(route==='work')return workPage();
    if(route==='canvas')return openBoard(location.hash.slice(8));
    if(route==='pass'){
      const j=workspace.jobs.find(j=>j.id===id);
      if(j)return passPage(j);
    }
  }
  if(route==='topic'&&topics.has(id))return topic(topics.get(id));
  if(route==='source'&&sources.has(id))return source(sources.get(id));
  if(route==='claim'&&claims.has(id)){
    const [c,t]=claims.get(id);
    page.append(label('Passage / '+id),el('h1',c.anchor),evidence(c),card(t));
    if(workspace)page.append(link('Add to canvas','#canvas/claim/'+id));
    const s=sources.get(c.source);
    page.append(el('p',s.language+' · '+s.scope),el('p',s.quality,'muted'));
    return;
  }
  const search=fold(query.value.trim());
  if(route==='sources'){
    page.append(label('Bibliography'),el('h1','Source index'));
    for(const s of sources.values())if(fold(JSON.stringify(s)).includes(search))
      page.append(item('source/'+s.id,s.title,s.tradition+' · '+s.language));
  }else{
    const all=[...topics.values()], last=topics.get(get('last'));
    const category=route==='category'?[...topics.values()].find(t=>encodeURIComponent(t.category)===id)?.category:'';
    page.append(label('Comparative study'),el('h1',category||(route==='saved'?'Saved questions':'Explore a question')));
    if(workspace&&!search)page.append(el('div','','row'));
    if(workspace&&!search)page.lastChild.append(link('Open canvas','#canvas'),link('New question or pass','#work'));
    if(last&&!search&&!category&&route!=='saved'){
      page.append(link('Resume · '+last.title,'#topic/'+last.id));
    }
    page.append(el('p','Compare readings of selected passages. Confidence describes a reading of the text, not the truth of a belief.','muted'));
    const grid=el('div','','grid');
    for(const t of all){
      if(category&&t.category!==category || route==='saved'&&!get('saved/'+t.id))continue;
      if(fold(JSON.stringify([t,...t.claims.map(c=>sources.get(c.source))])).includes(search))grid.append(card(t));
    }
    page.append(grid);
    if(!grid.children.length)page.append(el('p','No matching questions.'));
  }
}
function navigate(){
  query.value='';
  drawer(false);
  render();
  window.scrollTo(0,0);
  page.focus({preventScroll:true});
}
window.onhashchange=navigate;
query.oninput=()=>{
  if(!['#sources','#home'].includes(location.hash))history.replaceState(null,'','#home');
  render();
};
query.onkeydown=e=>{if(e.key==='Enter'){drawer(false);page.focus()}};
function map(rows){
  if(!Array.isArray(rows))throw Error();
  const result=new Map();
  for(const r of rows){
    if(typeof r.id!=='string'||!/^[a-z0-9][a-z0-9-]*$/.test(r.id)||result.has(r.id))throw Error();
    result.set(r.id,r);
  }
  return result;
}
async function load(){
  try{
    let r=await fetch(inReader?'/study-state':'wireframes.json',{cache:'no-store'});
    const hosted=inReader&&r.status!==404;
    if(inReader&&!hosted)r=await fetch('wireframes.json',{cache:'no-store'});
    if(!r.ok)throw Error();
    const payload=await r.json(),data=hosted?payload.graph:payload;
    if(data.version!==1)throw Error();
    const ss=map(data.sources), ts=map(data.topics), cs=new Map();
    for(const s of ss.values())external(s);
    for(const t of ts.values()){
      if(!t.links.every(id=>ts.has(id))||typeof t.category!=='string')throw Error();
      for(const c of map(t.claims).values()){
        if(!ss.has(c.source)||cs.has(c.id))throw Error();
        cs.set(c.id,[c,t]);
      }
    }
    if(inReader){
      try{books=new Map((await (await fetch('/catalog')).json()).map(b=>[b.id,b]))}
      catch{books=new Map()}
    }
    workspace=hosted?payload:null;
    sources=ss;topics=ts;claims=cs;stale=false;
    const cats=new Set([...ts.values()].map(t=>t.category));
    $('menu').replaceChildren(link('All questions','#home'),...[...cats].map(c=>link(c,'#category/'+encodeURIComponent(c))),
      link('Source index','#sources'),link('★ Saved','#saved'));
    if(workspace)$('menu').prepend(link('Canvas','#canvas'),link('Research passes','#work'));
    const drafts=[...ts.values()].filter(t=>t.status==='draft').length;
    $('summary').textContent=ts.size+' questions · '+ss.size+' sources'+(drafts?' · '+drafts+' drafts':'');
    render();
  }catch{
    if(topics){stale=true;render()}
    else page.replaceChildren(el('h1','Study index unavailable'),el('p','Check local storage and reload. No books will be acquired.'),btn('Retry',load));
  }
}
$('refresh').onclick=load;
load();
