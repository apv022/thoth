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
  const viewMap=link('View wireframe →','#map/'+t.id);
  viewMap.className='map-primary';
  actions.append(viewMap);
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
  }),link('Add topic to personal canvas','#canvas/topic/'+t.id));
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


// Generated evidence maps are read-only views of the study index.
// Personal board coordinates, notes and permissions are never read or modified here.
function researchMapModel(t, ts, ss, readingStart=0, relatedStart=0, mobile=false){
  const limit=12, W=mobile?420:1240;
  const readings=t.claims.slice(readingStart,readingStart+limit);
  const relatedIds=[...new Set([...t.links,...[...ts.values()].filter(v=>v.links.includes(t.id)).map(v=>v.id)])];
  const related=relatedIds.slice(relatedStart,relatedStart+limit);
  const root={id:'topic',kind:'topic',title:t.title,detail:t.category+' · '+t.status,
    x:mobile?40:46,y:mobile?32:40+Math.max(0,(readings.length-1)*145/2),
    w:mobile?340:290,h:140,data:t};
  const nodes=[root],edges=[],editions=new Map();
  let nextY=198;
  for(const [i,c] of readings.entries()){
    const claim={id:'claim/'+c.id,kind:'claim',title:c.body,
      detail:(readingStart+i+1)+'. '+c.kind+' · '+c.confidence+' confidence',
      x:mobile?40:410,y:mobile?nextY:40+i*145,w:mobile?340:360,h:128,data:c};
    nodes.push(claim);
    edges.push({from:root.id,to:claim.id,label:'Reading',route:mobile?'left':'across'});
    if(mobile)nextY+=150;
    if(!editions.has(c.source)){
      const s=ss.get(c.source),source={id:'source/'+s.id,kind:'source',title:s.title,
        detail:s.tradition,x:mobile?60:846,y:mobile?nextY:claim.y,w:mobile?320:350,h:128,data:s};
      editions.set(c.source,source);nodes.push(source);
      if(mobile)nextY+=155;
    }
    edges.push({from:claim.id,to:editions.get(c.source).id,label:'Cites',route:mobile?'right':'across'});
  }
  const evidenceBottom=Math.max(...nodes.map(n=>n.y+n.h)),relatedY=evidenceBottom+108;
  const columns=mobile?2:4, relatedW=mobile?180:270, gap=mobile?12:24;
  for(const [i,id] of related.entries()){
    const v=ts.get(id),out=t.links.includes(id),incoming=v.links.includes(t.id);
    const relation=out&&incoming?'Links both ways':out?'Linked question':'Links to this topic';
    const row=Math.floor(i/columns),col=i%columns,count=Math.min(columns,related.length-row*columns);
    const left=(W-(count*relatedW+(count-1)*gap))/2;
    const n={id:'related/'+id,kind:'related',title:v.title,detail:relation,
      x:left+col*(relatedW+gap),y:relatedY+row*150,w:relatedW,h:124,data:v};
    nodes.push(n);
    edges.push({from:out?root.id:n.id,to:out?n.id:root.id,label:relation,route:'related',both:out&&incoming});
  }
  const height=Math.max(395,...nodes.map(n=>n.y+n.h+35));
  return {nodes,edges,width:W,height,readingTotal:t.claims.length,relatedTotal:relatedIds.length,limit,mobile,relatedY};
}

function researchMapInitialScale(width,modelWidth){
  // Width controls the readable starting size, never total graph height.
  // A large topic can be panned. Fit all is an explicit overview.
  return Math.max(.86,Math.min(1.08,width/modelWidth));
}

