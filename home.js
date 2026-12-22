'use strict';
(() => {
 const labels={gl:{home:'Inicio',calendar:'Calendario',explore:'Explorar',favorites:'Favoritos',submit:'Publicar actividade',month:'Que facemos en ',weekend:'Plans para esta fin de semana',latest:'Últimas incorporacións',free:'Plans de balde',concert:'Concertos',family:'Plans en familia',all:'Ver toda a axenda',empty:'Non hai actividades confirmadas',directory:'Fontes'},es:{home:'Inicio',calendar:'Calendario',explore:'Explorar',favorites:'Favoritos',submit:'Publicar actividad',month:'¿Qué hacemos en ',weekend:'Planes para este fin de semana',latest:'Últimas incorporaciones',free:'Planes gratis',concert:'Conciertos',family:'Planes en familia',all:'Ver toda la agenda',empty:'No hay actividades confirmadas',directory:'Fuentes'}};
 labels.gl.personal='Para ti';labels.es.personal='Para ti';
 const L=k=>labels[lang][k], views=['home','personal','explore','submit','directory'];
 let view='home', special=null, calendarMode=false;
 const nav=$('viewNav'), home=$('homeView'), community=$('community');
 const btn=(label,fn,cls='subtle')=>{const b=el('button',cls,label);b.type='button';b.onclick=fn;return b};
 function route(v){if(v==='calendar')v='explore';if(v==='favorites')v='personal';view=views.includes(v)?v:'home';if(!/(?:access_token|refresh_token|type=recovery|error_description)=/.test(location.hash)&&location.hash!=='#'+view)location.hash=view;show();}
 function show(){
  home.hidden=!['home','personal'].includes(view);document.querySelector('.filters').hidden=!['explore','calendar'].includes(view);
  $('calendarView').hidden=view!=='explore'||!calendarMode;$('activities').hidden=!['calendar','explore'].includes(view);
  $('sources').hidden=view!=='directory';community.hidden=!['personal','submit'].includes(view);if(view==='personal')home.before(community);else document.querySelector('main').append(community);
  for(const id of ['communityTitle','communityIntro','favoritesToggle','favoritesInfo','favoritesList']){const node=$(id);if(id!=='favoritesList')node.hidden=view!=='personal';else node.style.display=view==='personal'?'':'none'}
  for(const id of ['submitTitle','submitIntro','submitActivity','submitNote'])$(id).hidden=view!=='submit';
  nav.replaceChildren();for(const v of views){const b=btn(L(v),()=>{if(v==='explore'||v==='calendar'){special=null;$('reset').click();if(v==='explore'&&!allMode)$('allUpcoming').click()}route(v)},'view-tab');if(v===view)b.setAttribute('aria-current','page');nav.append(b)}
  if(view==='home')drawHome();else if(view==='personal')drawPersonal();
  if(view==='explore'){let modes=$('exploreModes');if(!modes){modes=el('div','chips');modes.id='exploreModes';document.querySelector('.filters').prepend(modes);modes.style.cssText='position:relative;display:flex;flex-wrap:wrap;gap:8px;margin:0 0 16px;z-index:1'}modes.hidden=false;modes.style.display='flex';modes.replaceChildren();for(const [label,mode] of [[lang==='es'?'Lista':'Lista',false],[L('calendar'),true]]){const b=btn(label,()=>{calendarMode=mode;selectedDay=null;if(mode&&allMode)$('allUpcoming').click();else render();show()});b.setAttribute('aria-pressed',String(calendarMode===mode));modes.append(b)}}else if($('exploreModes')){$('exploreModes').hidden=true;$('exploreModes').style.display='none';}
 }
 function explore(cat,price,age,ageSet=null,province=''){special=null;$('reset').click();if(cat)chosenCategories.add(cat);$('price').value=price||'';$('audience').value=age||'';$('province').value=province;for(const value of ageSet||[])selectedAges.add(value);if(!allMode)$('allUpcoming').click();else render();route('explore')}
 let interests=new Set(),personalAges=new Set();
 try{const saved=JSON.parse(localStorage.getItem('qf-interests')||'[]');if(Array.isArray(saved))interests=new Set(saved.filter(c=>cats.includes(c)));const ages=JSON.parse(localStorage.getItem('qf-personal-ages')||'[]');if(Array.isArray(ages))personalAges=new Set(ages.filter(c=>audiences.includes(c)))}catch{}
 function drawPersonal(){
  const es=lang==='es';$('homeTitle').textContent='Para ti';$('homeStats').replaceChildren();const root=$('homeHighlights');root.replaceChildren();
  const settings=el('div','personal-settings');settings.append(el('h3',null,es?'Tus intereses':'Os teus intereses'));
  const picks=el('div','chips');for(const cat of cats){const b=btn(t(cat),()=>{if(interests.has(cat))interests.delete(cat);else interests.add(cat);try{localStorage.setItem('qf-interests',JSON.stringify([...interests]))}catch{}drawPersonal()});b.setAttribute('aria-pressed',String(interests.has(cat)));picks.append(b)}settings.append(picks,el('h3',null,es?'Edades':'Idades'));
  const agePicks=el('div','chips');const noFilter=btn(t('allAges'),()=>{personalAges.clear();saveAges()});noFilter.setAttribute('aria-pressed',String(!personalAges.size));agePicks.append(noFilter);
  function saveAges(){try{localStorage.setItem('qf-personal-ages',JSON.stringify([...personalAges]))}catch{}drawPersonal()}
  for(const age of audiences){const b=btn(t(age),()=>{if(personalAges.has(age))personalAges.delete(age);else personalAges.add(age);saveAges()});b.dataset.personalAge=age;b.setAttribute('aria-pressed',String(personalAges.has(age)));agePicks.append(b)}settings.append(agePicks);root.append(settings);
  const rows=events.filter(e=>!personalAges.size||[...personalAges].some(a=>matchesAudience(e,a))).sort(recommendedOrder);
  const selected=interests.size?[...interests]:['Cursos','Talleres','Concertos','Familia','Natureza','Libros'];
  const unique=list=>[...new Map(list.map(e=>[seriesKey(e),e])).values()];
  for(const cat of selected){
   const list=unique(rows.filter(e=>categoryMatches(e,cat)));const section=el('section','home-group personal-group');
   section.dataset.category=cat;const heading=el('div','personal-group-header');heading.append(el('h3',null,t(cat)),btn(es?'Ver todas':'Ver todas',()=>explore(cat,null,null,personalAges)));section.append(heading);
   const grid=el('div','cards');for(const e of list.slice(0,cat==='Cursos'?3:4))grid.append(card(e));if(!list.length)grid.append(el('p',null,loading?t('loading'):L('empty')));section.append(grid);root.append(section)
  }
  document.dispatchEvent(new Event('qf:cards'));
 }
 function drawHome(){
  const m=parse(todayISO).getMonth(),y=parse(todayISO).getFullYear(),end=iso(y,m,new Date(y,m+1,0).getDate());
  const rows=events.filter(e=>isLocal(e)&&e.date<=end&&(e.end_date||e.date)>=todayISO);
  $('homeTitle').textContent=L('month')+months[lang][m]+(lang==='es'?'?':'?');
  const stats=$('homeStats');stats.replaceChildren();
  const concert=e=>e.category==='Concertos'||/concerto|concierto|concert|orquestra|orquesta|gospel/.test(norm(display(e.title)));
  for(const [name,icon,items,action] of [[t('Cursos'),'📚',rows.filter(e=>e.category==='Cursos'),()=>explore('Cursos')],[t('Talleres'),'🎨',rows.filter(e=>['Talleres','Ceramica','Artesania'].includes(e.category)),()=>explore('Talleres')],[L('concert'),'🎶',rows.filter(concert),()=>explore('Concertos')],[L('family'),'🧸',rows.filter(e=>e.audience==='family'),()=>explore('',null,'family')]]){
   const b=btn('',action,'home-stat');b.append(el('span','stat-icon',icon),el('strong',null,items.length),el('span',null,name));stats.append(b);
  }
  const root=$('homeHighlights');root.replaceChildren();
  const now=parse(todayISO),sat=new Date(now);sat.setDate(now.getDate()+((6-now.getDay()+7)%7));if(now.getDay()===0)sat.setDate(now.getDate()-1);const sun=new Date(sat);sun.setDate(sat.getDate()+1);const fmt=d=>iso(d.getFullYear(),d.getMonth(),d.getDate());
  const unique=list=>[...new Map(list.map(e=>[seriesKey(e),e])).values()];
  const groups=[[L('weekend'),rows.filter(e=>calendarDays(e,fmt(sat),fmt(sun)).length)],[L('latest'),rows.slice().sort((a,b)=>(b.verified_on||'').localeCompare(a.verified_on||''))],[L('free'),rows.filter(e=>e.price===0)]];
  for(const [name,list] of groups){const section=el('section','home-group');section.append(el('h3',null,name));const grid=el('div','home-cards');for(const e of unique(list).slice(0,4)){const a=el('article','home-mini');a.append(cardPhoto(e),el('h4',null,display(e.title)),el('p','activity-summary',activitySummary(e)),el('p',null,dateLabel(e.date)+' · '+locationLabel(e)));const source=link(t('source'),e.source_url);if(source)a.append(source);grid.append(a)}if(!list.length)grid.append(el('p',null,loading?t('loading'):L('empty')));section.append(grid);root.append(section)}
  const regional=events.filter(e=>e.scope==='galicia_major').sort(upcomingOrder);if(regional.length){const section=el('section','home-group');section.append(el('h3',null,t('featuredGalicia')));const grid=el('div','home-cards');for(const e of regional.slice(0,4)){const a=el('article','home-mini');a.append(cardPhoto(e),el('h4',null,display(e.title)),el('p','activity-summary',activitySummary(e)),el('p',null,dateLabel(e.date)+' · '+locationLabel(e)));const source=link(t('source'),e.source_url);if(source)a.append(source);grid.append(a)}section.append(grid);root.append(section)}
  root.append(btn(L('all'),()=>explore(''),'home-cta'));
 }
 const originalRender=render;render=function(){originalRender();if(view==='home')drawHome();else if(view==='personal')drawPersonal()};
 $('lang').addEventListener('click',()=>show());
 window.addEventListener('hashchange',()=>{view=location.hash.slice(1);if(view==='favorites')view='personal';if(view==='calendar'){view='explore';calendarMode=true}if(!views.includes(view))view='home';show()});
 view=location.hash==='#favorites'?'personal':location.hash==='#calendar'?'explore':views.includes(location.hash.slice(1))?location.hash.slice(1):'home';calendarMode=location.hash==='#calendar';show();
})();