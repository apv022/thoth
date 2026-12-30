'use strict';
// Direct browser requests only. Response data can never register another peer.
const PeerSearch=(()=>{
  const cache=new Map();
  let active,sequence=0;
  function clean(value,max=180){
    if(typeof value!=='string'||value.length>max||/[\p{Cc}\p{Cf}\p{Cs}]/u.test(value))throw Error();
    const s=value.normalize('NFC').trim().replace(/ +/g,' ');
    if(!s)throw Error();
    return s;
  }
  const label=s=>clean(s,48).toLowerCase().replace(/^./u,c=>c.toUpperCase());
  function isbn13(value){
    let s=clean(value,24).replace(/[- ]/g,'');
    if(/^\d{9}[\dX]$/i.test(s)&&[...s].reduce((a,c,i)=>a+(10-i)*(c.toUpperCase()==='X'?10:+c),0)%11===0)
      s='978'+s.slice(0,9);
    else if(!/^97[89]\d{10}$/.test(s))throw Error();
    const check=(10-[...s.slice(0,12)].reduce((a,c,i)=>a+c*(i%2?3:1),0)%10)%10;
    if(s.length===13&&+s[12]!==check)throw Error();
    return s.slice(0,12)+check;
  }
  function record(raw,peer){
    const title=clean(raw.title),author=clean(raw.author),edition=clean(raw.edition);
    const language=clean(raw.language,12).toLowerCase(),date=clean(raw.date,10);
    const format=clean(raw.format,20).toLowerCase();
    if(!/^[a-z]{2,3}(-[a-z0-9]{2,8})?$/.test(language)||!/^([0-9]{4}|undated)$/.test(date)||
       !/^[a-z][a-z0-9-]*$/.test(format))throw Error();
    const doi=raw.doi?clean(raw.doi).toLowerCase().replace(/^https:\/\/doi.org\//,''):'';
    if(doi&&!/^10\.\d{4,9}\/[-._;()/:a-z0-9]+$/.test(doi))throw Error();
    const isbn=raw.isbn?isbn13(raw.isbn):'';
    const category=label(raw.category),subject=label(raw.subject);
    const key=JSON.stringify([title.toLowerCase(),author.toLowerCase(),edition.toLowerCase(),language,date,format]);
    const row={key,title,author,edition,language,date,format,doi,isbn,metadataOnly:true,parts:[],
      tags:[[category,subject]],operator:peer.name,provider:peer.name,sources:[peer.name],
      source:peer.origin,rights:'Provider metadata only. No file rights inferred.',availability:'Unknown'};
    // Reject untrusted image hints independently of bibliographic data.
    const art=raw.cover;
    if(art&&typeof art.path==='string'&&/^\/covers\/[A-Za-z0-9_-]{1,80}\.png$/.test(art.path)&&
       typeof art.sha256==='string'&&/^[a-f0-9]{64}$/.test(art.sha256)&&typeof art.rights==='string'){
      try{
        row.art={url:peer.origin+art.path,sha256:art.sha256,rights:clean(art.rights,120),provider:peer.name};
      }catch{/* Fall back to the typeset jacket. */}
    }
    if(raw.access){
      const {kind,path}=raw.access;
      if(!['download','lend','reference'].includes(kind)||!/^\/[\w~-][\w./~-]{0,180}$/.test(clean(path,182))||
          path.split('/').some(p=>p==='.'||p==='..')||(!peer.origin.startsWith('https://')&&!/^http:\/\/127\.0\.0\.1:\d{4,5}$/.test(peer.origin)))throw Error();
      row.access={kind,host:new URL(peer.origin).host,url:peer.origin+path};
      if(kind==='download'){
        const media=clean(raw.access.media,4);
        if(!['txt','pdf','epub'].includes(media)||!path.endsWith('.'+media))throw Error();
        Object.assign(row.access,{media,rights:clean(raw.access.rights,100)});
        if('sha256' in raw.access||'bytes' in raw.access){
          const {sha256,bytes}=raw.access;
          if(typeof sha256!=='string'||!/^[a-f0-9]{64}$/.test(sha256)||!Number.isInteger(bytes)||bytes<1||bytes>8388608)throw Error();
          Object.assign(row.access,{sha256,bytes});
        }else if(!peer.origin.startsWith('https://'))throw Error();
        row.availability='File offered by provider';
      }else row.availability=kind==='lend'?'Borrowing information':'Reference only';
    }
    return row;
  }
  async function json(response,limit){
    if(!response.ok||response.headers.get('content-type')?.split(';')[0].trim()!=='application/json'||
       Number(response.headers.get('content-length'))>limit){
      await response.body?.cancel();
      throw Error();
    }
    const reader=response.body.getReader(), decoder=new TextDecoder('utf-8',{fatal:true});
    let bytes=0,text='';
    try{
      for(;;){
        const {done,value}=await reader.read();
        if(done)break;
        bytes+=value.length;
        if(bytes>limit)throw Error();
        text+=decoder.decode(value,{stream:true});
      }
      return JSON.parse(text+decoder.decode());
    }finally{await reader.cancel().catch(()=>{})}
  }
  async function fetchPage(peer,q,signal,number){
    const key=JSON.stringify([peer.kind,peer.origin,q,number]);
    const cached=cache.get(key);
    if(cached&&cached.until>Date.now())return cached.page;
    let rows;
    if(peer.kind)rows=await PublicCatalog.lookup(peer,q,signal,number);
    else{
      const response=await fetch(peer.origin+'/v1/search',{method:'POST',body:JSON.stringify({q,limit:32}),
        credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',signal});
      const page=await json(response,98304);
      if(page.schema!=='bibliotheca-search/1'||!Array.isArray(page.records)||page.records.length>32)throw Error();
      rows=page.records.map(r=>record(r,peer));
    }
    if(signal.aborted)throw Error();
    if(cache.size>=8)cache.delete(cache.keys().next().value);
    const entry={page:rows,until:Date.now()+30000};
    cache.set(key,entry);
    setTimeout(()=>{if(cache.get(key)===entry)cache.delete(key)},30000);
    return rows;
  }
  function merge(pages,q){
    const map=new Map();
    for(const page of pages)for(const b of page||[]){
      const group=map.get(b.key)||[];
      const prev=group.find(r=>(!r.isbn||!b.isbn||r.isbn===b.isbn)&&(!r.doi||!b.doi||r.doi===b.doi));
      if(prev){
        const sources=[...new Set([...prev.sources,...b.sources])];
        // Keep a download paired with the origin and rights of its own record.
        if(!prev.formats?.length&&prev.access?.kind!=='download'&&(b.formats?.length||b.access?.kind==='download')){
          const {tags,id,art}=prev;
          Object.assign(prev,b,{tags,id,art:b.art||art});
        }
        prev.sources=sources;
        prev.art||=b.art;
        prev.isbn||=b.isbn;prev.doi||=b.doi;
        for(const tag of b.tags)if(!prev.tags.some(([c,t])=>c===tag[0]&&t===tag[1]))prev.tags.push(tag);
      }else{
        group.push({...b,tags:[...b.tags],sources:[...b.sources],id:b.id||'peer-'+(++sequence)});
        map.set(b.key,group);
      }
    }
    const term=q.toLowerCase();
    const score=r=>[r.isbn,r.doi,r.title.toLowerCase()].includes(term)&&term?4:
      term&&r.title.toLowerCase().startsWith(term)?3:term&&r.title.toLowerCase().includes(term)?2:1;
    return [...map.values()].flat().sort((a,b)=>score(b)-score(a)||b.sources.length-a.sources.length||a.title.localeCompare(b.title));
  }
  function snapshot(peer,rows){
    const fields=['title','author','edition','date','language','format','doi','isbn'];
    const records=rows.map(row=>{
      const [category,subject]=row.tags[0];
      const record={category,subject};
      for(const key of fields)if(row[key])record[key]=row[key];
      return record;
    });
    return {schema:'bibliotheca-selected/1',peer,records};
  }
  function stop(){active?.abort();active=null}
  function search(peers,q,update,number=1){
    stop();
    const controller=active=new AbortController(),pages=[],errors=[];
    let next=0,pending=peers.length,failed=0;
    const timer=setTimeout(()=>controller.abort(),peers.some(peer=>peer.kind)?10000:3500);
    controller.signal.addEventListener('abort',()=>clearTimeout(timer),{once:true});
    async function worker(){
      while(controller===active&&next<peers.length){
        const i=next++,peer=peers[i];
        try{
          if(controller.signal.aborted)throw Error();
          pages[i]=await fetchPage(peer,q,controller.signal,number);
        }catch(e){
          failed++;
          errors.push(peer.name+(e?.reason?' · '+e.reason:controller.signal.aborted?' · timed out':''));
        }
        if(!--pending)clearTimeout(timer);
        if(controller===active)update(merge(pages,q),pending,failed,
          pages.flatMap((page,index)=>page?.length&&!peers[index].kind?[snapshot(peers[index],page)]:[]),errors,
          peers.filter((p,i)=>pages[i]?.more));
      }
    }
    for(let i=0;i<Math.min(4,peers.length);i++)worker();
  }
  return {search,stop,json,isbn13,merge,clear(){stop();cache.clear()}};
})();

// Private per-tab peer transfers. Only paths validated in record() reach this code.
const PeerAssets=(()=>{
  const cache=new Map(), waiting=new Map(), controllers=new Set();
  const mime={png:'image/png',txt:'text/plain',pdf:'application/pdf',epub:'application/epub+zip'};
  let running=0;
  async function receive(asset,media,limit){
    const controller=new AbortController();
    controllers.add(controller);
    const timer=setTimeout(()=>controller.abort(),media==='png'?4000:15000);
    try{
      const r=await fetch(asset.url,{credentials:'omit',referrerPolicy:'no-referrer',redirect:'error',
        cache:'no-store',signal:controller.signal});
      if(!r.ok||r.headers.get('content-type')?.split(';')[0].trim()!==mime[media]||
         Number(r.headers.get('content-length'))>limit)throw Error();
      const stream=r.body.getReader(),chunks=[];
      let size=0;
      for(;;){
        const {value,done}=await stream.read();
        if(done)break;
        size+=value.length;
        if(size>limit)throw Error();
        chunks.push(value);
      }
      if(asset.bytes&&size!==asset.bytes)throw Error();
      const blob=new Blob(chunks,{type:mime[media]});
      const bytes=await blob.arrayBuffer();
      const hash=await crypto.subtle.digest('SHA-256',bytes);
      if([...new Uint8Array(hash)].map(x=>x.toString(16).padStart(2,'0')).join('')!==asset.sha256)throw Error();
      const view=new DataView(bytes);
      if(media==='png'&&(view.getUint32(0)!==0x89504e47||view.getUint32(4)!==0x0d0a1a0a||
         view.getUint32(12)!==0x49484452||view.getUint32(16)>480||view.getUint32(20)>720))throw Error();
      if(media==='txt'&&new TextDecoder('utf-8',{fatal:true}).decode(bytes).includes('\0'))throw Error();
      if(media==='pdf'&&new TextDecoder().decode(bytes.slice(0,5))!=='%PDF-')throw Error();
      if(media==='epub'&&(view.getUint32(0)!==0x504b0304||new TextDecoder().decode(bytes.slice(30,58))!=='mimetypeapplication/epub+zip'))throw Error();
      if(controller.signal.aborted)throw Error();
      return blob;
    }finally{
      clearTimeout(timer);controller.abort();controllers.delete(controller);
    }
  }
  function download(asset,control,status){
    control.onclick=async()=>{
      control.disabled=true;
      status.textContent='Checking provider file…';
      try{
        const blob=await receive(asset,asset.media,asset.bytes);
        if(!control.isConnected)return;
        const link=document.createElement('a');
        link.href=URL.createObjectURL(blob);
        link.download=asset.url.split('/').pop();
        link.click();
        setTimeout(()=>URL.revokeObjectURL(link.href),30000);
        status.textContent='Size, type and provider SHA-256 matched.';
      }catch{status.textContent='File unavailable or verification failed. Nothing saved.'}
      finally{control.disabled=false}
    };
  }
  function load(art){
    const key=art.url+'#'+art.sha256;
    const old=cache.get(key);
    if(old&&old.until>Date.now())return old.data;
    if(cache.size>=32)cache.delete(cache.keys().next().value);
    const entry={data:receive(art,'png',131072),until:Date.now()+30000};
    cache.set(key,entry);
    setTimeout(()=>{if(cache.get(key)===entry)cache.delete(key)},30000);
    return entry.data;
  }
  async function draw(el,art){
    if(art.official)return PublicCatalog.cover(el,art);
    const bitmap=await createImageBitmap(await load(art));
    try{
      if(!el.isConnected||!document.getElementById('peer-covers').checked)return;
      const canvas=document.createElement('canvas');
      canvas.width=240;canvas.height=360;
      const ctx=canvas.getContext('2d');
      const scale=Math.min(240/bitmap.width,360/bitmap.height);
      const w=bitmap.width*scale,h=bitmap.height*scale;
      ctx.fillStyle='#252525';ctx.fillRect(0,0,240,360);
      ctx.drawImage(bitmap,(240-w)/2,(360-h)/2,w,h);
      el.append(canvas);
      el.classList.add('illustrated');
      el.dataset.art='provider';
    }finally{bitmap.close()}
  }
  function pump(){
    while(waiting.size&&running<3){
      const [el,art]=waiting.entries().next().value;
      waiting.delete(el);
      if(!el.isConnected)continue;
      const rect=el.getBoundingClientRect();
      if(rect.bottom<=0||rect.top>=innerHeight)continue;
      observer.unobserve(el);running++;
      draw(el,art).catch(()=>{el.dataset.art='unavailable'}).finally(()=>{running--;pump()});
    }
  }
  const refs=new WeakMap();
  const observer=typeof IntersectionObserver==='undefined'?null:new IntersectionObserver(entries=>{
    for(const {target,isIntersecting} of entries){
      if(isIntersecting&&target.isConnected&&refs.has(target))waiting.set(target,refs.get(target));
      else waiting.delete(target);
    }
    pump();
  });
  function watch(el,art){refs.set(el,art);observer?.observe(el)}
  function discard(el){
    if(refs.get(el)?.official)PublicCatalog.discard(el);
    waiting.delete(el);refs.delete(el);observer?.unobserve(el);
  }
  function clear(){
    observer?.disconnect();waiting.clear();cache.clear();
    if(typeof PublicCatalog!=='undefined')PublicCatalog.clear();
    for(const c of controllers)c.abort();
  }
  return {watch,discard,clear,download};
})();
