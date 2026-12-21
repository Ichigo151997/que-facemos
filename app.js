'use strict';
const $=id=>document.getElementById(id);
const tr={
 gl:{subtitle:'Descubre plans, obradoiros e experiencias por toda a provincia.',sources:'Fontes',language:'Idioma',filterTitle:'Atopa o teu próximo plan',search:'Buscar',searchPlaceholder:'Busca por título, lugar ou entidade',town:'Concello',category:'Categoría',age:'Idade',mode:'Modalidade',price:'Prezo',allTowns:'Todos os concellos',allCategories:'Todas as categorías',allAges:'Todas as idades',allModes:'Todas as modalidades',allPrices:'Todos os prezos',clear:'Limpar filtros',agenda:'AXENDA',today:'Hoxe',hint:'Escolle un día para filtrar. As sesións confirmadas aparecen nos seus días; se só se coñece o período, amósase na primeira data dispoñible.',allUpcoming:'Todos os próximos plans',thisMonth:'Ver este mes',monthResults:'Plans do mes',dayResults:'Plans do día',upcoming:'Próximos plans',empty:'Non hai plans que coincidan. Proba outra data ou limpa os filtros.',loading:'Cargando a axenda…',error:'Non se puido cargar a axenda. Téntao de novo máis tarde.',sourceHeading:'Directorio de fontes',municipalWebsite:'Web municipal',sourceIntro:'Atopa entidades que organizan actividades. Non todos os enlaces teñen eventos con datas confirmadas.',showSources:'Explorar o directorio',sourceType:'Tipo de entidade',allTypes:'Todas as entidades',footer:'Consulta sempre a fonte oficial: horarios e dispoñibilidade poden cambiar.',free:'De balde',paid:'De pago',unknown:'Consultar prezo',from:'Desde',source:'Fonte oficial',register:'Inscrición',noTime:'Hora por confirmar',period:'Período',multiDay:'Varios días',confirmedDays:'días confirmados',viewSessions:'Ver datas e horarios',checkSchedule:'Consulta os días e horarios no programa oficial.',ongoing:'En curso',imageIllustrative:'Imaxe ilustrativa · IA',originalImage:'Ver imaxe orixinal',sourceWithPhoto:'Fonte e imaxe orixinal',count:'actividades',directoryCount:'fontes',prev:'Mes anterior',next:'Mes seguinte',sourceError:'Non se puido cargar o directorio.',online:'Online',physical:'Presencial',mixed:'Presencial / online',adult:'Adultos',kids:'Infantil',family:'Familiar',youth:'Xuventude',senior:'Sénior',all:'Todos os públicos',public:'Pública',private:'Empresa privada',association:'Asociación / entidade',municipality:'Concello (directorio)',directory:'Directorio',manual_review:'Revisión manual',candidate:'Por comprobar',import_tested:'Importación probada',Talleres:'Obradoiros',Ceramica:'Cerámica',Artesania:'Artesanía',Terapias:'Terapias e benestar',Cursos:'Cursos',Natureza:'Natureza',Deporte:'Deporte',Cultura:'Cultura',Familia:'Familia',Gastronomia:'Gastronomía',Tecnoloxia:'Tecnoloxía',Outros:'Outros'},
 es:{subtitle:'Descubre planes, talleres y experiencias por toda la provincia.',sources:'Fuentes',language:'Idioma',filterTitle:'Encuentra tu próximo plan',search:'Buscar',searchPlaceholder:'Busca por título, lugar o entidad',town:'Municipio',category:'Categoría',age:'Edad',mode:'Modalidad',price:'Precio',allTowns:'Todos los municipios',allCategories:'Todas las categorías',allAges:'Todas las edades',allModes:'Todas las modalidades',allPrices:'Todos los precios',clear:'Limpiar filtros',agenda:'AGENDA',today:'Hoy',hint:'Elige un día para filtrar. Las sesiones confirmadas aparecen en sus días; si solo se conoce el periodo, se muestra en la primera fecha disponible.',allUpcoming:'Todos los próximos planes',thisMonth:'Ver este mes',monthResults:'Planes del mes',dayResults:'Planes del día',upcoming:'Próximos planes',empty:'No hay planes que coincidan. Prueba otra fecha o limpia los filtros.',loading:'Cargando la agenda…',error:'No se pudo cargar la agenda. Inténtalo de nuevo más tarde.',sourceHeading:'Directorio de fuentes',municipalWebsite:'Web municipal',sourceIntro:'Encuentra entidades que organizan actividades. No todos los enlaces tienen eventos con fechas confirmadas.',showSources:'Explorar el directorio',sourceType:'Tipo de entidad',allTypes:'Todas las entidades',footer:'Consulta siempre la fuente oficial: horarios y disponibilidad pueden cambiar.',free:'Gratis',paid:'De pago',unknown:'Consultar precio',from:'Desde',source:'Fuente oficial',register:'Inscripción',noTime:'Hora por confirmar',period:'Periodo',multiDay:'Varios días',confirmedDays:'días confirmados',viewSessions:'Ver fechas y horarios',checkSchedule:'Consulta los días y horarios en el programa oficial.',ongoing:'En curso',imageIllustrative:'Imagen ilustrativa · IA',originalImage:'Ver imagen original',sourceWithPhoto:'Fuente e imagen original',count:'actividades',directoryCount:'fuentes',prev:'Mes anterior',next:'Mes siguiente',sourceError:'No se pudo cargar el directorio.',online:'Online',physical:'Presencial',mixed:'Presencial / online',adult:'Adultos',kids:'Infantil',family:'Familiar',youth:'Juventud',senior:'Sénior',all:'Todos los públicos',public:'Pública',private:'Empresa privada',association:'Asociación / entidad',municipality:'Municipio (directorio)',directory:'Directorio',manual_review:'Revisión manual',candidate:'Por comprobar',import_tested:'Importación probada',Talleres:'Talleres',Ceramica:'Cerámica',Artesania:'Artesanía',Terapias:'Terapias y bienestar',Cursos:'Cursos',Natureza:'Naturaleza',Deporte:'Deporte',Cultura:'Cultura',Familia:'Familia',Gastronomia:'Gastronomía',Tecnoloxia:'Tecnología',Outros:'Otros'}
};
Object.assign(tr.gl,{accessibility:'Accesibilidade',allAccess:'Todas as condicións',physicalAccess:'Accesibilidade física',sensoryAccess:'Accesibilidade sensorial',cognitiveAccess:'Accesibilidade cognitiva',supportedAccess:'Actividades con apoios',inclusiveAccess:'Ocio inclusivo',unknownAccess:'Accesibilidade sen confirmar'});
Object.assign(tr.es,{accessibility:'Accesibilidad',allAccess:'Todas las condiciones',physicalAccess:'Accesibilidad física',sensoryAccess:'Accesibilidad sensorial',cognitiveAccess:'Accesibilidad cognitiva',supportedAccess:'Actividades con apoyos',inclusiveAccess:'Ocio inclusivo',unknownAccess:'Accesibilidad sin confirmar'});
const accessKeys={physical:'physicalAccess',sensory:'sensoryAccess',cognitive:'cognitiveAccess',supported:'supportedAccess',inclusive:'inclusiveAccess'};
const confirmedAccess=e=>Object.keys(accessKeys).filter(k=>e.accessibility?.[k]===true);
function readLang(){try{return localStorage.getItem('qf-language')==='es'?'es':'gl'}catch{return 'gl'}}
let lang=readLang(),events=[],sources=[],monthCursor,selectedDay=null,allMode=false,loading=true,failed=false,sourceFailed=false;
const t=k=>tr[lang][k]||k;
const locale=()=>lang==='gl'&&Intl.DateTimeFormat.supportedLocalesOf(['gl-ES']).length?'gl-ES':'es-ES';
const months={gl:['xaneiro','febreiro','marzo','abril','maio','xuño','xullo','agosto','setembro','outubro','novembro','decembro'],es:['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre']};
const dateParts=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Madrid',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
const todayISO=['year','month','day'].map(k=>dateParts.find(x=>x.type===k).value).join('-');
const iso=(y,m,d)=>[y,String(m+1).padStart(2,'0'),String(d).padStart(2,'0')].join('-');
const parse=s=>new Date(s+'T12:00:00');
monthCursor=parse(todayISO);monthCursor.setDate(1);
const norm=s=>String(s??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
const display=x=>typeof x==='object'&&x!==null?(x[lang]||x.gl||x.es||''):String(x??'');
const dateLabel=s=>{const d=parse(s);return `${d.getDate()} de ${months[lang][d.getMonth()]} de ${d.getFullYear()}`};
function el(tag,cls,txt){const e=document.createElement(tag);if(cls)e.className=cls;if(txt!==undefined)e.textContent=txt;return e}
function safeLink(url){try{const u=new URL(url);return u.protocol==='https:'&&!u.username&&!u.password?u.href:null}catch{return null}}
const modes={presencial:'physical',online:'online',mixta:'mixed'};
tr.gl.Libros='Libros e literatura';tr.es.Libros='Libros y literatura';
tr.gl.Concertos='Concertos';tr.es.Concertos='Conciertos';
Object.assign(tr.gl,{Teatro:'Teatro',Improvisacion:'Improvisación',Cine:'Cinema independente',Festas:'Festas e verbenas',Competicions:'Competicións deportivas',Exposicions:'Exposicións',categoryPick:'Engadir ou quitar categoría',categoryHelp:'Podes marcar varias categorías.'});
Object.assign(tr.es,{Teatro:'Teatro',Improvisacion:'Improvisación',Cine:'Cine independiente',Festas:'Fiestas y verbenas',Competicions:'Competiciones deportivas',Exposicions:'Exposiciones',categoryPick:'Añadir o quitar categoría',categoryHelp:'Puedes marcar varias categorías.'});
Object.assign(tr.gl,{Deporte:'Deportes',Concertos:'Música e concertos',Artes:'Artes',paid:'Con prezo',practice:'Practicar',watch:'Asistir'});Object.assign(tr.es,{Deporte:'Deportes',Concertos:'Música y conciertos',Artes:'Artes',paid:'Con precio',practice:'Practicar',watch:'Asistir'});
const chosenCategories=new Set();
function activeCategories(){const primary=$('kind').value;return new Set([...chosenCategories,...(primary?[primary]:[])]);}
function toggleCategory(cat){if(activeCategories().has(cat)){chosenCategories.delete(cat);if($('kind').value===cat)$('kind').value='';}else chosenCategories.add(cat);selectedDay=null;render();}
function refreshCategoryChips(){const active=activeCategories();const root=$('chips');root.replaceChildren();for(const [group, members] of categoryGroups){const block=el('div');block.style.cssText='display:flex;flex-wrap:wrap;gap:8px;align-items:center;width:100%;margin:6px 0';const heading=el('strong',null,group[lang]);heading.style.cssText='width:100%;font-size:.9rem';block.append(heading);root.append(block);for(const cat of members){const b=el('button',null,t(cat));b.type='button';b.dataset.cat=cat;b.style.background=active.has(cat)?'#48234f':'';b.style.color=active.has(cat)?'#fff':'';b.setAttribute('aria-pressed',String(active.has(cat)));b.addEventListener('click',()=>toggleCategory(cat));block.append(b)}}$('sportMode').closest('label').hidden=!active.has('Deporte');for(const o of $('kind').options){o.textContent=o.value?(active.has(o.value)?'✓ ':'')+t(o.value):t('categoryPick');}}
function categoryMatches(e,cat){const title=norm(typeof e.title==='object'?[e.title.gl,e.title.es].join(' '):e.title);if(cat==='Artes')return e.category==='Artes'||e.tags?.includes('Artes')||['Teatro','Improvisacion','Exposicions','Artesania','Ceramica'].some(c=>categoryMatches(e,c));if(cat==='Deporte')return e.category==='Deporte'||e.category==='Competicions'||e.tags?.includes('Competicions')||e.tags?.includes('Deporte');if(cat==='Concertos'&&/musica|pandeireta|pandeiro|gaita|folclor|batucada|percusion|baile galego/.test(title))return true;if(cat==='Festas')return e.category==='Festas'||e.tags?.includes('Festas')===true; if(cat==='Cine')return e.category==='Cine'||e.tags?.includes('Cine')===true; if(cat==='Competicions')return e.tags?.includes('Competicions')===true; return e.category===cat||e.tags?.includes(cat)|| (cat==='Concertos'&&/concerto|concierto|concert|orquestra|orquesta|gospel/.test(title))||(cat==='Libros'&&/\\b(libros?|lectura|literari[oa]s?|literatura|contacontos|cuentacuentos|escritura creativa|poesia|recital)\\b/.test(title))||(cat==='Talleres'&&['Ceramica','Artesania'].includes(e.category))||(cat==='Teatro'&&/teatro|dramat|microefecto|improvisa|bolechas|druida|dous rombos|onde estabas|donde estabas|retranca/.test(title))||(cat==='Improvisacion'&&/improvis|improdutivas|ousadias/.test(title))||(cat==='Exposicions'&&/exposicion|mostra|exhibition/.test(title));}
const categoryGroups=[[{gl:'Cultura e lecer',es:'Cultura y ocio'},['Concertos','Festas','Artes','Teatro','Cine','Exposicions','Libros','Cultura']],[{gl:'Aprendizaxe e creatividade',es:'Aprendizaje y creatividad'},['Talleres','Ceramica','Artesania','Cursos','Tecnoloxia']],[{gl:'Actividade e benestar',es:'Actividad y bienestar'},['Deporte','Natureza','Terapias']],[{gl:'Outros plans',es:'Otros planes'},['Familia','Gastronomia','Outros']]];
const cats=categoryGroups.flatMap(([,members])=>members);
const audiences=['kids','youth','adult','senior','family','all','unknown'];
Object.assign(tr.gl,{unknown:'Idade sen confirmar',unknownPrice:'Consultar prezo',allAges:'Sen filtro de idade',province:'Provincia',allProvinces:'Todas as provincias',featuredGalicia:'Grandes eventos en Galicia',showMore:'Ver descrición',noSummary:'Consulta a fonte para máis detalles.',otherSources:'Outras fontes'});
Object.assign(tr.es,{unknown:'Edad sin confirmar',unknownPrice:'Consultar precio',allAges:'Sin filtro de edad',province:'Provincia',allProvinces:'Todas las provincias',featuredGalicia:'Grandes eventos en Galicia',showMore:'Ver descripción',noSummary:'Consulta la fuente para más detalles.',otherSources:'Otras fuentes'});
const nearbyProvinces={'Agolada':'Pontevedra','A Coruña':'A Coruña','Santiago de Compostela':'A Coruña','Vigo':'Pontevedra','Pontevedra':'Pontevedra','Ourense':'Ourense','Ferrol':'A Coruña'};
const provinceOf=e=>e.province||(norm(e.town)==='online'?'':nearbyProvinces[e.town]||'Lugo');
const locationLabel=e=>[e.town,provinceOf(e)&&provinceOf(e)!==e.town?provinceOf(e):'',e.venue===e.town?'':e.venue].filter(Boolean).join(' · ');
const isLocal=e=>provinceOf(e)==='Lugo';
const upcomingOrder=(a,b)=>a.date.localeCompare(b.date)||(a.time||'').localeCompare(b.time||'');
const recommendedOrder=(a,b)=>Number(!isLocal(a))-Number(!isLocal(b))||upcomingOrder(a,b);
// "All audiences" is an explicit event label; an empty selection applies no age filter.
function matchesAudience(e,age){return !age||e.audience===age||e.audience_groups?.includes(age)||(age!=='all'&&age!=='unknown'&&e.audience==='all')||(age==='kids'&&e.audience==='family');}
const selectedAges=new Set();
function activeAges(){const primary=$('audience').value;return new Set([...selectedAges,...(primary?[primary]:[])]);}
function refreshAgeChips(){const active=activeAges(),root=$('ageChips');if(!root)return;root.replaceChildren();for(const age of audiences){const b=el('button',null,t(age));b.type='button';b.dataset.age=age;b.setAttribute('aria-pressed',String(active.has(age)));b.onclick=()=>{if(active.has(age)){selectedAges.delete(age);if($('audience').value===age)$('audience').value='';}else selectedAges.add(age);selectedDay=null;render()};root.append(b);}}
function activitySummary(e){const explicit=display(e.summary).trim();if(explicit)return explicit;const description=display(e.description).trim();if(description){const first=description.match(/^.{1,190}?(?:[.!?](?=\s|$)|$)/)?.[0];if(first)return first;if(description.length<=190)return description;return description.slice(0,187).replace(/\s+\S*$/,'')+'…';}
 const title=display(e.title).trim();const category=t(e.category);return title.includes(':')?title.split(':').slice(1).join(':').trim():(category+' · '+title);
}
function eventIdentity(e){return e.id||'qf:'+JSON.stringify([e.source_url,e.date,e.time||'',norm(e.title?.es||e.title?.gl||e.title)]);}

function setOptions(id,opts,empty){const e=$(id),current=e.value;e.replaceChildren(new Option(t(empty),''));opts.forEach(([val,label])=>e.add(new Option(label,val)));if([...e.options].some(o=>o.value===current))e.value=current}
function setLabels(){
 document.documentElement.lang=lang;
 document.querySelectorAll('[data-i18n]').forEach(e=>e.textContent=t(e.dataset.i18n));
 $('q').placeholder=t('searchPlaceholder');$('lang').textContent=lang==='gl'?'ES':'GL';$('lang').setAttribute('aria-label',lang==='gl'?'Cambiar a castellano':'Cambiar a galego');
 $('prevMonth').setAttribute('aria-label',t('prev'));$('nextMonth').setAttribute('aria-label',t('next'));
 const towns=[...new Set(events.map(e=>e.town).filter(town=>town&&norm(town.trim())!=='online'))].sort((a,b)=>a.localeCompare(b,locale()));
 setOptions('province',[...new Set(events.map(provinceOf).filter(Boolean))].sort().map(x=>[x,x]),'allProvinces');setOptions('town',towns.map(x=>[x,x]),'allTowns');setOptions('kind',cats.map(x=>[x,t(x)]),'categoryPick');setOptions('audience',audiences.map(x=>[x,t(x)]),'allAges');setOptions('modality',Object.entries(modes).map(([v,k])=>[v,t(k)]),'allModes');setOptions('price',[['free',t('free')],['paid',t('paid')]],'allPrices');setOptions('accessibility',[...Object.entries(accessKeys).map(([v,k])=>[v,t(k)]),['unknown',t('unknownAccess')]],'allAccess');setOptions('sourceType',['public','private','association','municipality','directory'].map(x=>[x,t(x)]),'allTypes');
 refreshCategoryChips();refreshAgeChips();
 if($('sportMode'))setOptions('sportMode',[['practice',t('practice')],['watch',t('watch')]],'allModes');
}
function filtered(){
 const q=norm($('q').value.trim()),town=$('town').value,selectedCats=activeCategories(),ages=activeAges(),province=$('province').value,mode=$('modality').value,price=$('price').value,access=$('accessibility').value;
 const ageMatch=e=>!ages.size||[...ages].some(age=>matchesAudience(e,age));
 const modeMatch=e=>!mode||e.modality===mode||e.modality==='mixta'&&['online','presencial'].includes(mode);
 return events.filter(e=>(!access||(access==='unknown'?!confirmedAccess(e).length:confirmedAccess(e).includes(access)))&&(!town||e.town===town)&&(!province||provinceOf(e)===province)&&(!selectedCats.size||[...selectedCats].some(cat=>categoryMatches(e,cat)))&&(!$('sportMode')?.value||!selectedCats.has('Deporte')||!categoryMatches(e,'Deporte')||($('sportMode').value==='watch'?(e.category==='Competicions'||e.tags?.includes('Competicions')):!(e.category==='Competicions'||e.tags?.includes('Competicions'))))&&ageMatch(e)&&modeMatch(e)&&(!price||price==='free'&&e.price===0||price==='paid'&&(typeof e.price==='number'&&e.price>0))&&(!q||norm([e.title?.gl,e.title?.es,display(e.title),e.town,e.venue,e.organizer,display(e.description),t(e.category)].join(' ')).includes(q)));
}
// Ranges are shown once (start or first available day of month), never as invented daily sessions.
function anchorDay(e,start,end){
 if(e.date<todayISO&&e.end_date>=todayISO&&todayISO>=start&&todayISO<=end)return todayISO;
 if(e.date>=start&&e.date<=end)return e.date;
 if(e.date<start&&e.end_date&&e.end_date>=start)return start<todayISO&&todayISO<=end?todayISO:start;
 return null;
}
// Exact sessions take precedence over a broad date range.
function calendarDays(e,start,end){
 if(Array.isArray(e.sessions)&&e.sessions.length)return [...new Set(e.sessions.map(s=>s.date))].filter(d=>d>=todayISO&&d>=start&&d<=end);
 let day=anchorDay(e,start,end);while(day&&e.closed_ranges?.some(r=>day>=r.start&&day<=r.end)){const d=parse(day);d.setDate(d.getDate()+1);day=iso(d.getFullYear(),d.getMonth(),d.getDate());if(day>end||day>(e.end_date||e.date))return [];}return day?[day]:[];
}
const seriesKey=e=>[norm(e.title?.es||e.title?.gl||e.title),norm(e.town),norm(e.venue),e.source_url,e.category].join('|');
function activitySessions(e){
 if(Array.isArray(e.sessions)&&e.sessions.length)return e.sessions;
 if(e.end_date&&e.end_date>e.date)return [];
 const key=seriesKey(e);
 return events.filter(x=>seriesKey(x)===key&&!x.end_date).map(x=>({date:x.date,time:x.time,end_time:x.end_time}));
}
function sessionGroups(sessions){
 const groups=new Map();
 for(const session of sessions){if(!groups.has(session.date))groups.set(session.date,[]);groups.get(session.date).push(session)}
 return [...groups.entries()].sort(([a],[b])=>a.localeCompare(b));
}
function sessionTimes(slots){
 const timed=slots.filter(s=>s.time).sort((a,b)=>a.time.localeCompare(b.time));
 const ranges=[];
 for(const slot of timed){
  const last=ranges[ranges.length-1];
  if(last?.end_time&&slot.end_time&&slot.time<=last.end_time){if(slot.end_time>last.end_time)last.end_time=slot.end_time}
  else if(!ranges.some(s=>s.time===slot.time&&s.end_time===slot.end_time))ranges.push({...slot});
 }
 return ranges.map(s=>s.time+(s.end_time?'–'+s.end_time:'')).join(' · ');
}
function schedulePanel(e){
 const groups=sessionGroups(activitySessions(e));
 const ranged=e.end_date&&e.end_date>e.date;
 if(groups.length<2&&!ranged)return null;
 const box=el('div','activity-schedule');
 if(groups.length>=2){
  const summary=groups.length+' '+t('confirmedDays');
  const list=el('ul','session-list');
  for(const [date,slots] of groups){
   const item=el('li',date===selectedDay?'session-selected':null);
   item.append(el('span','session-date',dateLabel(date)));
   const times=sessionTimes(slots);if(times)item.append(el('span','session-time',times));
   list.append(item);
  }
  if(groups.length>5){
   const details=el('details','session-details');
   details.append(el('summary',null,summary+' · '+t('viewSessions')),list);box.append(details);
  }else{box.append(el('div','schedule-title',summary),list)}
 }else{
  box.append(el('div','schedule-title',t('multiDay')),el('p','schedule-note',display(e.schedule_note)||t('checkSchedule')));
 }
 return box;
}
function drawCalendar(rows){
 const y=monthCursor.getFullYear(),m=monthCursor.getMonth(),last=new Date(y,m+1,0).getDate(),offset=(new Date(y,m,1).getDay()+6)%7,start=iso(y,m,1),end=iso(y,m,last);
 $('calendarTitle').textContent=`${months[lang][m]} de ${y}`;
 const root=$('calendar');root.replaceChildren();
 (lang==='gl'?['Lun','Mar','Mér','Xov','Ven','Sáb','Dom']:['Lun','Mar','Mié','Jue','Vie','Sáb','Dom']).forEach(k=>root.append(el('div','weekday',k)));
 const groups={};rows.forEach(e=>calendarDays(e,start,end).forEach(day=>(groups[day]??=[]).push(e)));
 for(let i=0;i<Math.ceil((offset+last)/7)*7;i++){
  const n=i-offset+1;if(n<1||n>last){root.append(el('div','day muted'));continue}
  const day=iso(y,m,n),matches=groups[day]||[],b=el('button','day'+(day===todayISO?' today':'')+(day===selectedDay?' selected':''));
  b.type='button';b.setAttribute('aria-pressed',String(day===selectedDay));b.setAttribute('aria-label',dateLabel(day)+': '+matches.length+' '+t('count'));
  const line=el('span','day-number');line.append(el('span',null,n));if(matches.length)line.append(el('span','day-count',matches.length));b.append(line);
  matches.slice(0,2).forEach(e=>b.append(el('span','day-label',display(e.title))));b.addEventListener('click',()=>{selectedDay=selectedDay===day?null:day;allMode=false;render();$('activities').scrollIntoView({block:'start'})});root.append(b);
 }
 return {start,end};
}
function priceLabel(e){if(e.price===0)return t('free');if(typeof e.price==='number')return (e.price_type==='from'?t('from')+' ':'')+new Intl.NumberFormat(locale(),{style:'currency',currency:'EUR'}).format(e.price);return t('unknownPrice')}
function link(label,url,primary=false){const safe=safeLink(url);if(!safe)return null;const a=el('a',primary?'primary':null,label);a.href=safe;a.target='_blank';a.rel='noopener noreferrer';return a}
// Local, AI-generated illustrative thumbnails. Titles take priority over broad categories.
const photoRules=[
 ['pottery',/ceramic|alfarer|oleria|torno.*barro|modelado.*barro/],
 ['photography',/fotograf|\bcamara\b/],
 ['traditional',/pandeireta|adufeir|acordeireta|panxolinas|\bgaita\b|\bfolclor/],
 ['food',/cata|chocolatada|cena criminal|cocina|galleta|cookies|\bmenu\b|gastronom|reposteria/],
 ['wellbeing',/\bioga\b|\byoga\b|qigong|bienestar|meditacion|relajacion/],
 ['nature',/senderis|sendeir|patrimonio natural|cumio|bosque|montanismo|andaina/],
 ['christmas',/carrusel|tren recreativo|belen|mercado.*nadal|mercado.*navidad|cabalgata|reis magos/],
 ['technology',/stop motion|tecnoloxi|tecnolog|programacion|robotica|edicion.*video/],
 ['books',/lectura|\blibros?\b|literatur|escritura|escritores|cartas desde|laboratorio de historias/],
 ['heritage',/domus|patrimonio|milenario|hispania|emigracion|semana santa|geopolitica/],
 ['family',/xuvenlugo|escape room|circo|malabar|bolechas|mama cabra/],
 ['theatre',/maxia|magia|magic|teatro|druida|\bcisnes\b|retranca|dous rombos|onde estabas|flash!/],
 ['concert',/concerto|concert|orquestra|orquesta|coral|conservatorio|guitarra|musica|gospel|johann strauss|deloreans|flanders|zigarros|veladas|carmina burana|cerna do son/],
 ['sport',/wrestling|zumba|esgrima|silvestre|deportiv|\bfutbol\b|\bbaloncesto\b|\bcorrer\b/],
 ['craft',/exposicion|arte nas|debux|dibujo|postais|decoracion|recortes|musgo|castineiro|cousinas|tropa do nadal|casa vestida/],
];
const categoryPhoto={Concertos:'concert',Festas:'christmas',Teatro:'theatre',Improvisacion:'theatre',Exposicions:'craft',Cine:'theatre',Competicions:'sport',Artes:'craft',Libros:'course',Cultura:'theatre',Talleres:'craft',Ceramica:'pottery',Artesania:'craft',Terapias:'wellbeing',Cursos:'course',Natureza:'nature',Deporte:'sport',Familia:'family',Gastronomia:'food',Tecnoloxia:'technology',Outros:'course'};
// Editorial, AI-generated activity-specific thumbnails for the December–January agenda.
// Official event photographs remain the first choice in cardPhoto().
const detailedPhotos = {
 "Concierto de Juan Emilio Padrón": "acoustic-guitar",
 "Carrusel de Navidad: Praza do Ferrol": "family-fair",
 "Carrusel de Navidad: Praza da Milagrosa": "family-fair",
 "Tren recreativo de Navidad": "christmas-market",
 "Ruta L-U-G-O de Navidad": "historic-walk",
 "Belén de Playmobil": "paper-toys",
 "Exposición: Universo peripatético, de Alberte Pereira": "collage",
 "Exposición: Wallace y el origen de las especies": "anthropology-books",
 "Exposición: Historias de calle, del Colectivo Ruando": "mobile-photography",
 "Dancing Machine: tributo a Michael Jackson": "stage-magic",
 "Fiesta de San Esteban: verbena con Los Satélites": "community-concert",
 "Visita del Apalpador": "apalpador",
 "Visita de Papá Noel": "santa-street",
 "Visita del Emisario Real": "three-kings",
 "Chocolatada solidaria": "festive-baking",
 "Juegos tradicionales": "family-fair",
 "Mercado de Navidad: horario de baja estimulación sensorial": "christmas-market",
 "Taller: Guirnalda de flores secas": "hanging-moss",
 "Taller: Galletas de Navidad (sin comida)": "christmas-craft",
 "Taller: Árbol de piñas": "christmas-craft",
 "Taller: Adornos de cartón": "paper-toys",
 "Taller: Corona de rollos de cartón": "paper-toys",
 "Taller: Marcapáginas": "paper-toys",
 "Taller: Postales de Navidad": "santa-letters",
 "Taller: Reno con pinzas": "christmas-craft",
 "Taller: Estampación natural": "chestnut-craft",
 "Taller: Adornos reciclados": "christmas-craft",
 "Taller: Portafotos": "paper-toys",
 "Taller: Árbol de cartón": "paper-toys",
 "Espacio para asociaciones": "intergenerational",
 "Teatro: Didi y el robo de la Navidad": "kids-theatre",
 "Cuentacuentos: La historia del cuarto Rey Mago": "storytelling",
 "Cuentacuentos: Don Nevado y los copitos": "storytelling",
 "Magia: Mago Deimi": "stage-magic",
 "Carpa intergeneracional «Cuento de Navidad»": "intergenerational",
 "Aulas abiertas de Navidad": "christmas-craft",
 "Concurso de escaparates de Navidad": "festive-house",
 "Mercado de Navidad Craft & Tea": "craft-market",
 "Presentación y firma de libros de Raquel Arbeteta y Cristina Prieto": "literary-panel",
 "Fiesta de Navidad de As Gándaras": "village-fair",
 "Presentación de «Más allá de un internado» de Samuel Martínez Fandiño": "literary-panel",
 "Concierto de Navidad del Orfeón Lucense": "christmas-singing",
 "Festival de Villancicos de Ribadeo": "christmas-singing",
 "Alma Selene: Cantos de Navidad": "christmas-singing",
 "Exposición: Os ritmos na cerna": "percussion-exhibit",
 "Convierte tu voz en ventas: autoconfianza y estrategias para vender con naturalidad": "voice-workshop",
 "Escritura creativa: Remitente, Polo Norte": "santa-letters",
 "Habla con seguridad, pisa con fuerza": "voice-workshop",
 "Concierto de Navidad de la Xove Orquestra Terra Nova": "youth-orchestra",
 "Contenidos y prácticas para la Antropología Social en otras aulas": "anthropology-books",
 "Mercado de artesanía de Navidad": "craft-market",
 "Encuentro profesional de escritores y agentes del sector editorial: creación, edición y retos del oficio": "literary-panel",
 "Xuvenlugo": "family-fair",
 "Concierto Solsticio de invierno de SOAN": "rock-band",
 "Festival del Conservatorio Municipal": "youth-orchestra",
 "II Feria de Navidad de Parga": "village-fair",
 "Mercado de Navidad": "christmas-market",
 "Paseo Novo Norte: Arte en las calles": "modern-heritage",
 "Taller de animación stop motion con Fernando Cortizo": "stop-motion",
 "La Domus del Mitreo a través del tiempo": "roman-ruins",
 "Taller: Decoración y estilismo de la mesa festiva": "festive-house",
 "Jano Costas: circo y malabares": "puppet-theatre",
 "Concierto coral de Navidad": "christmas-singing",
 "Menú olvidado: sesión especial de Navidad": "festive-baking",
 "Deloreans": "rock-band",
 "Ismael Serrano: guitarra y voz": "acoustic-guitar",
 "Taller de dulces de jengibre": "gingerbread",
 "Ruta de senderismo del Agua: Parga–San Alberte": "river-hike",
 "Taller: Centros de mesa suspendidos con musgo": "hanging-moss",
 "Bienvenida al Apalpador": "apalpador",
 "Concierto de Navidad de la Joven Orquesta de Lugo Terra Nova": "youth-orchestra",
 "Xove Orquesta Tierra Nueva": "youth-orchestra",
 "Taller de repostería navideña": "festive-baking",
 "Fotografía con móvil y cámara": "mobile-photography",
 "Zumba": "zumba",
 "Las veladas del Gabinete": "community-concert",
 "Taller: El libro de Navidad congelado": "ice-book",
 "Crea+: La casa vestida de Navidad": "festive-house",
 "Tempo de Nadal: taller intergeneracional": "intergenerational",
 "Á marxe: El año en recortes": "collage",
 "Club de lectura: Xa vemos palmeiras, de Ana Cabaleiro": "book-club",
 "Encuentro 8000 Días con Pedro Piqueras, Benjamín Prado y Carlos Blanco": "literary-panel",
 "Pumuky": "family-cinema",
 "Cocina de Navidad": "festive-baking",
 "Esgrima": "fencing",
 "Paseo Novo Norte: Patrimonio milenario": "historic-walk",
 "A toda cor: A tropa do Nadal": "paper-toys",
 "A tropa do Nadal": "paper-toys",
 "Fiesta de Papá Noel en el barrio de Paradai": "santa-street",
 "Cine-concierto Caspervek": "silent-film",
 "Yoga": "yoga",
 "Los libros fugitivos": "library-hunt",
 "Cartas desde el Polo Norte": "santa-letters",
 "Laboratorio de historias: Cartas desde o Polo Norte": "santa-letters",
 "Escape room de Navidad": "escape-room",
 "O castiñeiro do Apalpador": "chestnut-craft",
 "Concierto de Ivansan": "music-club",
 "Concierto de Xabier Díaz & Adufeiras de Salitre": "folk-drums",
 "Cool Flanders": "rock-band",
 "Manualidades: ¡Navidad!": "christmas-craft",
 "Flash! · Dani García": "magic-illusion",
 "SuperKlaus": "family-cinema",
 "Juegos y cantos de Navidad": "christmas-singing",
 "Taller de Galletas Navideñas para Niños de 5 a 8 años (Christmas Cookies Workshop)": "kids-cookies",
 "Taller de Galletas Navideñas para Niños de 9 a 12 años (Christmas Cookies Workshop)": "kids-cookies",
 "Taller: Cocina de aprovechamiento navideño": "leftover-cooking",
 "Os Bolechas · O tizón de Nadal": "kids-theatre",
 "SantaClaus & Cia": "family-cinema",
 "Concierto lírico": "opera",
 "Paseo Novo Norte: Patrimonio contemporáneo": "modern-heritage",
 "Navidad Mágica": "stage-magic",
 "Concierto de Acordeireta": "accordion",
 "San Silvestre de Guitiriz": "fun-run",
 "San Silvestre · benjamín y alevín": "kids-race",
 "San Silvestre · infantil y cadete": "kids-race",
 "San Silvestre · absoluta": "adult-race",
 "Alabama Gospel Choir": "gospel",
 "Os Bolechas van á cabalgata dos Reis Magos": "three-kings",
 "Maxia de Aquí e de Acolá": "stage-magic",
 "Gaela quere ser druída": "forest-theatre",
 "Dous rombos... Pasa para a cama!": "comedy-theatre",
 "Galicia Magic Fest Viveiro": "stage-magic",
 "Johann Strauss – Gran concierto de Año Nuevo": "new-year-orchestra",
 "Galicia Magic Fest Lugo": "stage-magic",
 "Mediación civil, familiar y comunitaria (8ª edición)": "mediation",
 "Taller de acompañamiento educativo inclusivo y afectivo": "inclusive-education",
 "Bienestar Físico y Emocional": "wellness",
 "Club de Lectura antropológica 2026-2027": "anthropology-books",
 "Coa palabra na boca — María da Pontragha": "storytelling",
 "XVII Noites de Retranca": "standup",
 "El lago de los cisnes": "ballet",
 "Un siglo de magia": "stage-magic",
 "Dónde estabas entonces": "musical-theatre",
 "Gran fiesta de Fin de Año en A Milagrosa": "new-year-party",
 "III Torneo de Tenis de Mesa": "table-tennis",
 "Paseo Novo Norte: Patrimonio natural": "river-hike",
 "Geopolítica Atlántica: Asimetrías Norte-Sur": "atlantic-geopolitics",
 "Inglés para viajar por el mundo. Christmas Edition": "english-travel",
 "La emigración de Postguerra a Ultramar por el puerto de Vigo: o no sólo hubo Buenos Aires": "emigration-history",
 "CHARLAS PARA TU FUTURO PROFESIONAL. Empleo para todas las personas: programas para un mercado laboral más inclusivo": "inclusive-employment",
 "Estadística para comprender e interpretar datos": "statistics",
 "IV GALA PREMIOS MUNDO EDUSO – UNED PONFERRADA – TASOCTUR 2026": "awards-gala",
 "LO VIVIDO TAMBIÉN ES SABER “El apoyo entre iguales: de la experiencia vivida al reconocimiento profesional”": "peer-support",
 "Seminario profesional sobre Lectura Fácil": "easy-reading",
 "De Hispania a España: dos mil años de historia": "roman-history",
 "Semana Santa Viveirense. Patrimonio, cultura y tradición.": "holy-week",
 "Belén de cumbre del Pico Tres Bispos": "mountain-nativity",
 "Taller contra la desinformación": "media-literacy",
 "Concierto familiar de Mamá Cabra": "family-concert",
 "BACK TO… · Yaser, Alex G y Borjita": "new-year-party",
 "Concierto de Muñeca Rusa": "rock-band",
 "Concierto de Flora + Lu Gambinos": "rock-band",
 "Concierto de Ángel Stanich": "acoustic-guitar",
 "Concierto de Levitants": "rock-band",
 "Presentación y recital: Galiciaplanismo caníbal": "literary-panel",
 "Festival Morrovisión 2026": "musical-theatre",
 "Jorobados del Miño en vivo": "music-club",
 "Fiesta de Año Nuevo 2027": "new-year-party",
 "Concierto de Dulce Castigo": "rock-band"
};
function activityPhoto(e, detailed=true){
 const key=typeof e.title==='object'&&e.title!==null?(e.title.es||e.title.gl):e.title;
 if(detailed&&e.date<='2027-01-31'&&(e.end_date||e.date)>='2026-12-01'&&Object.prototype.hasOwnProperty.call(detailedPhotos,key))return './images/activities/specific/'+detailedPhotos[key]+'.webp';
 if(detailed&&key==='Atlántica Wrestling Esmorga')return './images/activities/sport.webp';
 if(detailed&&key==='Armonías a ciegas: gran cata antes de Nochebuena')return './images/activities/food.webp';
 const title=norm(typeof e.title==='object'&&e.title!==null?[e.title.gl,e.title.es].join(' '):e.title);
 const matched=photoRules.find(([,pattern])=>pattern.test(title));
 return './images/activities/'+(matched?.[0]||categoryPhoto[e.category]||'course')+'.webp';
}
function originalPhoto(e){
 const local=typeof e.image_path==='string'&&/^images\/events\/[a-z0-9][a-z0-9_-]*\.webp$/.test(e.image_path)?'./'+e.image_path:null;
 const credited=typeof e.image_credit==='string'&&e.image_credit.trim();
 // Only approved direct HTTPS images are embedded; other original images remain source links.
 const remote=credited&&safeLink(e.image_permission_url)?safeLink(e.image_url):null;
 return credited?(local||remote):null;
}
// Official club marks are an event-specific fallback, never AI-generated.
function clubLogo(e){
 if(e.category!=='Deporte'&&!e.tags?.includes('Competicions'))return null;
 if(typeof e.club_logo_credit!=='string'||!e.club_logo_credit.trim()||!safeLink(e.club_logo_permission_url))return null;
 const local=typeof e.club_logo_path==='string'&&/^images\/clubs\/[a-z0-9][a-z0-9_-]*\.webp$/.test(e.club_logo_path)?'./'+e.club_logo_path:null;
 return local||safeLink(e.club_logo_url);
}
function openPoster(src,title,trigger){
 const dialog=document.createElement('dialog');
 const close=document.createElement('button'), image=document.createElement('img'), zoom=document.createElement('button'), viewport=document.createElement('div');
 const es=document.documentElement.lang==='es';
 dialog.setAttribute('aria-label',title|| (es?'Imagen original':'Imaxe orixinal'));
 dialog.style.cssText='width:min(96vw,1000px);max-width:96vw;max-height:94dvh;padding:12px;border:0;border-radius:12px;background:#202020;color:white;';
 close.type=zoom.type='button';close.textContent=es?'Cerrar ×':'Pechar ×';zoom.textContent='Zoom +';
 viewport.style.cssText='overflow:auto;max-height:78dvh;touch-action:pan-x pan-y pinch-zoom;';
 image.alt=title;image.referrerPolicy='no-referrer';image.style.cssText='display:block;width:auto;height:auto;max-width:100%;max-height:76dvh;margin:auto;object-fit:contain;';
 image.src=src;let enlarged=false;
 zoom.onclick=()=>{enlarged=!enlarged;image.style.maxWidth=enlarged?'none':'100%';image.style.maxHeight=enlarged?'none':'76dvh';image.style.width=enlarged?'200%':'auto';zoom.textContent=enlarged?'Zoom −':'Zoom +';};
 close.onclick=()=>dialog.close();dialog.addEventListener('click',ev=>{if(ev.target===dialog)dialog.close();});
 dialog.addEventListener('close',()=>{dialog.remove();trigger.focus();},{once:true});
 viewport.append(image);dialog.append(close,zoom,viewport);document.body.append(dialog);dialog.showModal();close.focus();
}
function cardPhoto(e){
 const figure=el('figure','card-photo'),img=el('img'),caption=el('figcaption',null,t('imageIllustrative'));
 const fallback=activityPhoto(e),generic=activityPhoto(e,false),specific=originalPhoto(e),logo=clubLogo(e);
 img.alt=specific?(display(e.image_alt)||display(e.title)):'';
 img.loading='lazy';img.decoding='async';img.width=380;img.height=252;
 img.referrerPolicy='no-referrer';
 const useIllustration=()=>{img.style.objectFit='';img.style.background='';img.style.padding='';img.alt='';caption.textContent=t('imageIllustrative');if(fallback!==generic)img.addEventListener('error',()=>{img.src=generic},{once:true});img.src=fallback};
 const useFallback=()=>{figure.classList.remove('original');const button=figure.querySelector('button');if(button)button.replaceWith(img);if(logo){img.alt=(lang==='es'?'Escudo oficial: ':'Escudo oficial: ')+display(e.title);caption.textContent=e.club_logo_credit;img.style.objectFit='contain';img.style.background='#fff';img.style.padding='12px';img.addEventListener('error',useIllustration,{once:true});img.src=logo;}else useIllustration();};
 if(specific){
   figure.classList.add('original');caption.textContent=e.image_credit;
   img.addEventListener('error',useFallback,{once:true});img.src=specific;
 }else useFallback();
 if(specific){
   const button=el('button');button.type='button';button.style.cssText='display:block;width:100%;padding:0;border:0;background:transparent;cursor:zoom-in;';
   button.setAttribute('aria-label',(document.documentElement.lang==='es'?'Ampliar imagen original: ':'Ampliar imaxe orixinal: ')+display(e.title));
   button.addEventListener('click',()=>openPoster(specific,display(e.title),button));
   button.append(img);figure.append(button,caption);
 }else figure.append(img,caption);
 return figure;
}
function card(e){
 const a=el('article','card');a.dataset.eventId=eventIdentity(e);a.dataset.sourceUrl=e.source_url;const head=el('div','card-head');head.append(el('span','card-category',t(e.category)),el('span','price'+(e.price===0?' free':''),priceLabel(e)));
 a.append(cardPhoto(e),head,el('h3',null,display(e.title)),el('p','activity-summary',activitySummary(e)));const meta=el('div','meta');let dates=selectedDay&&!allMode&&!$('activities').hidden?dateLabel(selectedDay):dateLabel(e.date);if(e.end_date&&e.end_date!==e.date)dates=t('period')+': '+dateLabel(e.date)+' – '+dateLabel(e.end_date);
 if(e.end_date&&e.date<todayISO)dates=t('ongoing')+' · '+dates;
 meta.append(el('div','date-line',dates));
 if(!e.sessions?.length&&!e.schedule_note)meta.append(el('div',null,e.time?(e.time+(e.end_time?' – '+e.end_time:'')):t('noTime')));
 meta.append(el('div',null,locationLabel(e)),el('div',null,[t(modes[e.modality]||'physical'),t(e.audience),e.age_range].filter(Boolean).join(' · ')));
 const schedule=schedulePanel(e);if(schedule)meta.append(schedule);
 if(e.organizer&&e.organizer!==e.venue)meta.append(el('div',null,e.organizer));const access=confirmedAccess(e);meta.append(el('div','accessibility-note',access.length?access.map(k=>t(accessKeys[k])).join(' · '):t('unknownAccess')));if(e.accessibility_note)meta.append(el('div','accessibility-note',display(e.accessibility_note)));a.append(meta);if(e.description&&display(e.description)!==activitySummary(e)){const detail=el('details','description-details');detail.append(el('summary',null,t('showMore')),el('p','desc',display(e.description)));a.append(detail)}if(e.price_note)a.append(el('p','desc',display(e.price_note)));
 const actions=el('div','buttons'),src=link(t(e.original_image_url===e.source_url?'sourceWithPhoto':'source'),e.source_url),reg=link(t('register'),e.registration_url,true),original=e.original_image_url!==e.source_url?link(t('originalImage'),e.original_image_url||e.image_url):null;if(src)actions.append(src);if(reg&&e.registration_url!==e.source_url)actions.append(reg);if(original){original.classList.add('original-link');actions.append(original)}for(const url of e.additional_sources||[]){const extra=link(t('otherSources'),url);if(extra)actions.append(extra)}a.append(actions);return a;
}
function render(){
 refreshCategoryChips();refreshAgeChips();
 const rows=filtered(),{start,end}=drawCalendar(rows);
 const matches=allMode?rows:rows.filter(e=>{const days=calendarDays(e,start,end);return selectedDay?days.includes(selectedDay):days.length>0});
 $('heading').textContent=allMode?t('upcoming'):selectedDay?dateLabel(selectedDay):t('monthResults');
 $('allUpcoming').textContent=allMode?t('thisMonth'):t('allUpcoming');
 $('resultCount').textContent=loading||failed?'':matches.length+' '+t('count');
 $('items').replaceChildren();
 $('loadStatus').textContent=loading?t('loading'):failed?t('error'):'';
 if(!loading&&!failed){if(!matches.length)$('items').append(el('p','empty',t('empty')));else matches.slice().sort((a,b)=>a.date.localeCompare(b.date)||(a.time||'').localeCompare(b.time||'')).forEach(e=>$('items').append(card(e)))}
 renderSources();
}
function renderSources(){
 const q=norm($('sourceQuery').value),kind=$('sourceType').value;
 const list=sources.filter(e=>(!kind||e.kind===kind)&&(!q||norm([e.name,e.area,...(e.topics||[]),t(e.kind)].join(' ')).includes(q)));
 $('sourceCount').textContent=sourceFailed?t('sourceError'):list.length+' '+t('directoryCount');
 $('sourceItems').replaceChildren();list.forEach(e=>{const item=el('div','source-item'),a=link(e.name,e.url);if(a)item.append(a);else item.append(el('strong',null,e.name));item.append(el('p',null,[e.area,t(e.kind),t(e.status)].join(' · ')),el('p',null,(e.topics||[]).join(' · ')));if(e.website_url){const website=link(t('municipalWebsite'),e.website_url);if(website)item.append(website);else item.append(el('p',null,t('municipalWebsite')+': '+e.website_url))}$('sourceItems').append(item)});
}
function moveMonth(n){monthCursor.setMonth(monthCursor.getMonth()+n);selectedDay=null;allMode=false;render()}
$('prevMonth').onclick=()=>moveMonth(-1);$('nextMonth').onclick=()=>moveMonth(1);$('today').onclick=()=>{monthCursor=parse(todayISO);monthCursor.setDate(1);selectedDay=todayISO;allMode=false;render()};
$('allUpcoming').onclick=()=>{allMode=!allMode;selectedDay=null;render()};
$('lang').onclick=()=>{lang=lang==='gl'?'es':'gl';try{localStorage.setItem('qf-language',lang)}catch{}setLabels();render()};
['q','town','province','audience','modality','price','accessibility','sportMode'].forEach(id=>$(id).addEventListener('input',()=>{selectedDay=null;render()}));
$('kind').addEventListener('change',()=>{const cat=$('kind').value;$('kind').value='';if(cat)toggleCategory(cat);else{chosenCategories.clear();selectedDay=null;render()}});
$('reset').onclick=()=>{chosenCategories.clear();selectedAges.clear();['q','town','province','kind','audience','modality','price','accessibility','sportMode'].forEach(id=>$(id).value='');selectedDay=null;allMode=false;render()};
$('sourceQuery').oninput=renderSources;$('sourceType').oninput=renderSources;
setLabels();render();
fetch('./events.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error(r.status);return r.json()}).then(data=>{if(!Array.isArray(data))throw Error('invalid events');events=data.filter(e=>e.verified===true&&typeof e.date==='string'&&(e.end_date||e.date)>=todayISO&&safeLink(e.source_url));loading=false;setLabels();render()}).catch(()=>{loading=false;failed=true;render()});
fetch('./directory.json').then(r=>{if(!r.ok)throw Error(r.status);return r.json()}).then(data=>{if(!Array.isArray(data.sources))throw Error('invalid directory');sources=data.sources;renderSources()}).catch(()=>{sourceFailed=true;renderSources()});

