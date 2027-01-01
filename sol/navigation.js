// Paired origins may omit host navigation. Leave the optional link hidden.
fetch('/_sol/nav').then(r=>r.ok ? r.json() : null).then(nav=>{
  if(!/^https?:\/\//.test(nav?.home))return;
  const link=document.getElementById('home');
  link.href=nav.home;
  link.hidden=false;
}).catch(()=>{});
