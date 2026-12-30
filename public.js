'use strict';
// Loaded only by the standalone web app. Built-in routes never follow URLs in records.
const PublicCatalog=(()=>{
  const cooldown=new Map(),thumbs=new Map(),details=new Map();
  const IA='https://archive.org',ZEN='https://zenodo.org';
  const iaID=/^[A-Za-z0-9][A-Za-z0-9_.-]{0,125}$/;
  const first=v=>Array.isArray(v)?v[0]:v;
  const list=v=>Array.isArray(v)?v:v==null?[]:[v];
  const limited=(v,max=180)=>typeof v==='string'&&!/[\p{Cc}\p{Cf}\p{Cs}]/u.test(v)?
    v.normalize('NFC').trim().replace(/ +/g,' ').replaceAll('&amp;','&').replaceAll('&quot;','"').slice(0,max):'';
  const date=v=>/^\d{4}($|[-/])/.test(String(first(v)))?String(first(v)).slice(0,4):'undated';
  const doi=v=>typeof v==='string'&&/^10\.\d{4,9}\/[-._;()/:a-z\d]{1,155}$/i.test(v)&&
    !v.split('/').some(c=>c==='..'||c==='.')?v.toLowerCase():'';
  const language=v=>{
    const code=limited(first(v),12).toLowerCase();
    return /^[a-z]{2,3}$/.test(code)?({eng:'en',fre:'fr',fra:'fr',spa:'es',ger:'de',deu:'de',ita:'it',pan:'pa'}[code]||code):'und';
  };
  const fail=reason=>{throw Object.assign(Error(),{reason})};
  const unique=items=>[...new Set(items)];
  function literal(q){
    return q.normalize('NFC').replace(/[^\p{L}\p{M}\p{N} .'-]/gu,' ').replace(/\s+/g,' ').trim();
  }
  function hathiID(q){
    const m=/^(oclc|ht|isbn)[: ]+([\dXx -]{1,23})$/i.exec(q);
    const type=m?.[1].toLowerCase(),id=(m?.[2]||q).replace(/[ -]/g,'');
    if(type==='ht'&&/^\d{9}$/.test(id))return 'recordnumber/'+id;
    if(type==='oclc'&&/^\d{1,12}$/.test(id))return 'oclc/'+id;
    if(!type||type==='isbn'){
      try{return 'isbn/'+PeerSearch.isbn13(id)}catch{/* Not an ISBN. */}
    }
    return '';
  }
  function address(kind,q){
    const term=literal(q);
    if(kind==='hathitrust'){
      const path=hathiID(q);
      if(!path)fail('use ISBN, OCLC or HT number');
      return 'https://catalog.hathitrust.org/api/volumes/brief/'+path+'.json';
    }
    if(!/[\p{L}\p{N}]/u.test(term))fail('enter a title or author');
    const phrase='"'+term+'"';
    switch(kind){
      case 'ia':return IA+'/advancedsearch.php?'+new URLSearchParams({
        q:'(title:'+phrase+' OR creator:'+phrase+') AND mediatype:texts AND '+
          '((licenseurl:*publicdomain* AND date:[* TO 1930]) OR licenseurl:*zero* OR '+
          'licenseurl:"https://creativecommons.org/licenses/by/4.0/" OR licenseurl:"https://creativecommons.org/licenses/by-sa/4.0/") '+
          'AND NOT access-restricted-item:true AND NOT collection:inlibrary AND NOT collection:printdisabled',
        'fl[]':'identifier,title,creator,date,licenseurl,mediatype,language,access-restricted-item,format,collection,volume,subject',
        rows:16,output:'json'});
      case 'zenodo':return ZEN+'/api/records?'+new URLSearchParams({q:phrase,size:6,access_status:'open',type:'publication'});
      case 'openlibrary':return 'https://openlibrary.org/search.json?'+new URLSearchParams({
        q:phrase,fields:'key,title,author_name,first_publish_year,cover_i,ebook_access',limit:16});
      case 'crossref':return 'https://api.crossref.org/works?'+new URLSearchParams({
        'query.bibliographic':doi(q)||term,rows:10,select:'title,author,DOI,issued,type'});
      case 'doaj':return 'https://doaj.org/api/v4/search/articles/'+encodeURIComponent(phrase)+'?pageSize=10';
      case 'openalex':return 'https://api.openalex.org/works?'+new URLSearchParams({
        search:term,per_page:10,select:'id,title,publication_year,language,authorships,doi,open_access'});
      default:throw Error();
    }
  }
  // A short wait accommodates quick edits. No retries or background refreshes.
  async function request(url,signal){
    const host=new URL(url).host,now=Date.now();
    const wait=(cooldown.get(host)||0)-now;
    if(wait>2500)fail('rate limited');
    if(signal.aborted)throw Error();
    cooldown.set(host,now+Math.max(0,wait)+(host==='zenodo.org'?2200:1100));
    if(wait>0)await new Promise((resolve,reject)=>{
      const timer=setTimeout(resolve,wait);
      signal.addEventListener('abort',()=>{clearTimeout(timer);reject(Error())},{once:true});
    });
    if(signal.aborted)throw Error();
    const r=await fetch(url,{credentials:'omit',referrerPolicy:'no-referrer',redirect:'error',cache:'no-store',signal});
    if(r.status===429||r.status===403){
      const seconds=Number(r.headers.get('retry-after'));
      cooldown.set(host,Date.now()+Math.max(60,Number.isFinite(seconds)?seconds:0)*1000);
      await r.body?.cancel();
      fail('rate limited or unavailable');
    }
    return PeerSearch.json(r,262144);
  }
  function row(peer,source,title,author,year,lang,edition,category,subject,format='work'){
    title=limited(title,250);
    if(!title)throw Error();
    const url=new URL(source);
    return {key:'official:'+source,title,author:limited(first(author))||'Unknown author',
      edition:limited(edition),date:date(year),language:language(lang),format,
      metadataOnly:true,parts:[],tags:[[category,limited(subject,52)||'General']],official:peer.kind,
      operator:peer.name,provider:peer.name,sources:[peer.name],source,
      access:{kind:'reference',url:source,host:url.host},availability:'Reference only',
      rights:'Bibliographic facts. Check the provider for file and artwork terms.'};
  }
  function article(r,id){
    r.doi=doi(id);
    if(r.doi)r.key='doi:'+r.doi;
    return r;
  }
  function art(peer,id){return {official:peer.kind,id,provider:peer.name,rights:'Source thumbnail'}}

  const formatNames={pdf:['Text PDF','Image Container PDF','Additional Text PDF','PDF'],
    epub:['EPUB'],txt:['DjVuTXT','Text','Plain Text']};
  function iaRights(m){
    if(!m||m.mediatype!=='texts'||!iaID.test(m.identifier)||typeof m.identifier!=='string'||
      ![undefined,false,'false',0,'0'].includes(m['access-restricted-item'])||
      ![undefined,false,'false',0,'0'].includes(m.private)||
      list(m.collection).some(c=>typeof c!=='string'||/^(inlibrary|printdisabled|lendinglibrary|internetarchivebooks)$/i.test(c)))return '';
    const license=m.licenseurl;
    if(typeof license!=='string')return '';
    if(/^https?:\/\/creativecommons\.org\/publicdomain\/mark\/1\.0\/?$/.test(license)&&+date(m.date)<=1930)return 'Public Domain Mark 1.0';
    if(/^https?:\/\/creativecommons\.org\/publicdomain\/zero\/1\.0\/?$/.test(license))return 'CC0 1.0';
    const match=/^https?:\/\/creativecommons\.org\/licenses\/(by|by-sa)\/4\.0\/?$/.exec(license);
    return match?'CC '+match[1].toUpperCase()+' 4.0':'';
  }
  function archive(peer,m){
    const rights=iaRights(m);
    if(!rights)return;
    const formats=Object.keys(formatNames).filter(k=>formatNames[k].some(name=>list(m.format).includes(name)));
    const volume=limited(first(m.volume),30);
    const year=date(m.date);
    const subjects=unique(list(m.subject).slice(0,6).map(v=>limited(v,50)).filter(Boolean));
    const r=row(peer,IA+'/details/'+m.identifier,m.title,m.creator,year,m.language,
      volume?'Volume '+volume:'Text record','Books & texts',subjects[0]||'Texts','text');
    if(subjects.length)r.tags=subjects.map(s=>['Books & texts',s]);
    Object.assign(r,{archiveID:m.identifier,art:art(peer,m.identifier),rights,formats});
    if(formats.length)r.availability='Archive lists '+formats.join(', ').toUpperCase()+' · file options on opening';
    return r;
  }
  // Encode one literal basename. Reject control characters, paths, query strings,
  // URL escapes and extensions outside the three reader formats.
  function file(name,size){
    if(typeof name!=='string'||name.length>210||!/^(?:[\p{L}\p{N}_])[-\p{L}\p{M}\p{N}_.(),' +\[\]]*\.(pdf|txt|epub)$/iu.test(name))return;
    if(typeof size==='string'&&/^\d{1,12}$/.test(size))size=Number(size);
    if(!Number.isSafeInteger(size)||size<=0)return;
    return {media:name.split('.').pop().toLowerCase(),bytes:size};
  }
  function options(files){
    const media=Object.keys(formatNames);
    return media.map(k=>files.find(f=>f?.media===k)).filter(Boolean);
  }
  async function archiveFiles(r,signal){
    const id=r.archiveID;
    if(typeof id!=='string'||!iaID.test(id)||r.source!==IA+'/details/'+id)throw Error();
    const old=details.get(id);
    if(old&&old.until>Date.now())return old.files;
    const data=await request(IA+'/metadata/'+id,signal);
    if(signal.aborted||data.metadata?.identifier!==id)throw Error();
    if(!iaRights(data.metadata)||iaRights(data.metadata)!==r.rights||data.is_dark||data.private)
      fail('access changed');
    if(!Array.isArray(data.files)||data.files.length>512)throw Error();
    const files=options(data.files.map(f=>{
      const info=file(f?.name,f?.size);
      if(!info||!formatNames[info.media].includes(f.format)||!r.formats.includes(info.media)||
         ![undefined,false,'false',0,'0'].includes(f.private)||f.restricted||f.encrypted)return;
      return {...info,url:IA+'/download/'+id+'/'+encodeURIComponent(f.name)};
    }));
    if(details.size>=4)details.delete(details.keys().next().value);
    const entry={files,until:Date.now()+30000};
    details.set(id,entry);
    setTimeout(()=>{if(details.get(id)===entry)details.delete(id)},30000);
    return files;
  }
  function zenodo(peer,item){
    const m=item.metadata;
    if(!Number.isSafeInteger(item.id)||item.id<1||m?.resource_type?.type!=='publication'||m.access_right!=='open')return;
    const url=ZEN+'/records/'+item.id,license=m.license?.id;
    const r=article(row(peer,url,m.title,m.creators?.[0]?.name,m.publication_date,m.language,
      m.resource_type.title||'Open publication','Research',m.resource_type.title,'publication'),m.doi);
    try{r.isbn=PeerSearch.isbn13(m.imprint?.isbn)}catch{/* Optional publisher identifier. */}
    r.metadata_license='CC0 · Zenodo metadata';
    if(!['cc0-1.0','cc-by-4.0','cc-by-sa-4.0'].includes(license)||!Array.isArray(item.files)||item.files.length>64)return r;
    r.rights=license.toUpperCase();
    r.files=options(item.files.map(f=>{
      const info=file(f?.key,f?.size);
      if(!info||f.restricted||f.private)return;
      const href=ZEN+'/api/records/'+item.id+'/files/'+encodeURIComponent(f.key)+'/content';
      if(f.links?.self!==href)return;
      return {...info,url:href};
    }));
    r.formats=r.files.map(f=>f.media);
    if(r.files.length)r.availability='Downloads at Zenodo';
    return r;
  }
  function openlibrary(peer,m){
    if(typeof m.key!=='string'||!/^\/works\/OL\d{1,12}W$/.test(m.key))return;
    const r=row(peer,'https://openlibrary.org'+m.key,m.title,m.author_name,m.first_publish_year,null,
      'Work · first published','Books & texts','Works');
    if(Number.isSafeInteger(m.cover_i)&&m.cover_i>0)r.art=art(peer,m.cover_i);
    if(m.ebook_access==='borrowable'){
      r.access.kind='lend';r.availability='Borrowing information · eligibility varies';
    }
    return r;
  }
  function doaj(peer,m){
    if(typeof m.id!=='string'||!/^[a-f0-9]{32}$/.test(m.id))return;
    const b=m.bibjson;
    const r=article(row(peer,'https://doaj.org/article/'+m.id,b.title,b.author?.[0]?.name,b.year,null,
      b.journal?.title||'DOAJ article','Research',b.subject?.[0]?.term||'Articles','article'),
      b.identifier?.find(i=>i.type==='doi')?.id);
    r.metadata_license='CC0 · DOAJ article metadata';
    r.availability='Open access journal · article reference';
    return r;
  }
  function crossref(peer,m){
    const id=doi(m.DOI);
    if(!id)return;
    const by=m.author?.[0];
    return article(row(peer,'https://doi.org/'+id,first(m.title),[by?.given,by?.family].filter(Boolean).join(' ')||by?.name,
      m.issued?.['date-parts']?.[0]?.[0],m.language,'DOI registration','Research',m.type,'publication'),id);
  }
  function openalex(peer,m){
    if(typeof m.id!=='string'||!/^https:\/\/openalex\.org\/W\d{1,16}$/.test(m.id))return;
    const r=article(row(peer,m.id,m.title,m.authorships?.[0]?.author?.display_name,m.publication_year,m.language,
      'Scholarly work','Research','Works','publication'),m.doi?.replace(/^https:\/\/doi.org\//,''));
    r.metadata_license='CC0 · OpenAlex metadata';
    if(m.open_access?.is_oa===true)r.availability='Open access reported · reference only';
    return r;
  }
  function hathi(peer,page){
    if(!page.records||Array.isArray(page.records)||!Array.isArray(page.items)||page.items.length>512)throw Error();
    const ids=unique(page.items.filter(i=>i?.rightsCode==='pd'&&i.usRightsString==='Full view')
      .map(i=>i.fromRecord).filter(i=>typeof i==='string'&&/^\d{9}$/.test(i)));
    return ids.slice(0,16).map(id=>{
      const m=page.records[id],origin=peer.origin+'/Record/'+id;
      if(m?.recordURL!==origin)throw Error();
      const r=row(peer,origin,first(m.titles),null,m.publishDates,null,'Full view holding','Books & texts','Public domain');
      r.rights='Public domain · HathiTrust pd';
      r.availability='Full view at HathiTrust · reference only';
      try{r.isbn=PeerSearch.isbn13(first(m.isbns))}catch{/* Identifier unavailable. */}
      return r;
    });
  }
  async function lookup(peer,q,signal,number=1){
    if(!q||q.length>128||/[\p{Cc}\p{Cf}]/u.test(q))fail('enter up to 128 characters');
    if(!Number.isInteger(number)||number<1||number>3)throw Error();
    let url=address(peer.kind,q);
    if(new URL(url).origin!==peer.origin)throw Error();
    if(number>1){
      if(['hathitrust','openalex'].includes(peer.kind))throw Error();
      url+=peer.kind==='crossref'?'&offset='+10*(number-1):'&page='+number;
    }
    const page=await request(url,signal);
    if(peer.kind==='hathitrust')return hathi(peer,page);
    const [rows,normalize,max]={
      ia:[page.response?.docs,archive,16],zenodo:[page.hits?.hits,zenodo,6],
      openlibrary:[page.docs,openlibrary,16],doaj:[page.results,doaj,10],
      crossref:[page.message?.items,crossref,10],openalex:[page.results,openalex,10]
    }[peer.kind];
    if(!Array.isArray(rows)||rows.length>max)throw Error();
    const items=rows.flatMap(item=>{
      try{const r=normalize(peer,item);return r?[r]:[]}catch{return []}
    });
    const total=({ia:page.response?.numFound,zenodo:page.hits?.total,openlibrary:page.numFound,
      doaj:page.total,crossref:page.message?.['total-results']})[peer.kind];
    items.more=number<3&&rows.length===max&&typeof total==='number'&&total>number*max;
    return items;
  }
  function discard(el){thumbs.get(el)?.()}
  // Use official image endpoints, never an arbitrary field in metadata. Only
  // the shared three-slot viewport queue may enqueue a new thumbnail here.
  function cover(el,art){
    const img=new Image();
    img.alt='';img.decoding='async';img.referrerPolicy='no-referrer';
    let url;
    if(art.official==='openlibrary'&&Number.isSafeInteger(art.id)&&art.id>0){
      img.crossOrigin='anonymous';
      url='https://covers.openlibrary.org/b/id/'+art.id+'-M.jpg?default=false';
    }else if(art.official==='ia'&&typeof art.id==='string'&&iaID.test(art.id)){
      // Credentialless COEP suppresses third-party cookies on image requests.
      // Older engines must pass CORS or use the fallback.
      if(!window.crossOriginIsolated)img.crossOrigin='anonymous';
      url=IA+'/services/img/'+art.id;
    }else throw Error();
    return new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>finish(false),8000);
      const finish=ok=>{
        clearTimeout(timer);thumbs.delete(el);img.onload=img.onerror=null;
        if(ok&&el.isConnected&&document.getElementById('peer-covers').checked&&
           img.naturalWidth>=48&&img.naturalHeight>=64&&img.naturalWidth<=1200&&img.naturalHeight<=1600){
          el.append(img);el.classList.add('illustrated');el.dataset.art=art.official;resolve();
        }else{img.removeAttribute('src');reject(Error())}
      };
      img.onload=()=>finish(true);
      img.onerror=()=>finish(false);
      thumbs.set(el,()=>finish(false));
      img.src=url;
    });
  }
  return {lookup,archiveFiles,cover,discard,hathiID,clear(){
    for(const cancel of thumbs.values())cancel();
    details.clear();
  }};
})();

// Web-only controls. The private reader, the Sol host and peer-only sites do
// not load this script or receive any built-in provider configuration.
const PublicUI=(()=>{
  let current='downloads',all=[],started=false,detailRequest,query='';
  // One local bibliographic citation and the provider's public-domain IIIF
  // thumbnail. This is deliberately separate from the on-demand API list.
  const featured={
    id:'atalanta-1617',key:'doi:10.3931/e-rara-7300',title:'Atalanta fugiens',author:'Michael Maier',
    edition:'Oppenheim · Hieronymus Galler for Johann Theodor de Bry',date:'1617',language:'la',
    format:'pdf',formats:['pdf'],doi:'10.3931/e-rara-7300',metadataOnly:true,parts:[],
    tags:[['Books & texts','Alchemy']],provider:'e-rara',operator:'e-rara',official:'erara',
    sources:['e-rara · Stiftung der Werke von C.G. Jung, Zürich'],
    source:'https://www.e-rara.ch/cgj/doi/10.3931/e-rara-7300',
    rights:'Public Domain Mark 1.0',availability:'PDF listed by e-rara',
    files:[{media:'pdf',sizeLabel:'66.52 MB',url:'https://www.e-rara.ch/cgj/download/pdf/1905969'}]
  };
  const buckets={downloads:[],references:[],loans:[]};
  function setAccess(kind){
    current=kind;
    for(const control of $('access-tabs').children){
      const key=control.dataset.access;
      control.setAttribute('aria-pressed',String(current===key));
      control.querySelector('span').textContent=started?buckets[key].length:'';
      control.hidden=key==='loans'&&!buckets.loans.length;
    }
  }
  function group(rows){
    all=rows;
    for(const key in buckets)buckets[key]=[];
    if(started&&['atalanta','atalanta fugiens','michael maier',featured.doi].includes(query))
      buckets.downloads.push(featured);
    for(const r of rows){
      if(r.doi===featured.doi&&buckets.downloads.includes(featured))continue;
      const role=r.formats?.length||r.access?.kind==='download'?'downloads':
        r.access?.kind==='lend'?'loans':'references';
      buckets[role].push(r);
    }
    setAccess(current==='loans'&&!buckets.loans.length?'references':current);
    $('start-search').hidden=started;
    $('count').hidden=!started;
    $('filter-toggle').disabled=!rows.length;
    if(!rows.length){
      $('facets').hidden=true;
      $('filter-toggle').setAttribute('aria-expanded','false');
    }
    return buckets[current];
  }
  function refresh(){
    const sources=selected();
    const picker=$('source-picker');
    picker.textContent=sources.length?'Sources · '+sources.map(p=>p.name).join(', '):'Choose sources';
    $('cover-opt').hidden=!sources.some(p=>!p.kind||['ia','openlibrary'].includes(p.kind));
    const cover=!$('cover-opt').hidden;
    $('peer-privacy').textContent='Selected sources see your query and IP.'+
      (cover?' Image hosts see visible covers.':'');
    $('source-names').replaceChildren(...sources.map(p=>node('div',p.name)));
    const onlyReferences=sources.length&&sources.every(p=>p.kind&&!['ia','zenodo'].includes(p.kind));
    setAccess(onlyReferences?'references':'downloads');
    $('query').placeholder=sources.length===1&&sources[0].kind==='hathitrust'?
      'ISBN, OCLC or HT ID':'Title, author or ID';
    const submit=$('filters').querySelector('[type=submit]');
    submit.disabled=!sources.length;
    started=false;query='';
    $('next-page').hidden=true;
    $('next-page').onclick=null;
    $('cancel-query').hidden=true;
    $('peer-status').textContent=sources.length?'':'Choose at least one source.';
    const ht=sources.length===1&&sources[0].kind==='hathitrust';
    suggestions(ht);
    group([]);
  }
  function suggestions(ht){
    const start=$('start-search');
    start.replaceChildren();
    if(!ht){
      const block=button('',()=>detailsPage(featured));
      block.id='featured';
      block.setAttribute('aria-haspopup','dialog');
      block.setAttribute('aria-label','Atalanta fugiens · featured edition');
      const notes=node('span','');
      notes.append(node('small','Featured edition · 1617'),node('strong',featured.title),
        node('span','Michael Maier · Alchemy'),node('span','e-rara · Jung Foundation, Zürich'),
        node('span','View edition & PDF →'));
      block.append(jacket(featured),notes);
      start.append(block);
    }
    const examples=ht?[['Public domain holdings',['HT 004127601','OCLC 2521239']]]:[
      ['By title',['Prose Fiction','Pride and Prejudice','Frankenstein','The Jungle Book','Sherlock Holmes']],
      ['By author',['Jane Austen','Mark Twain','Charles Dickens','Mary Shelley']],
      ['By subject',['Astronomy','Natural history','Botany','Architecture','Poetry','Travel']]
    ];
    for(const [label,terms] of examples){
      const section=node('div','');
      section.append(node('h2',label));
      for(const term of terms){
        const action=button(term,()=>{
          $('query').value=term;
          $('filters').requestSubmit();
        });
        action.className='suggestion';
        action.disabled=!selected().length;
        action.setAttribute('aria-label','Search for '+term);
        section.append(action);
      }
      start.append(section);
    }
  }
  function visible(on){
    document.body.classList.toggle('public-search',on);
    $('access-tabs').hidden=$('start-search').hidden=!on;
    $('count').hidden=on;
    $('next-page').hidden=true;
    $('next-page').onclick=null;
    $('filter-toggle').disabled=on;
    $('cancel-query').hidden=true;
    $('peer-list').hidden=true;
    $('source-picker').setAttribute('aria-expanded','false');
    if(on)refresh();
    else{
      started=false;all=[];query='';
      for(const key in buckets)buckets[key]=[];
      $('shelf-nav').hidden=false;
    }
  }
  function init(){
    $('filters').after($('peer-options'));
    $('source-picker').hidden=false;
    $('query').autocomplete='off';
    const clearNext=()=>{$('next-page').hidden=true;$('next-page').onclick=null};
    $('query').addEventListener('input',clearNext);
    $('filters').addEventListener('reset',clearNext);
    $('query').spellcheck=false;
    $('source-picker').onclick=()=>{
      const panel=$('peer-list');
      panel.hidden=!panel.hidden;
      $('source-picker').setAttribute('aria-expanded',String(!panel.hidden));
    };
    $('cover-notice').hidden=true;
    $('coverage').querySelector('dl').append(node('dt','e-rara'),node('dd','One featured public-domain edition · 1617'));
    $('coverage').querySelector('p').textContent='Search selected sources on demand. Results cover only the returned pages. Historical entries describe provenance.';
    $('access-tabs').onclick=e=>{
      const control=e.target.closest('button');
      if(!control)return;
      setAccess(control.dataset.access);
      showPage(all,$('peer-status').textContent);
    };
    $('cancel-query').onclick=()=>{
      PeerSearch.stop();
      $('cancel-query').hidden=true;
      $('peer-status').textContent='Search stopped · showing results received so far';
      filter();
    };
    if(!localBooks.length)$('views').hidden=true;
    const hint=node('div','');
    hint.id='public-hint';
    const names=node('div','');names.id='source-names';
    hint.append(node('h2','Selected sources'),names);
    const link=node('a','Source coverage');
    link.href='#coverage';
    link.onclick=()=>{closeMenu();$('coverage').open=true};
    const source=node('a','App source · AGPL v3');
    source.href='/source.zip';source.download='bibliotheca-solis-web.zip';
    hint.append(link,node('br',''),source);
    $('sidebar-panel').append(hint);
  }
  function start(q){
    if(!q||q.length>128||!/[\p{L}\p{N}]/u.test(q)){
      $('peer-status').textContent='Enter a title, author or identifier.';
      $('query').focus();return false;
    }
    query=q.toLowerCase();
    started=true;
    $('peer-list').hidden=true;
    $('source-picker').setAttribute('aria-expanded','false');
    $('next-page').hidden=true;
    $('next-page').onclick=null;
    $('cancel-query').hidden=false;
    return true;
  }
  function empty(){
    if(!started||!$('cancel-query').hidden)return '';
    if(!all.length)return 'No records returned. Try a different title or source.';
    if(!buckets[current].length)return current==='downloads'?
      'No downloads listed. Check References or select a source that offers files.':
      'No records in this view. Choose Open Library, Crossref or DOAJ under Sources for more references.';
    return 'No matches. Clear filters or try another subject.';
  }
  function cancelDetail(){detailRequest?.abort();detailRequest=null}
  function directFiles(element,files,r){
    element.replaceChildren();
    if(!files.length)element.append(node('p','No supported open files confirmed for this edition.'));
    for(const f of files){
      const size=f.sizeLabel||(f.bytes<1000000?Math.ceil(f.bytes/1000)+' KB':(f.bytes/1000000).toFixed(1)+' MB');
      const a=node('a','Download '+f.media.toUpperCase()+' · '+size);
      a.href=f.url;a.target='_blank';a.rel='noopener noreferrer';a.referrerPolicy='no-referrer';
      element.append(a);
    }
    element.append(node('small',r.provider+' · '+r.rights+' · opens at provider'));
  }
  function offer(r){
    cancelDetail();
    const box=$('edition-external');
    if(!r.formats?.length)return;
    if(r.files){directFiles(box,r.files,r);return}
    if(!r.archiveID)return;
    const control=detailRequest=new AbortController();
    const timer=setTimeout(()=>control.abort(),8500);
    const message=node('span','Checking listed formats with Internet Archive…');
    message.setAttribute('role','status');
    box.replaceChildren(message);
    const noFiles=error=>{
      if(!message.isConnected)return;
      if(error?.reason==='access changed'){
        $('edition-status').textContent='Internet Archive · Access changed';
        message.textContent='This listing has changed. No file is offered.';
        r.formats=[];r.availability='Access changed · reference only';
        $('edition-formats').textContent='No confirmed files';
        $('edition-availability').textContent=r.availability;
        showPage(all,$('peer-status').textContent);
      }else message.textContent='File list unavailable. Check current access at the provider.';
    };
    PublicCatalog.archiveFiles(r,control.signal).then(files=>{
      if(!message.isConnected||control.signal.aborted)return;
      if(!files.length)return noFiles({reason:'access changed'});
      $('edition-formats').textContent=files.map(f=>f.media.toUpperCase()).join(' · ');
      $('edition-availability').textContent='Files listed by Internet Archive';
      directFiles(box,files,r);
    }).catch(noFiles).finally(()=>clearTimeout(timer));
  }
  return {featured,init,refresh,visible,start,group,empty,cancelDetail,offer};
})();
