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
 section.innerHTML="<h2 id=\"communityTitle\"></h2><p id=\"communityIntro\"></p><button type=\"button\" id=\"favoritesToggle\" class=\"subtle\"></button><p id=\"favoritesInfo\" role=\"status\"></p><div id=\"favoritesList\" class=\"source-items\"></div><h3 id=\"submitTitle\"></h3><p id=\"submitIntro\"></p><form id=\"submitActivity\" aria-describedby=\"submitNote\" style=\"display:grid;gap:8px;max-width:680px\"><label for=\"submitName\" id=\"submitNameLabel\"></label><input id=\"submitName\" required maxlength=\"120\"><label for=\"submitOrganizer\" id=\"submitOrganizerLabel\"></label><input id=\"submitOrganizer\" required maxlength=\"120\" autocomplete=\"organization\"><label for=\"submitTown\" id=\"submitTownLabel\"></label><input id=\"submitTown\" required maxlength=\"120\"><label for=\"submitVenue\" id=\"submitVenueLabel\"></label><input id=\"submitVenue\" maxlength=\"200\"><label for=\"submitDate\" id=\"submitDateLabel\"></label><input id=\"submitDate\" type=\"date\" required><label for=\"submitEnd\" id=\"submitEndLabel\"></label><input id=\"submitEnd\" type=\"date\"><label for=\"submitTime\" id=\"submitTimeLabel\"></label><input id=\"submitTime\" type=\"time\"><label for=\"submitPrice\" id=\"submitPriceLabel\"></label><input id=\"submitPrice\" maxlength=\"120\"><label for=\"submitUrl\" id=\"submitUrlLabel\"></label><input id=\"submitUrl\" type=\"url\" required maxlength=\"1000\" placeholder=\"https://\"><label for=\"submitDesc\" id=\"submitDescLabel\"></label><textarea id=\"submitDesc\" rows=\"3\" maxlength=\"2000\" style=\"font:inherit;width:100%;padding:10px;border:1px solid #d9c4d2;border-radius:10px\"></textarea><label for=\"submitPoster\" id=\"submitPosterLabel\"></label><input id=\"submitPoster\" type=\"url\" maxlength=\"1000\" placeholder=\"https://\"><label style=\"display:flex;align-items:flex-start;gap:8px\"><input id=\"submitPosterPermission\" type=\"checkbox\" style=\"width:auto;min-height:0;margin-top:3px\"><span id=\"submitPosterPermissionLabel\"></span></label><label for=\"submitContact\" id=\"submitContactLabel\"></label><input id=\"submitContact\" type=\"email\" required maxlength=\"254\" autocomplete=\"email\"><div hidden aria-hidden=\"true\"><label for=\"submitWebsite\">Website</label><input id=\"submitWebsite\" tabindex=\"-1\" autocomplete=\"off\"></div><p id=\"submitNote\" style=\"font-size:.875rem\"></p><button type=\"submit\" id=\"submitButton\"></button><p id=\"submitStatus\" role=\"status\" aria-live=\"polite\"></p></form>";
 document.querySelector('main').append(section);
 let show=false;
 const client=window.supabase?.createClient('https://ordewmewrmlrylnzfqkd.supabase.co','sb_publishable_ReZgtBTT9FYTJoTqPapJCQ_bkiEJNX1');
 let user=null, ready=false, busy=false, submissionBusy=false, submissionState='',recovery=false;
 const account=document.createElement('button');account.type='button';document.querySelector('.top-actions').append(account);
 const dialog=document.createElement('dialog');dialog.style.cssText='width:min(90vw,420px);border:0;border-radius:16px;padding:24px;color:inherit;background:white;color:#48234f';
 dialog.innerHTML='<form id="accountForm" style="display:grid;gap:12px"><h2 id="accountTitle"></h2><label id="emailLabel"></label><input id="accountEmail" type="email" autocomplete="email" required><label id="passwordLabel"></label><input id="accountPassword" type="password" autocomplete="current-password" minlength="8" required><button id="loginButton" type="submit"></button><button id="registerButton" type="button"></button><button id="resendButton" type="button"></button><button id="recoverButton" type="button"></button><button id="updatePassword" type="button" hidden></button><button id="logoutButton" type="button"></button><button id="closeAccount" type="button"></button><p id="accountStatus" role="status"></p></form>';
 document.body.append(dialog);
 const a=id=>document.getElementById(id);
 const status=s=>a('accountStatus').textContent=s;
 function authError(e){const code=e?.code||'',msg=e?.message||'';if(code==='email_not_confirmed'||/email not confirmed/i.test(msg))return label('Confirma o teu correo ou solicita un novo enlace.','Confirma tu correo o solicita un nuevo enlace.');if(code==='invalid_credentials'||/invalid login credentials/i.test(msg))return label('Correo ou contrasinal incorrectos.','Correo o contraseña incorrectos.');if(/rate.limit|seconds|too many/i.test(msg)||code.includes('rate_limit'))return label('Agarda uns minutos antes de volver intentalo.','Espera unos minutos antes de volver a intentarlo.');return label('Non se puido completar a operación. Revisa os datos ou inténtao máis tarde.','No se pudo completar la operación. Revisa los datos o inténtalo más tarde.');}

 function accountUI(){
 account.textContent=label('👤 A miña conta','👤 Mi cuenta');
 for(const [id,gl,es] of [['accountTitle','A miña conta','Mi cuenta'],['emailLabel','Correo electrónico','Correo electrónico'],['passwordLabel','Contrasinal (mín. 8 caracteres)','Contraseña (mín. 8 caracteres)'],['loginButton','Iniciar sesión','Iniciar sesión'],['registerButton','Crear conta','Crear cuenta'],['resendButton','Reenviar correo de confirmación','Reenviar correo de confirmación'],['recoverButton','Esqueciches o contrasinal?','¿Olvidaste la contraseña?'],['updatePassword','Gardar novo contrasinal','Guardar nueva contraseña'],['logoutButton','Pechar sesión','Cerrar sesión'],['closeAccount','Pechar','Cerrar']])a(id).textContent=label(gl,es);
 for(const id of ['emailLabel','accountEmail','loginButton','registerButton','resendButton','recoverButton'])a(id).hidden=!!user||recovery;
 for(const id of ['passwordLabel','accountPassword'])a(id).hidden=!!user&&!recovery;
 a('logoutButton').hidden=!user||recovery;a('updatePassword').hidden=!recovery;
 a('accountEmail').required=!user&&!recovery;a('accountPassword').required=!user||recovery;
 if(recovery){a('accountTitle').textContent=label('Novo contrasinal','Nueva contraseña');a('passwordLabel').textContent=label('Novo contrasinal (mín. 8 caracteres)','Nueva contraseña (mín. 8 caracteres)');}
 a('accountPassword').autocomplete=recovery?'new-password':'current-password';
 }
 account.onclick=()=>{accountUI();status(user?user.email:client?'':label('Servizo non dispoñible','Servicio no disponible'));dialog.showModal()};
 a('closeAccount').onclick=()=>dialog.close();
 async function authenticate(register){
 if(!client||!a('accountForm').reportValidity()||busy)return;
 busy=true;try{const email=a('accountEmail').value.trim(),password=a('accountPassword').value;
 const result=register?await client.auth.signUp({email,password,options:{emailRedirectTo:'https://ichigo151997.github.io/que-facemos/'}}):await client.auth.signInWithPassword({email,password});
 if(result.error)throw result.error;
 a('accountPassword').value='';status(register&&!result.data.session?label('Revisa o correo para confirmar a conta.','Revisa tu correo para confirmar la cuenta.'):label('Sesión iniciada','Sesión iniciada'));
 }catch(e){status(authError(e))}finally{busy=false}
 }
 a('accountForm').onsubmit=e=>{e.preventDefault();if(recovery)a('updatePassword').click();else authenticate(false)};
 a('recoverButton').onclick=async()=>{if(!client||busy||!a('accountEmail').reportValidity())return;busy=true;a('recoverButton').disabled=true;try{const {error}=await client.auth.resetPasswordForEmail(a('accountEmail').value.trim(),{redirectTo:'https://ichigo151997.github.io/que-facemos/'});if(error)throw error;status(label('Se o correo está rexistrado, recibirás unha ligazón para restablecer o contrasinal.','Si el correo está registrado, recibirás un enlace para restablecer la contraseña.'))}catch(e){status(authError(e))}finally{busy=false;a('recoverButton').disabled=false}};
 a('updatePassword').onclick=async()=>{if(!client||!recovery||busy||!a('accountPassword').reportValidity())return;busy=true;try{const {error}=await client.auth.updateUser({password:a('accountPassword').value});if(error)throw error;recovery=false;a('accountPassword').value='';accountUI();status(label('Contrasinal actualizado.','Contraseña actualizada.'))}catch(e){status(authError(e))}finally{busy=false}};
 a('registerButton').onclick=()=>authenticate(true);
 a('resendButton').onclick=async()=>{if(!client||busy||!a('accountEmail').reportValidity())return;busy=true;a('resendButton').disabled=true;try{const {error}=await client.auth.resend({type:'signup',email:a('accountEmail').value.trim(),options:{emailRedirectTo:'https://ichigo151997.github.io/que-facemos/'}});if(error)throw error;status(label('Se a conta está pendente de confirmar, revisa o correo e o spam.','Si la cuenta está pendiente de confirmar, revisa el correo y el spam.'));}catch(e){status(authError(e))}finally{busy=false;a('resendButton').disabled=false}};

 a('logoutButton').onclick=async()=>{if(client){const {error}=await client.auth.signOut();status(error?error.message:label('Sesión pechada','Sesión cerrada'))}};
 accountUI();
 if(client)client.auth.onAuthStateChange((event,session)=>{setTimeout(async()=>{
 if(event==='PASSWORD_RECOVERY'){recovery=true;accountUI();status(label('Introduce o teu novo contrasinal.','Introduce tu nueva contraseña.'));if(!dialog.open)dialog.showModal();}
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

 const getCards=()=>[...document.querySelectorAll('#items article.card,#homeHighlights article.card')];
 const cardKey=card=>card.dataset.eventId||card.dataset.sourceUrl||null;
 const legacyKey=card=>card.dataset.sourceUrl;
 const savedKey=card=>saved.includes(cardKey(card))?cardKey(card):saved.includes(legacyKey(card))?legacyKey(card):null;
 const displayEvent=e=>typeof e.title==='object'?(e.title[lang()]||e.title.es||e.title.gl):e.title;
 function refresh(){
  accountUI();
  document.getElementById('communityTitle').textContent=label('A túa comunidade','Tu comunidad');
  document.getElementById('communityIntro').textContent=label('Garda os teus plans favoritos neste dispositivo, sen crear unha conta.','Guarda tus planes favoritos en este dispositivo, sin crear una cuenta.');
  document.getElementById('favoritesToggle').textContent=label('Os meus favoritos','Mis favoritos')+' ('+saved.length+')';
  document.getElementById('favoritesInfo').textContent=show?(user?label('Favoritos sincronizados coa túa conta.','Favoritos sincronizados con tu cuenta.'):label('Os favoritos gárdanse só neste navegador.','Los favoritos se guardan solo en este navegador.')):'';
  document.getElementById('submitTitle').textContent=label('Propón unha actividade','Propón una actividad');
  document.getElementById('submitIntro').textContent=label('Se organizas un obradoiro, curso ou concerto, envíanos unha proposta para revisión.','Si organizas un taller, curso o concierto, envíanos una propuesta para revisión.');
  [["submitNameLabel","Nome da actividade *","Nombre de la actividad *"],["submitOrganizerLabel","Entidade organizadora *","Entidad organizadora *"],["submitTownLabel","Concello *","Municipio *"],["submitVenueLabel","Lugar (opcional)","Lugar (opcional)"],["submitDateLabel","Data de inicio *","Fecha de inicio *"],["submitEndLabel","Data de fin (opcional)","Fecha de fin (opcional)"],["submitTimeLabel","Hora (opcional)","Hora (opcional)"],["submitPriceLabel","Prezo (opcional)","Precio (opcional)"],["submitUrlLabel","Ligazón oficial *","Enlace oficial *"],["submitDescLabel","Descrición (opcional)","Descripción (opcional)"],["submitPosterLabel","Ligazón ao cartel (opcional)","Enlace al cartel (opcional)"],["submitPosterPermissionLabel","Autorizo a difusión do cartel indicado na axenda.","Autorizo la difusión del cartel indicado en la agenda."],["submitContactLabel","Correo de contacto privado *","Correo de contacto privado *"]].forEach(([id,gl,es])=>a(id).textContent=label(gl,es));
  refreshSubmissionStatus();
  a('submitNote').textContent=label('O envío é gratuíto, sen rexistro e queda pendente de revisión. O correo só se usa para consultar a proposta e non se publica. Que Facemos? é unha iniciativa de difusión sen ánimo de lucro.','El envío es gratuito, sin registro y queda pendiente de revisión. El correo solo se usa para consultar la propuesta y no se publica. Que Facemos? es una iniciativa de difusión sin ánimo de lucro.');
  const list=document.getElementById('favoritesList');list.replaceChildren();
  list.hidden=!show;
  if(show){for(const k of saved){const matching=events.filter(e=>eventIdentity(e)===k||e.source_url===k);const wrap=document.createElement('div');wrap.className='source-item favorite-entry';const title=document.createElement('div');
 for(const e of matching){const entry=document.createElement('p'),a=document.createElement('a');a.href=e.source_url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=displayEvent(e)+' · '+dateLabel(e.date)+' · '+e.town;entry.append(a);title.append(entry)}
 if(!matching.length){const a=document.createElement('span');a.textContent=label('Actividade non dispoñible ou pasada','Actividad no disponible o pasada');title.append(a);if(k.startsWith('https://')){const link=document.createElement('a');link.href=k;link.textContent=label('Fonte gardada','Fuente guardada');link.target='_blank';link.rel='noopener noreferrer';title.append(link)}}
 const remove=document.createElement('button');remove.type='button';remove.textContent=label('Quitar','Quitar');remove.onclick=()=>toggle(k);wrap.append(title,remove);list.append(wrap)}}
  for(const card of getCards()){
   const url=cardKey(card);if(!url)continue;
   let b=card.querySelector('.favorite-button');
   if(!b){b=document.createElement('button');b.type='button';b.className='subtle favorite-button';b.style.fontSize='1.5rem';b.style.color='#9b397c';b.style.minWidth='44px';b.style.minHeight='44px';card.querySelector('.buttons')?.append(b);b.addEventListener('click',()=>{const k=savedKey(card)||cardKey(card);if(!k)return;toggle(k)})}
   const active=!!savedKey(card);b.textContent=active?'♥':'♡';b.setAttribute('aria-label',active?label('Quitar dos favoritos','Quitar de favoritos'):label('Gardar nos favoritos','Guardar en favoritos'));b.title=b.getAttribute('aria-label');b.setAttribute('aria-pressed',String(active));
  }
 }
 document.getElementById('favoritesToggle').addEventListener('click',()=>{show=!show;refresh()});
 function refreshSubmissionStatus(){
  const b=a('submitButton');b.disabled=submissionBusy;b.textContent=submissionBusy?label('Enviando…','Enviando…'):label('Enviar proposta','Enviar propuesta');
  const messages={sent:label('Proposta recibida. Grazas! Revisarémola antes de publicala.','Propuesta recibida. ¡Gracias! La revisaremos antes de publicarla.'),error:label('Non se puido enviar a proposta. Retentao ou revisa os datos.','No se pudo enviar la propuesta. Inténtalo de nuevo o revisa los datos.'),url:label('As ligazóns deben comezar por https://.','Los enlaces deben comenzar por https://.'),dates:label('A data de fin non pode ser anterior á de inicio.','La fecha de fin no puede ser anterior a la de inicio.'),permission:label('Confirma que podemos difundir o cartel ou elimina a súa ligazón.','Confirma que podemos difundir el cartel o elimina su enlace.'),unavailable:label('O servizo non está dispoñible temporalmente. Retentao máis tarde.','El servicio no está disponible temporalmente. Inténtalo más tarde.')};
  a('submitStatus').textContent=messages[submissionState]||'';
 }
 a('submitActivity').addEventListener('submit',async e=>{
  e.preventDefault();if(submissionBusy)return;
  const v=id=>a(id).value.trim(),optional=id=>v(id)||null;
  if(!client){submissionState='unavailable';refreshSubmissionStatus();return;}
  if(v('submitWebsite'))return;
  if(!v('submitUrl').startsWith('https://')||(v('submitPoster')&&!v('submitPoster').startsWith('https://'))){submissionState='url';refreshSubmissionStatus();return;}
  if(v('submitDate')<todayISO||(v('submitEnd')&&v('submitEnd')<v('submitDate'))){submissionState='dates';refreshSubmissionStatus();return;}
  if(v('submitPoster')&&!a('submitPosterPermission').checked){submissionState='permission';refreshSubmissionStatus();return;}
  submissionBusy=true;submissionState='';refreshSubmissionStatus();
  try{
   const row={title:v('submitName'),organizer:v('submitOrganizer'),town:v('submitTown'),venue:optional('submitVenue'),event_date:v('submitDate'),end_date:optional('submitEnd'),event_time:optional('submitTime'),source_url:v('submitUrl'),contact_email:v('submitContact').toLowerCase(),price_info:optional('submitPrice'),description:optional('submitDesc'),poster_url:optional('submitPoster'),poster_permission:a('submitPosterPermission').checked};
   const {error}=await client.from('activity_submissions').insert(row);
   if(error&&error.code!=='23505')throw error;
   a('submitActivity').reset();submissionState='sent';
  }catch{submissionState='error';}finally{submissionBusy=false;refreshSubmissionStatus();}
 });
 const cards=document.getElementById('items');
 const observer=new MutationObserver(()=>{observer.disconnect();refresh();observer.observe(cards,{childList:true})});
 observer.observe(cards,{childList:true});
 document.getElementById('lang').addEventListener('click',()=>queueMicrotask(refresh));document.addEventListener('qf:cards',()=>queueMicrotask(refresh));
 refresh();
})();
