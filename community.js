'use strict';
(() => {
 const key='qf-favorites-v1';
 let saved=[];
 try { const v=JSON.parse(localStorage.getItem(key)||'[]');if(Array.isArray(v))saved=v.filter(x=>typeof x==='string').slice(0,500); }catch{}
 const persist=()=>{try{localStorage.setItem(key,JSON.stringify(saved))}catch{}};
 const lang=()=>document.documentElement.lang==='es'?'es':'gl';
 const label=(gl,es)=>lang()==='es'?es:gl;
 const section=document.createElement('section');
 section.id='community';section.className='sources';section.setAttribute('aria-label','Comunidade');
 section.innerHTML='<h2 id="communityTitle"></h2><p id="communityIntro"></p><button type="button" id="favoritesToggle" class="subtle"></button><p id="favoritesInfo" role="status"></p><div id="favoritesList" class="source-items"></div><h3 id="submitTitle"></h3><p id="submitIntro"></p><form id="submitActivity"><label for="submitName" id="submitNameLabel"></label><input id="submitName" required maxlength="120"><label for="submitTown" id="submitTownLabel"></label><input id="submitTown" required maxlength="120"><label for="submitDate" id="submitDateLabel"></label><input id="submitDate" type="date" required><label for="submitUrl" id="submitUrlLabel"></label><input id="submitUrl" type="url" required placeholder="https://"><label for="submitContact" id="submitContactLabel"></label><input id="submitContact" type="email" required><button type="submit" id="submitButton"></button></form><p id="submitNote"></p>';
 document.querySelector('main').append(section);
 let show=false;
 const getCards=()=>[...document.querySelectorAll('#items article.card')];
 const cardKey=card=>card.querySelector('.buttons a[href]')?.href||null;
 function refresh(){
  document.getElementById('communityTitle').textContent=label('A túa comunidade','Tu comunidad');
  document.getElementById('communityIntro').textContent=label('Garda os teus plans favoritos neste dispositivo, sen crear unha conta.','Guarda tus planes favoritos en este dispositivo, sin crear una cuenta.');
  document.getElementById('favoritesToggle').textContent=label('Os meus favoritos','Mis favoritos')+' ('+saved.length+')';
  document.getElementById('favoritesInfo').textContent=show?label('Os favoritos gárdanse só neste navegador.','Los favoritos se guardan solo en este navegador.'):'';
  document.getElementById('submitTitle').textContent=label('Propón unha actividade','Propón una actividad');
  document.getElementById('submitIntro').textContent=label('Se organizas un obradoiro, curso ou concerto, envíanos unha proposta para revisión.','Si organizas un taller, curso o concierto, envíanos una propuesta para revisión.');
  [['submitNameLabel','Nome da actividade','Nombre de la actividad'],['submitTownLabel','Concello','Municipio'],['submitDateLabel','Data','Fecha'],['submitUrlLabel','Ligazón oficial','Enlace oficial'],['submitContactLabel','Correo de contacto','Correo de contacto'],['submitButton','Preparar proposta','Preparar propuesta']].forEach(([id,gl,es])=>document.getElementById(id).textContent=label(gl,es));
  document.getElementById('submitNote').textContent=label('A proposta abrirase en GitHub para que a revises e a envíes. Require unha conta de GitHub; non se publica automaticamente na axenda. O correo de contacto será visible publicamente na proposta.','La propuesta se abrirá en GitHub para que la revises y la envíes. Requiere una cuenta de GitHub; no se publica automáticamente en la agenda. El correo de contacto será visible públicamente en la propuesta.');
  const list=document.getElementById('favoritesList');list.replaceChildren();
  list.hidden=!show;
  if(show){for(const url of saved){const a=document.createElement('a');a.href=url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=url;list.append(a)}}
  for(const card of getCards()){
   const url=cardKey(card);if(!url)continue;
   let b=card.querySelector('.favorite-button');
   if(!b){b=document.createElement('button');b.type='button';b.className='subtle favorite-button';b.style.fontSize='1.5rem';b.style.color='#9b397c';b.style.minWidth='44px';b.style.minHeight='44px';card.querySelector('.buttons')?.append(b);b.addEventListener('click',()=>{const k=cardKey(card);if(!k)return;saved=saved.includes(k)?saved.filter(x=>x!==k):[...saved,k];persist();refresh()})}
   const active=saved.includes(url);b.textContent=active?'♥':'♡';b.setAttribute('aria-label',active?label('Quitar dos favoritos','Quitar de favoritos'):label('Gardar nos favoritos','Guardar en favoritos'));b.title=b.getAttribute('aria-label');b.setAttribute('aria-pressed',String(active));
  }
 }
 document.getElementById('favoritesToggle').addEventListener('click',()=>{show=!show;refresh()});
 document.getElementById('submitActivity').addEventListener('submit',e=>{
  e.preventDefault();const v=id=>document.getElementById(id).value.trim();
  const title='Proposta: '+v('submitName');
  const body=['Actividade: '+v('submitName'),'Concello: '+v('submitTown'),'Data: '+v('submitDate'),'Ligazón oficial: '+v('submitUrl'),'Contacto (visible publicamente): '+v('submitContact'),'','Pendente de revisión editorial.'].join('\n');
  window.open('https://github.com/Ichigo151997/que-facemos/issues/new?'+new URLSearchParams({title,body}),'_blank','noopener,noreferrer');
 });
 const cards=document.getElementById('items');
 const observer=new MutationObserver(()=>{observer.disconnect();refresh();observer.observe(cards,{childList:true})});
 observer.observe(cards,{childList:true});
 document.getElementById('lang').addEventListener('click',()=>queueMicrotask(refresh));
 refresh();
})();
