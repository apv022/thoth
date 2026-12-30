'use strict';
// Only --local-cache serves this code. Never persist queries, actions, URLs,
// image references, source responses or book data. Rebuild inert rows on read.
const LocalCache=(()=>{
  const KEY='bibliotheca:local-metadata:1',TTL=24*60*60*1000,MAX=512*1024;
  const encoder=new TextEncoder();
  let generation=0,timer;
  const fields=['title','author','edition','date','language','format','isbn','doi','provider'];
  const clean=v=>typeof v==='string'&&v.length<=250&&!/[\p{Cc}\p{Cf}\p{Cs}]/u.test(v)?v:'';
  function pick(row){
    const item={};
    for(const k of fields)item[k]=clean(row?.[k]);
    if(!item.title||!item.provider||!/^[a-z][a-z0-9-]{0,19}$/.test(item.format)||
       !/^[a-z]{2,3}(-[a-z0-9]{2,8})?$/.test(item.language)||!/^(\d{4}|undated)$/.test(item.date))return;
    const tags=Array.isArray(row.tags)?row.tags.slice(0,4):[];
    item.tags=tags.map(t=>[clean(t?.[0]),clean(t?.[1])]).filter(([a,b])=>a&&b);
    if(!item.tags.length)item.tags=[['Cached records','General']];
    if(Array.isArray(row.formats))item.formats=row.formats.filter(v=>['epub','pdf','txt'].includes(v)).slice(0,3);
    return item;
  }
  function size(value){return encoder.encode(value).length}
  function read(){
    const raw=localStorage.getItem(KEY);
    if(!raw)return null;
    if(size(raw)>MAX)throw Error();
    const pages=JSON.parse(raw);
    if(!Array.isArray(pages)||pages.length>12)throw Error();
    const now=Date.now();
    return pages.filter(p=>p&&Number.isFinite(p.time)&&p.time<=now&&now-p.time<TTL&&
      /^[a-f0-9]{64}$/.test(p.id)&&Array.isArray(p.rows)&&p.rows.length<=64)
      .map(p=>({id:p.id,time:p.time,rows:p.rows.map(pick).filter(Boolean)}));
  }
  function write(pages){
    if(!pages)return localStorage.removeItem(KEY);
    pages=pages.slice(0,12);
    while(pages.length&&size(JSON.stringify(pages))>MAX)pages.pop();
    localStorage.setItem(KEY,JSON.stringify(pages));
  }
  function rows(pages){
    const ids=new Set(),items=[];
    for(const p of pages||[])for(const b of p.rows){
      const key=JSON.stringify(b);
      if(ids.has(key))continue;
      ids.add(key);
      items.push({...b,id:'cached-'+items.length,metadataOnly:true,parts:[],cached:p.time,
        source:b.provider,availability:'Saved metadata only · search again for current access',
        rights:'File and artwork are not cached.'});
    }
    return items;
  }
  function failure(){
    $('cache-note').textContent='Local storage unavailable. Clear the cache or check browser settings.';
    $('cache-opt').checked=false;
    $('clear-cache').disabled=false;
    $('cached-view').disabled=true;
  }
  function update(){
    clearTimeout(timer);
    try{
      const pages=read();
      if(pages)write(pages);
      const records=rows(pages);
      $('cache-opt').checked=!!pages;
      $('cached-view').textContent='Cached · '+records.length;
      $('cached-view').disabled=!pages;
      $('clear-cache').disabled=!pages?.length;
      $('cache-note').textContent=pages?'Saved in this browser · '+pages.length+' of 12 searches':'Off · no search results saved';
      if(pages?.length)timer=setTimeout(update,Math.max(1,Math.min(...pages.map(p=>p.time+TTL))-Date.now()));
      if(cacheView){
        if(!pages)return switchCatalog(true);
        books=records;populate();filter();
      }
    }catch{failure()}
  }
  async function capture(q,sources,results){
    if(!$('cache-opt').checked||!results.length)return;
    const current=generation;
    try{
      const key=JSON.stringify([q.normalize('NFC').toLowerCase(),sources.map(p=>p.origin).sort()]);
      const digest=await crypto.subtle.digest('SHA-256',encoder.encode(key));
      if(current!==generation)return;
      const id=Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('');
      const pages=read();
      if(!pages)return;
      const page={id,time:Date.now(),rows:results.slice(0,64).map(pick).filter(Boolean)};
      if(page.rows.length)write([page,...pages.filter(p=>p.id!==id)]);
      update();
    }catch{failure()}
  }
  function init(){
    $('views').hidden=false;
    $('catalog-view').hidden=!localBooks.length;
    $('cached-view').hidden=false;
    $('cache-panel').hidden=false;
    $('cached-view').onclick=()=>{if(!cacheView)switchCatalog(false,true)};
    $('cache-opt').onchange=()=>{
      generation++;
      try{write($('cache-opt').checked?[]:null);update()}catch{failure()}
    };
    $('clear-cache').onclick=()=>{
      generation++;
      try{write($('cache-opt').checked?[]:null);update()}catch{failure()}
    };
    window.addEventListener('storage',e=>{if(e.key===KEY||e.key===null){generation++;update()}});
    window.addEventListener('pageshow',e=>{if(e.persisted)update()});
    update();
  }
  function records(){try{return rows(read())}catch{failure();return []}}
  return {init,capture,records};
})();
