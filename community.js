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
 const client=window.supabase?.createClient('https://ordewmewrmlrylnzfqkd.supabase.co','sb_publishable_ReZgtBTT9FYTJoTqPapJCQ_bkiEJNX1');
 let user=null, ready=false, busy=false;
 const account=document.createElement('button');account.type='button';document.querySelector('.top-actions').append(account);
 const dialog=document.createElement('dialog');dialog.style.cssText='width:min(90vw,420px);border:0;border-radius:16px;padding:24px;color:inherit;background:white;color:#48234f';
 dialog.innerHTML='<form id="accountForm" style="display:grid;gap:12px"><h2 id="accountTitle"></h2><label id="emailLabel"></label><input id="accountEmail" type="email" autocomplete="email" required><label id="passwordLabel"></label><input id="accountPassword" type="password" autocomplete="current-password" minlength="8" required><button id="loginButton" type="submit"></button><button id="registerButton" type="button"></button><button id="logoutButton" type="button"></button><button id="closeAccount" type="button"></button><p id="accountStatus" role="status"></p></form>';
 document.body.append(dialog);
 const a=id=>document.getElementById(id);
 const status=s=>a('accountStatus').textContent=s;
 function accountUI(){
 account.textContent=label('👤 A miña conta','👤 Mi cuenta');
 for(const [id,gl,es] of [['accountTitle','A miña conta','Mi cuenta'],['emailLabel','Correo electrónico','Correo electrónico'],['passwordLabel','Contrasinal (mín. 8 caracteres)','Contraseña (mín. 8 caracteres)'],['loginButton','Iniciar sesión','Iniciar sesión'],['registerButton','Crear conta','Crear cuenta'],['logoutButton','Pechar sesión','Cerrar sesión'],['closeAccount','Pechar','Cerrar']])a(id).textContent=label(gl,es);
 for(const id of ['emailLabel','passwordLabel','accountEmail','accountPassword','loginButton','registerButton'])a(id).hidden=!!user;
 a('logoutButton').hidden=!user;
 a('accountEmail').required=!user;a('accountPassword').required=!user;
 }
 account.onclick=()=>{accountUI();status(user?user.email:client?'':label('Servizo non dispoñible','Servicio no disponible'));dialog.showModal()};
 a('closeAccount').onclick=()=>dialog.close();
 async function authenticate(register){
 if(!client||!a('accountForm').reportValidity()||busy)return;
 busy=true;try{const email=a('accountEmail').value.trim(),password=a('accountPassword').value;
 const result=register?await client.auth.signUp({email,password,options:{emailRedirectTo:'https://ichigo151997.github.io/que-facemos/'}}):await client.auth.signInWithPassword({email,password});
 if(result.error)throw result.error;
 a('accountPassword').value='';status(register&&!result.data.session?label('Revisa o correo para confirmar a conta.','Revisa tu correo para confirmar la cuenta.'):label('Sesión iniciada','Sesión iniciada'));
 }catch(e){status(e.message)}finally{busy=false}
 }
 a('accountForm').onsubmit=e=>{e.preventDefault();authenticate(false)};
 a('registerButton').onclick=()=>authenticate(true);
 a('logoutButton').onclick=async()=>{if(client){const {error}=await client.auth.signOut();status(error?error.message:label('Sesión pechada','Sesión cerrada'))}};
 accountUI();
 if(client)client.auth.onAuthStateChange((_event,session)=>{setTimeout(async()=>{
 const next=session?.user||null;if(ready&&next?.id===user?.id)return;
 user=next;ready=false;
 if(user){saved=[];const id=user.id;const {data,error}=await client.from('favorites').select('event_id').eq('user_id',id);if(user?.id!==id)return;if(error){status(error.message);refresh();return}saved=data.map(x=>x.event_id)}
 else{try{saved=JSON.parse(localStorage.getItem(key)||'[]')}catch{saved=[]}}
 ready=true;accountUI();refresh();
 },0)});
 else ready=true;
 async function toggle(k){
 if(!ready||busy)return;busy=true;
 try{const active=saved.includes(k);
 if(user){const id=user.id;const q=active?client.from('favorites').delete().eq('user_id',id).eq('event_id',k):client.from('favorites').insert({user_id:id,event_id:k});const {error}=await q;if(error)throw error;if(user?.id!==id)return}
 saved=active?saved.filter(x=>x!==k):[...saved,k];if(!user)persist();refresh();
 }catch(e){alert(e.message)}finally{busy=false}
 }

 const getCards=()=>[...document.querySelectorAll('#items article.card')];
 const cardKey=card=>card.querySelector('.buttons a[href]')?.href||null;
 function refresh(){
  accountUI();
  document.getElementById('communityTitle').textContent=label('A túa comunidade','Tu comunidad');
  document.getElementById('communityIntro').textContent=label('Garda os teus plans favoritos neste dispositivo, sen crear unha conta.','Guarda tus planes favoritos en este dispositivo, sin crear una cuenta.');
  document.getElementById('favoritesToggle').textContent=label('Os meus favoritos','Mis favoritos')+' ('+saved.length+')';
  document.getElementById('favoritesInfo').textContent=show?(user?label('Favoritos sincronizados coa túa conta.','Favoritos sincronizados con tu cuenta.'):label('Os favoritos gárdanse só neste navegador.','Los favoritos se guardan solo en este navegador.')):'';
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
   if(!b){b=document.createElement('button');b.type='button';b.className='subtle favorite-button';b.style.fontSize='1.5rem';b.style.color='#9b397c';b.style.minWidth='44px';b.style.minHeight='44px';card.querySelector('.buttons')?.append(b);b.addEventListener('click',()=>{const k=cardKey(card);if(!k)return;toggle(k)})}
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