function researchMap(t){
  const wrap=el('section','','research-map');
  page.append(wrap);
  if(!t){wrap.append(el('h1','Research maps'),el('p','Import a study graph to view its evidence maps.'));return}
  set('last',t.id);
  const head=el('div','','row'),picker=el('select');
  picker.setAttribute('aria-label','Choose a research map');
  for(const v of topics.values())picker.add(new Option(v.category+' · '+v.title,v.id,false,v.id===t.id));
  picker.onchange=()=>{location.hash='map/'+picker.value};
  head.append(link('← Read question','#topic/'+t.id),picker);
  if(workspace)head.append(link('Personal canvas','#canvas'));
  wrap.append(head,label('Generated research map · '+t.status),el('h1',t.title),
    el('p','Select a box to read it in full. Pan the diagram to explore related questions; Fit all gives an overview. Your personal canvas is separate.','muted'));
  let ro=0,lo=0,scale=1,model,selected='topic',first=true;
  const diagramSummary=el('p','','muted map-legend');
  const controls=el('div','','row map-controls'),readingPager=el('div','','row map-pager'),relatedPager=el('div','','row map-pager');
  const scaleText=el('small'),viewport=el('div','','map-viewport'),sizer=el('div','','map-sizer'),scene=el('div','','map-scene');
  viewport.tabIndex=0;viewport.setAttribute('role','group');viewport.setAttribute('aria-label','Generated research diagram. Arrow keys pan; plus and minus zoom; Home fits.');
  viewport.append(sizer);sizer.append(scene);
  const shell=el('div','','map-shell'),dialog=el('dialog','','map-detail-dialog'),inspector=el('div','','map-detail-body');
  const modalHead=el('div','','map-detail-head'),modalTitle=el('h2','Map details'),closeModal=btn('Close ×',()=>dialog.close());
  modalTitle.id='map-detail-title';dialog.setAttribute('aria-labelledby',modalTitle.id);
  closeModal.setAttribute('aria-label','Close map details');modalHead.append(modalTitle,closeModal);
  dialog.append(modalHead,inspector);shell.append(viewport);
  let opener=null;
  dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close()});
  dialog.addEventListener('close',()=>{if(opener?.isConnected)opener.focus({preventScroll:true})});
  function svg(tag,attrs={}){
    const e=document.createElementNS('http://www.w3.org/2000/svg',tag);
    for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);
    return e;
  }
  function zoom(value,preserve=true){
    const prev=scale, oldLeft=Math.max(0,(viewport.clientWidth-model.width*prev)/2);
    const cx=viewport.scrollLeft+viewport.clientWidth/2-oldLeft,cy=viewport.scrollTop+viewport.clientHeight/2;
    scale=Math.max(.15,Math.min(2,value));
    const newLeft=Math.max(0,(viewport.clientWidth-model.width*scale)/2);
    scene.style.transform='scale('+scale+')';scene.style.left=newLeft+'px';
    sizer.style.width=Math.ceil(Math.max(viewport.clientWidth,model.width*scale))+'px';sizer.style.height=Math.ceil(model.height*scale)+'px';
    scaleText.textContent=Math.round(scale*100)+'%';
    if(preserve){viewport.scrollLeft=cx*scale/prev+newLeft-viewport.clientWidth/2;viewport.scrollTop=cy*scale/prev-viewport.clientHeight/2}
  }
  function fit(){
    zoom(Math.min(1,viewport.clientWidth/model.width,viewport.clientHeight/model.height),false);
    viewport.scrollLeft=0;viewport.scrollTop=0;
  }
  controls.append(btn('−',()=>zoom(scale/1.2)),scaleText,btn('+',()=>zoom(scale*1.2)),btn('Fit all',fit),btn('Actual size',()=>zoom(1)),btn('Reset view',()=>{zoom(researchMapInitialScale(viewport.clientWidth,model.width),false);viewport.scrollLeft=0;viewport.scrollTop=0}),btn('Export visible design',()=>{
    const exportModel=model.mobile?researchMapModel(t,topics,sources,ro,lo,false):model;
    const ids=new Map(exportModel.nodes.map((n,i)=>[n.id,i+1]));
    const design={name:('research-'+t.id).slice(0,64),boxes:exportModel.nodes.map(n=>({
      id:ids.get(n.id),x:n.x,y:n.y,width:n.w,height:n.h,
      note:(n.detail+'\n'+n.title+(n.kind==='claim'?'\n'+n.data.anchor+'\n'+sources.get(n.data.source).url:
        n.kind==='source'?'\n'+n.data.url:'')).slice(0,2000)
    })),links:exportModel.edges.flatMap(e=>[{from:ids.get(e.from),to:ids.get(e.to)},...(e.both?[{from:ids.get(e.to),to:ids.get(e.from)}]:[])])};
    const url=URL.createObjectURL(new Blob([JSON.stringify(design,null,2)+'\n'],{type:'application/json'}));
    const download=link('',url);download.download=design.name+'.json';download.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  }));
  wrap.append(controls,diagramSummary,readingPager,relatedPager,shell,dialog);
  function show(node,button){
    selected=node.id;opener=button;
    for(const b of scene.querySelectorAll('.map-node'))b.setAttribute('aria-pressed',String(b.dataset.id===selected));
    modalTitle.textContent=node.kind==='claim'?'Cited finding':node.kind==='source'?'Source edition':node.kind==='related'?'Related question':'Research question';
    inspector.replaceChildren();
    const v=node.data;
    if(node.kind==='claim'){
      const s=sources.get(v.source);
      inspector.append(el('strong',v.body),el('p',v.kind+' · '+v.confidence+' confidence','muted'),
        el('p',s.title+' · '+v.anchor+(v.line?' · line '+v.line:'')+(v.page?' · page '+v.page:''),'muted'),
        reading(s,v),link('Open full reading →','#claim/'+v.id));
      if(v.lead)inspector.append(el('p','Research lead · '+v.lead,'muted'));
    }else if(node.kind==='source'){
      inspector.append(el('strong',v.title),el('p',v.tradition+' · '+v.language,'muted'),
        el('p',v.scope),el('p',v.quality,'muted'),el('p',v.rights,'muted'),reading(v),link('All cited passages →','#source/'+v.id));
    }else if(node.kind==='related'){
      inspector.append(el('strong',v.title),el('p',node.detail+' · '+v.category,'muted'),
        link('View this wireframe →','#map/'+v.id),el('p'),link('Read this question','#topic/'+v.id));
    }else{
      inspector.append(el('strong',v.title),el('h3','Where readings differ'),el('p',v.tension),
        el('h3','Study exercise'),el('p',v.exercise),link('Read topic →','#topic/'+v.id));
    }
    if(!dialog.open)dialog.showModal();
    inspector.scrollTop=0;closeModal.focus({preventScroll:true});
  }
  function draw(){
    model=researchMapModel(t,topics,sources,ro,lo,viewport.clientWidth<640);
    diagramSummary.textContent=model.readingTotal+' findings · '+new Set(t.claims.map(c=>c.source)).size+' editions · '+model.relatedTotal+' related questions. Solid arrows: topic → reading → source. Muted arrows: actual question links.';
    scene.replaceChildren();scene.style.width=model.width+'px';scene.style.height=model.height+'px';
    const edges=svg('svg',{class:'map-edges',viewBox:'0 0 '+model.width+' '+model.height,
      width:model.width,height:model.height,'aria-hidden':'true'});
    const defs=svg('defs'),marker=svg('marker',{id:'map-tip',viewBox:'0 0 10 10',refX:9,refY:5,
      markerWidth:6,markerHeight:6,orient:'auto-start-reverse'});
    marker.append(svg('path',{d:'M0 0L10 5L0 10Z',fill:'#b8b8b8',stroke:'none'}));defs.append(marker);edges.append(defs);
    const nodes=new Map(model.nodes.map(n=>[n.id,n]));
    for(const e of model.edges){
      const a=nodes.get(e.from),b=nodes.get(e.to);
      let d;
      if(e.route==='related'){
        const root=a.kind==='topic'?a:b,n=a.kind==='topic'?b:a;
        const ry=root.y+root.h/2,nx=n.x+n.w/2,top=n.y-24,gutter=model.mobile?9:20;
        d=a.kind==='topic'
          ? 'M'+root.x+' '+ry+' H'+gutter+' V'+top+' H'+nx+' V'+n.y
          : 'M'+nx+' '+n.y+' V'+top+' H'+gutter+' V'+ry+' H'+root.x;
      }else if(e.route==='left'){
        const ay=a.y+a.h/2,by=b.y+b.h/2;
        d='M'+a.x+' '+ay+' H20 V'+by+' H'+b.x;
      }else if(e.route==='right'){
        const ay=a.y+a.h/2,by=b.y+b.h/2;
        d='M'+(a.x+a.w)+' '+ay+' H400 V'+by+' H'+(b.x+b.w);
      }else{
        const ax=a.x+a.w,ay=a.y+a.h/2,by=b.y+b.h/2,mx=(ax+b.x)/2;
        d='M'+ax+' '+ay+' H'+mx+' V'+by+' H'+b.x;
      }
      const p=svg('path',{d,fill:'none',stroke:e.route==='related'?'#888':'#c0c0c0','stroke-width':'1.8',
        'marker-end':'url(#map-tip)'});
      if(e.both)p.setAttribute('marker-start','url(#map-tip)');
      const title=svg('title');title.textContent=e.label; p.append(title);edges.append(p);
    }
    scene.append(edges);
    for(const n of model.nodes){
      const b=el('button','','map-node map-'+n.kind);b.dataset.id=n.id;
      b.style.left=n.x+'px';b.style.top=n.y+'px';b.style.width=n.w+'px';b.style.height=n.h+'px';
      b.setAttribute('aria-label',n.detail+': '+n.title);b.title=n.title;
      b.append(el('small',n.detail),el('span',n.title));
      b.setAttribute('aria-haspopup','dialog');b.setAttribute('aria-pressed',String(n.id===selected));
      b.onclick=()=>show(n,b);
      scene.append(b);
    }
    // No details overlay until a person selects a box.
    function pager(target,total,offset,name,move){
      target.replaceChildren();
      if(total<=model.limit)return;
      const previous=btn('Previous '+name,()=>move(Math.max(0,offset-model.limit)));
      const next=btn('Next '+name,()=>move(offset+model.limit));
      previous.disabled=offset===0;next.disabled=offset+model.limit>=total;
      target.append(previous,el('small',(offset+1)+'–'+Math.min(total,offset+model.limit)+' of '+total+' '+name),next);
    }
    pager(readingPager,model.readingTotal,ro,'readings',n=>{ro=n;selected='topic';draw()});
    pager(relatedPager,model.relatedTotal,lo,'related questions',n=>{lo=n;selected='topic';draw()});
    if(first){first=false;requestAnimationFrame(()=>{if(viewport.isConnected){
      zoom(researchMapInitialScale(viewport.clientWidth,model.width),false);
      viewport.scrollLeft=0;viewport.scrollTop=0;
    }})}else zoom(scale,false);
  }
  viewport.addEventListener('keydown',e=>{
    if(e.target!==viewport)return;
    const shifts={ArrowUp:[0,-85],ArrowDown:[0,85],ArrowLeft:[-85,0],ArrowRight:[85,0]};
    if(shifts[e.key]){e.preventDefault();viewport.scrollLeft+=shifts[e.key][0];viewport.scrollTop+=shifts[e.key][1]}
    else if(['+','=','-','Home'].includes(e.key)){e.preventDefault();if(e.key==='Home')fit();else zoom(scale*(e.key==='-'?1/1.2:1.2))}
  });
  viewport.addEventListener('wheel',e=>{if(e.ctrlKey){e.preventDefault();zoom(scale*(e.deltaY>0?1/1.12:1.12))}},{passive:false});
  // Single-finger swipes remain native scrolling; a two-finger gesture zooms the map.
  let pinch=null;
  const distance=e=>Math.hypot(e.touches[0].clientX-e.touches[1].clientX,e.touches[0].clientY-e.touches[1].clientY);
  viewport.addEventListener('touchstart',e=>{if(e.touches.length===2)pinch={d:Math.max(1,distance(e)),scale}},{passive:true});
  viewport.addEventListener('touchmove',e=>{if(pinch&&e.touches.length===2){e.preventDefault();zoom(pinch.scale*distance(e)/pinch.d)}},{passive:false});
  for(const type of ['touchend','touchcancel'])viewport.addEventListener(type,()=>{pinch=null},{passive:true});
  let drag=null;
  viewport.addEventListener('pointerdown',e=>{
    if(e.pointerType==='touch'||e.button!==0||e.target.closest('button'))return;
    drag={id:e.pointerId,x:e.clientX,y:e.clientY,l:viewport.scrollLeft,t:viewport.scrollTop};
    viewport.setPointerCapture(e.pointerId);viewport.classList.add('panning');
  });
  viewport.addEventListener('pointermove',e=>{if(drag?.id===e.pointerId){viewport.scrollLeft=drag.l-(e.clientX-drag.x);viewport.scrollTop=drag.t-(e.clientY-drag.y)}});
  for(const type of ['pointerup','pointercancel','lostpointercapture'])viewport.addEventListener(type,()=>{drag=null;viewport.classList.remove('panning')});
  draw();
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
  document.body.classList.toggle('drawing',(route==='canvas'&&!!workspace)||route==='map');
  if(route==='map')return researchMap(topics.get(id)||topics.get(get('last'))||topics.values().next().value);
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
    page.append(link('View wireframe','#map/'+t.id));
    if(workspace)page.append(link('Add reading to personal canvas','#canvas/claim/'+id));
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
    if(!search){
      const shortcuts=el('div','','row');
      if(inReader)shortcuts.append(link('Study guides','/guides.html'));
      shortcuts.append(link('Research maps','#map'));
      if(workspace)shortcuts.append(link('Personal canvas','#canvas'),link('New question or pass','#work'));
      page.append(shortcuts);
    }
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
      link('Research maps','#map'),link('Source index','#sources'),link('★ Saved','#saved'));
    if(workspace)$('menu').prepend(link('Personal canvas','#canvas'),link('Research passes','#work'));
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
