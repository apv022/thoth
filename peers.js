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
    if(raw.access){
      const {kind,path}=raw.access;
      if(!['download','lend','reference'].includes(kind)||!/^\/[\w~-][\w./~-]{0,180}$/.test(clean(path,182))||
          path.split('/').some(p=>p==='.'||p==='..')||!peer.origin.startsWith('https://'))throw Error();
      row.access={kind,host:new URL(peer.origin).hostname,url:peer.origin+path};
      if(kind==='download'){
        const media=clean(raw.access.media,4);
        if(!['txt','pdf','epub'].includes(media)||!path.endsWith('.'+media))throw Error();
        Object.assign(row.access,{media,rights:clean(raw.access.rights,100)});
        row.availability='File offered by provider';
      }else row.availability=kind==='lend'?'Borrowing information':'Reference only';
    }
    return row;
  }
  async function fetchPage(peer,q,signal){
    const key=JSON.stringify([peer.origin,q]);
    const cached=cache.get(key);
    if(cached&&cached.until>Date.now())return cached.page;
    const response=await fetch(peer.origin+'/v1/search',{method:'POST',body:JSON.stringify({q,limit:32}),
      credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',signal});
    if(!response.ok||!response.headers.get('content-type')?.startsWith('application/json'))throw Error();
    const reader=response.body.getReader(), decoder=new TextDecoder('utf-8',{fatal:true});
    let bytes=0,text='';
    for(;;){
      const {done,value}=await reader.read();
      if(done)break;
      bytes+=value.length;
      if(bytes>98304){await reader.cancel();throw Error()}
      text+=decoder.decode(value,{stream:true});
    }
    const page=JSON.parse(text+decoder.decode());
    if(page.schema!=='bibliotheca-search/1'||!Array.isArray(page.records)||page.records.length>32)throw Error();
    const rows=page.records.map(r=>record(r,peer));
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
        if(!prev.sources.includes(b.provider))prev.sources.push(b.provider);
        prev.isbn||=b.isbn;prev.doi||=b.doi;
        if(!prev.tags.some(([c,t])=>c===b.tags[0][0]&&t===b.tags[0][1]))prev.tags.push(...b.tags);
      }else{
        group.push({...b,tags:[...b.tags],sources:[b.provider],id:'peer-'+(++sequence)});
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
  function search(peers,q,update){
    stop();
    const controller=active=new AbortController(),pages=[];
    let pending=peers.length,failed=0;
    const timer=setTimeout(()=>controller.abort(),3500);
    peers.forEach(async(peer,i)=>{
      try{pages[i]=await fetchPage(peer,q,controller.signal)}
      catch{failed++}
      if(!--pending)clearTimeout(timer);
      if(controller===active)update(merge(pages,q),pending,failed,
        pages.flatMap((page,index)=>page?.length?[snapshot(peers[index],page)]:[]));
    });
  }
  return {search,stop,clear(){stop();cache.clear()}};
})();
