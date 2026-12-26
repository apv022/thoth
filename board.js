'use strict';
// A personal layout over read-only references. All coordinates are in world units.
async function openBoard(reference){
  const wrap=el('section','','board');
  page.append(wrap);
  let board;
  try{
    const r=await fetch('/study-board',{cache:'no-store'});
    if(!r.ok)throw Error();
    board=await r.json();
  }catch{wrap.append(el('p','Canvas unavailable. Reload the local index.'));return}
  if(!wrap.isConnected)return;
  let {revision,...model}=board;
  let selected=null, edit=false, scale=1, x=0,y=0, gesture=null,lastTap=null;
  let saving=false, pending=false, blocked=false;
  const past=[], future=[], pointers=new Map(), W=180,H=86;
  function svg(tag,attrs={},value=''){
    const e=document.createElementNS('http://www.w3.org/2000/svg',tag);
    for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);
    e.textContent=value;
    return e;
  }
  const surface=svg('svg',{id:'surface',role:'group','aria-label':'Wireframe canvas'});
  const scene=svg('g'), defs=svg('defs'), marker=svg('marker',{id:'tip',viewBox:'0 0 10 10',refX:9,refY:5,markerWidth:6,markerHeight:6,orient:'auto-start-reverse'});
  marker.append(svg('path',{d:'M0 0L10 5L0 10Z',fill:'#d6c49e'}));defs.append(marker);
  surface.append(defs,scene);
  const status=el('small','Saved on Anchor'),tools=el('div','','row tools'), inspector=el('div','','inspector');
  status.setAttribute('role','status');
  const mode=btn('Edit',()=>{edit=!edit;renderBoard()});
  const addBtn=btn('Add',()=>{edit=true;add(center())});
  const undo=btn('Undo',()=>restore(past,future)),redo=btn('Redo',()=>restore(future,past));
  const zoom=el('small');
  const picker=el('select');picker.setAttribute('aria-label','Select box');
  picker.onchange=()=>{selected=picker.value;const n=node(selected);if(n)focusBox(n);renderBoard()};
  const home=btn('Fit',fit);
  const controls=el('div','','row tools');
  tools.append(mode,addBtn,undo,redo,btn('−',()=>zoomTo(scale/1.25)),zoom,btn('+',()=>zoomTo(scale*1.25)),home);
  controls.append(picker,status);
  const hint=el('p','','muted');
  const head=el('div','','row');
  head.append(link('← Questions','#home'),label('Personal canvas'),
    link('View generated research maps →',reference?.startsWith('topic/')?'#map/'+reference.slice(6):'#map'));
  const shell=el('div','','canvas-shell'),area=el('div','','canvas-area');
  area.append(surface,controls,hint);
  shell.append(area,inspector);
  wrap.append(head,tools,shell);
  function node(id){return model.nodes.find(n=>n.id===id)}
  function rect(){return surface.getBoundingClientRect()}
  function screen(e){const r=rect();return {x:e.clientX-r.left,y:e.clientY-r.top}}
  function world(p){return {x:(p.x-x)/scale,y:(p.y-y)/scale}}
  function center(){return world({x:rect().width/2,y:rect().height/2})}
  function transform(){
    scene.setAttribute('transform','translate('+x+' '+y+') scale('+scale+')');
    zoom.textContent=Math.round(scale*100)+'%';
  }
  function zoomTo(value,anchor={x:rect().width/2,y:rect().height/2},fixed=world(anchor)){
    scale=Math.max(.15,Math.min(3,value));
    x=anchor.x-fixed.x*scale;y=anchor.y-fixed.y*scale;transform();
  }
  function focusBox(n){zoomTo(Math.max(scale,.75),undefined,n)}
  function fit(){
    if(!model.nodes.length){x=y=0;scale=1;transform();return}
    const xs=model.nodes.map(n=>n.x),ys=model.nodes.map(n=>n.y);
    const l=Math.min(...xs),r=Math.max(...xs),t=Math.min(...ys),b=Math.max(...ys);
    zoomTo(Math.min(1,rect().width/(r-l+W+54),rect().height/(b-t+H+54)),undefined,{x:(l+r)/2,y:(t+b)/2});
  }
  function snapshot(){return JSON.stringify(model)}
  function restore(from,to){
    if(!from.length||blocked||!edit)return;
    to.push(snapshot());model=JSON.parse(from.pop());selected=null;renderBoard();save();
  }
  function commit(before,redraw=true){
    if(snapshot()===before)return;
    past.push(before);if(past.length>60)past.shift();
    future.length=0;
    if(redraw)renderBoard();else draw();
    save();
  }
  async function save(){
    if(blocked)return;
    pending=true;
    if(saving)return;
    saving=true;
    status.textContent='Saving…';
    try{
      while(pending){
        pending=false;
        const response=await fetch('/study-edit',{method:'POST',headers:{'Content-Type':'application/json'},
          keepalive:snapshot().length<12000,body:JSON.stringify({op:'save',revision,board:model})});
        if(!response.ok)throw Error();
        revision=(await response.json()).revision;
      }
      status.textContent='Saved · revision '+revision;
    }catch{
      blocked=true;edit=false;
      status.textContent='Not saved. Another edit or connection problem.';
      controls.append(btn('Download my layout',()=>{
        const a=link('',URL.createObjectURL(new Blob([snapshot()],{type:'application/json'})));
        a.download='private-canvas.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
      }),btn('Reload saved',()=>{if(confirm('Discard this unsaved layout and reload?'))render()}));
      renderBoard();
    }finally{saving=false}
  }
  function add(p,ref=''){
    if(blocked||model.nodes.length>=300)return;
    const before=snapshot(),id='b-'+Array.from(crypto.getRandomValues(new Uint32Array(2)),n=>n.toString(16)).join('');
    const [kind,key]=ref.split('/');
    const title=(kind==='topic'?topics.get(key)?.title:claims.get(key)?.[0].anchor)||'New idea';
    while(model.nodes.some(n=>Math.abs(n.x-p.x)<25&&Math.abs(n.y-p.y)<25)){p.x+=30;p.y+=42}
    model.nodes.push({id,x:Math.round(p.x),y:Math.round(p.y),title:title.slice(0,140),notes:'',ref});
    selected=id;commit(before);
  }
  function connect(from,to){
    if(!to||!node(to)||from===to||model.edges.some(e=>e.from===from&&e.to===to))return;
    const before=snapshot();
    model.edges.push({from,to,label:'relates to'});selected=from;commit(before);
  }
  function cut(s,n){return s.length>n?s.slice(0,n-1)+'…':s}
  function draw(){
    scene.replaceChildren();
    undo.disabled=!edit||!past.length;redo.disabled=!edit||!future.length;
    for(const e of model.edges){
      const a=node(e.from),b=node(e.to);
      const dx=b.x-a.x,dy=b.y-a.y;
      const f=Math.min(.46,1/Math.max(Math.abs(dx)/(W/2+4),Math.abs(dy)/(H/2+4)));
      const mid={x:(a.x+b.x)/2,y:(a.y+b.y)/2};
      scene.append(svg('line',{x1:a.x+dx*f,y1:a.y+dy*f,x2:b.x-dx*f,y2:b.y-dy*f,'marker-end':'url(#tip)'}));
      scene.append(svg('text',{x:mid.x,y:mid.y-8,class:'edge-label'},cut(e.label,23)));
    }
    if(gesture?.type==='wire'){
      const a=node(gesture.id);
      scene.append(svg('line',{x1:a.x+W/2,y1:a.y,x2:gesture.at.x,y2:gesture.at.y,'stroke-dasharray':'5 4'}));
    }
    for(const n of model.nodes){
      const g=svg('g',{'data-node':n.id,transform:'translate('+n.x+' '+n.y+')',class:n.id===selected?'box active':'box'});
      g.append(svg('rect',{x:-W/2,y:-H/2,width:W,height:H,rx:12}));
      g.append(svg('text',{x:-74,y:-21,class:'kind'},n.ref?n.ref.split('/')[0].toUpperCase():'IDEA'));
      g.append(svg('text',{x:-74,y:1},cut(n.title||'Untitled',18)));
      g.append(svg('text',{x:-74,y:23,class:'preview'},cut(n.notes.split('\n')[0],21)));
      if(edit){
        g.append(svg('circle',{cx:W/2,cy:0,r:9,class:'port'}));
        g.append(svg('circle',{cx:W/2,cy:0,r:22,'data-port':'1',fill:'transparent'}));
      }
      scene.append(g);
    }
    transform();
  }
  function input(parent,title,obj,key,max,multi=false){
    const field=el(multi?'textarea':'input'),lbl=el('label',title);
    field.value=obj[key];field.maxLength=max;field.readOnly=!edit;
    field.oninput=()=>{const before=snapshot();obj[key]=field.value;commit(before,false)};
    field.onchange=()=>{if(key==='title')fillPicker()};
    lbl.append(field);parent.append(lbl);
  }
  function fillPicker(){
    picker.replaceChildren(new Option('Select box ('+model.nodes.length+')',''),...model.nodes.map(n=>new Option(n.title||'Untitled',n.id)));
    picker.value=selected||'';
  }
  function renderBoard(){
    mode.textContent=edit?'View':'Edit';
    mode.disabled=addBtn.disabled=blocked;
    hint.textContent=edit?'Double-tap empty space to add. Drag a box to move it or its gold handle to another box to connect.':'View mode · Drag to pan, pinch to zoom. Choose Edit to arrange boxes.';
    fillPicker();draw();inspector.replaceChildren();
    const n=node(selected);
    if(!n){
      inspector.append(label('Your layout'),el('p','Add an idea or open a question or citation and choose Add to canvas. Boxes never change the cited evidence.','muted'));
      return;
    }
    if(n.ref)inspector.append(link('Open '+n.ref.split('/')[0]+' →','#'+n.ref));
    input(inspector,'Title',n,'title',140);input(inspector,'Personal notes',n,'notes',4000,true);
    if(edit){
      const target=el('select');
      target.setAttribute('aria-label','Link target');
      for(const other of model.nodes)if(other!==n)target.add(new Option(other.title||'Untitled',other.id));
      const row=el('div','','row');
      row.append(target,btn('Link',()=>connect(n.id,target.value)));
      if(target.options.length)inspector.append(row);
    }
    for(const edge of model.edges.filter(e=>e.from===n.id)){
      const row=el('div','','edge-entry');
      input(row,'→ '+node(edge.to).title,edge,'label',80);
      if(edit)row.append(btn('Unlink',()=>{
        if(confirm('Remove this connection?')){const before=snapshot();model.edges.splice(model.edges.indexOf(edge),1);commit(before)}
      }));
      inspector.append(row);
    }
    if(edit)inspector.append(btn('Draft from box',()=>{
      if(saving||blocked){alert('Wait for the canvas to save first.');return}
      if(confirm('Create a research draft with this title, citation reference and outgoing links including their labels and destination titles? Queuing it will share those fields with a worker. Notes stay private.'))
        editStudy('share',{box:n.id,canvasRevision:revision},'work');
    }));
    if(edit)inspector.append(btn('Delete box',()=>{
      if(!confirm('Remove this box and its links?'))return;
      const before=snapshot();model.nodes=model.nodes.filter(b=>b!==n);
      model.edges=model.edges.filter(e=>e.from!==n.id&&e.to!==n.id);selected=null;commit(before);
    }));
  }
  const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
  const midpoint=(a,b)=>({x:(a.x+b.x)/2,y:(a.y+b.y)/2});
  function cancel(){
    if(gesture?.type==='move')Object.assign(node(gesture.id),gesture.original);
    gesture=lastTap=null;draw();
  }
  surface.onpointerdown=e=>{
    if(e.button!==0)return;
    surface.setPointerCapture(e.pointerId);
    const start=screen(e);pointers.set(e.pointerId,start);
    if(pointers.size>=2){
      cancel();
      const [a,b]=pointers.values();
      gesture={type:'pinch',scale,d:Math.max(1,distance(a,b)),fixed:world(midpoint(a,b))};return;
    }
    const id=e.target.closest('[data-node]')?.dataset.node,n=node(id);
    const type=edit&&n?(e.target.dataset.port?'wire':'move'):'pan';
    gesture={type,id,start,at:world(start),original:n&&{x:n.x,y:n.y},x,y,before:snapshot(),moved:false};
  };
  surface.onpointermove=e=>{
    if(!pointers.has(e.pointerId))return;
    const p=screen(e);pointers.set(e.pointerId,p);
    const g=gesture;if(!g)return;
    if(g.type==='pinch'){
      const [a,b]=pointers.values();
      if(b)zoomTo(g.scale*distance(a,b)/g.d,midpoint(a,b),g.fixed);
      return;
    }
    if(distance(p,g.start)>5)g.moved=true;
    if(!g.moved)return;
    const dx=p.x-g.start.x,dy=p.y-g.start.y;
    if(g.type==='pan'){x=g.x+dx;y=g.y+dy;transform();return}
    if(g.type==='wire')g.at=world(p);
    else Object.assign(node(g.id),{x:Math.round(g.original.x+dx/scale),y:Math.round(g.original.y+dy/scale)});
    draw();
  };
  surface.onpointerup=e=>{
    if(!pointers.delete(e.pointerId))return;
    const g=gesture;gesture=null;
    if(!g||g.type==='pinch')return;
    const p=screen(e),w=world(p);
    if(g.type==='wire'){
      const dest=[...model.nodes].reverse().find(n=>Math.abs(n.x-w.x)<=W/2+8&&Math.abs(n.y-w.y)<=H/2+8);
      connect(g.id,dest?.id);draw();lastTap=null;return;
    }
    if(g.id)selected=g.id;
    if(g.moved){lastTap=null;if(g.type==='move')commit(g.before);return}
    if(!g.id){
      selected=null;
      if(edit&&lastTap&&performance.now()-lastTap.at<380&&distance(lastTap.p,p)<22){
        lastTap=null;add(w);return;
      }
      lastTap={p,at:performance.now()};
    }else lastTap=null;
    renderBoard();
  };
  surface.onpointercancel=e=>{pointers.delete(e.pointerId);cancel()};
  surface.onwheel=e=>{
    if(!e.ctrlKey&&!e.metaKey)return;
    e.preventDefault();zoomTo(scale*Math.exp(-e.deltaY/350),screen(e));
  };
  if(reference&&(/^(topic|claim)\//.test(reference))){
    const [kind,id]=reference.split('/');
    history.replaceState(null,'','#canvas');
    if((kind==='topic'?topics:claims).has(id)){edit=true;add(center(),reference)}
  }
  renderBoard();fit();
}
