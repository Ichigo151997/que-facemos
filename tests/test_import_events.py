import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from scripts import import_events as imp
from scripts.validate_events import validate

TODAY=date(2026,12,17)
def sample(title='Exemplo',time='10:00'):
    return {'title':{'gl':title,'es':title},'date':'2026-12-22','time':time,'source_url':'https://example.org/program','town':'Lugo','venue':'Casa','category':'Cultura','audience':'all','modality':'presencial','verified':True,'verified_on':'2026-12-17','price':None}

class ImportTests(unittest.TestCase):
    def test_international_host_uses_same_dns_name_for_robots_and_page(self):
        fetch=imp.Fetcher()
        with patch.object(fetch,'_request',side_effect=[b'User-agent: *\nDisallow: /private',b'ok']) as request:
            self.assertEqual(fetch('https://www.fonmiña.es/agenda'),b'ok')
            with self.assertRaisesRegex(ValueError,'robots.txt'):
                fetch('https://www.fonmiña.es/private')
            self.assertEqual([call.args[0] for call in request.call_args_list],
                             ['https://www.xn--fonmia-0wa.es/robots.txt','https://www.xn--fonmia-0wa.es/agenda'])

    def test_https_validation(self):
        for url in ['http://example.com','javascript:alert(1)','https://user@a.com','https://']:
            self.assertFalse(imp.safe_https(url))
        self.assertTrue(imp.safe_https('https://www.cultura.gal/gl/axenda'))
    def test_no_validated_sources_keeps_events_unchanged(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp); events=folder/'events.json'; sources=folder/'sources.json'
            initial=[sample()]; events.write_text(json.dumps(initial)); sources.write_text('{"sources":[]}')
            with patch.object(imp,'EVENTS',events),patch.object(imp,'SOURCES',sources):
                report,result=imp.import_events(dry_run=True,today=TODAY)
            self.assertEqual(json.loads(events.read_text()),initial)
            self.assertEqual(report['added'],0)
    def test_shared_program_and_different_sessions(self):
        a,b,c=sample('Obradoiro','10:00'),sample('Outra actividade','10:00'),sample('Obradoiro','11:00')
        self.assertFalse(validate([a,b,c]))
        self.assertTrue(validate([a,a.copy()]))
        rows,added,updated=imp.merge([a],[a,b,c,b])
        self.assertEqual((added,updated,len(rows)),(2,0,3))
    def test_reject_invalid_dates_and_unverified(self):
        self.assertTrue(validate([{**sample(),'date':'2027-02-30','verified':False}]))
    def test_cross_language_duplicate_and_ambiguous_match(self):
        old={**sample('Concerto: Música das estrelas'),'title':{'gl':'Concerto: Música das estrelas','es':'Concierto: Música de las estrellas'},'id':'qf-'+'a'*24}
        incoming={**sample('Música das estrelas'),'source_url':'https://example.net/another'}
        rows,added,updated=imp.merge([old],[incoming],review=[],metrics={'matched_existing':0,'possible_duplicates':0})
        self.assertEqual(added,0);self.assertEqual(rows[0]['id'],old['id']);self.assertIn(incoming['source_url'],rows[0]['additional_sources'])
        other={**incoming,'time':'11:00'}
        rows,added,_=imp.merge([old],[other]);self.assertEqual(added,1)
    def test_coruna_major_requires_details_and_skips_cancellations(self):
        markup='''<li class="listadoEvento"><header><h1 property="name"><a href="/cultura/es/suceso/42">Gira Nacional</a></h1></header><meta property="startDate" content="2027-01-16 00:00:00"/><meta property="endDate" content="2027-01-16 00:00:00"/><p property="location"><span property="name">Coliseum</span><span property="addressLocality">A Coruña</span></p><section class="horario"><div property="duration"><p>21.00 h</p></div></section></li>'''
        events,review=imp.parse_coruna_major('<ul>'+markup+'</ul>',TODAY)
        self.assertEqual(len(events),1);self.assertEqual(events[0]['audience'],'unknown');self.assertEqual(events[0]['province'],'A Coruña')
        doc=markup.replace('<h1 property="name"><a href="/cultura/es/suceso/42">Gira Nacional</a></h1>','<h1 property="name">Gira Nacional</h1>')
        self.assertEqual(imp.verify_coruna_major(events[0],doc)['time'],'21:00')
        with self.assertRaises(ValueError):imp.verify_coruna_major(events[0],doc.replace('21.00','20.00'))
        events,review=imp.parse_coruna_major('<ul>'+markup.replace('Gira Nacional','Aplazamiento Gira Nacional')+'</ul>',TODAY)
        self.assertFalse(events);self.assertEqual(len(review),1)
    def test_date_formats(self):
        for s,expected in [('del 11 al 14 de enero de 2027',('2027-01-11','2027-01-14')),('del 17 de diciembre de 2026 al 4 de febrero de 2027',('2026-12-17','2027-02-04')),('18 de diciembre de 2026',('2026-12-18','2026-12-18'))]:
            self.assertEqual(tuple(d.isoformat() for d in imp.parse_uned_date(s)),expected)
        with self.assertRaises(ValueError): imp.parse_uned_date('enero')
    def test_cultura_requires_actual_lugo_location_and_date(self):
        tpl='<item><title>{}</title><link>https://www.cultura.gal/gl/evento/1/2/{}</link><description>&lt;div class="info"&gt;{}&lt;br /&gt;Biblioteca - {} - {}&lt;br /&gt;&lt;/div&gt;</description><pubDate>Sat, 19 Dec 2026 12:00:00 +0100</pubDate></item>'
        feed='<rss><channel>'+tpl.format('Obradoiro',5,'19 de decembro, 12:00','Lugo','Lugo')+tpl.format('Other',6,'19 de decembro, 12:00','Vigo','Pontevedra')+tpl.format('Bad',7,'18 de decembro, 12:00','Lugo','Lugo')+'</channel></rss>'
        events,review=imp.parse_cultura(feed.encode(),TODAY)
        self.assertEqual(len(events),1);self.assertEqual(len(review),1);self.assertEqual(events[0]['time'],'12:00')
    def test_cultura_original_image_validation_and_priority(self):
        e=sample('Exemplo')
        e['source_url']='https://www.cultura.gal/gl/evento/1/2/3'
        e['source_id']='cultura:3'
        jpg='https://www.cultura.gal/sites/default/files/images/evento/cartel.jpg'
        imp.attach_cultura_image(e,['https://other.example/a.jpg','/sites/default/files/images/evento/logo.jpg',jpg])
        self.assertEqual(e['image_url'],jpg)
        self.assertFalse(validate([e]))
        self.assertTrue(validate([{**e,'image_permission_url':'http://example.org'}]))
        other={**e,'image_url':'https://www.cultura.gal/sites/default/files/images/evento/novo.jpg','image_credit':'Novo','original_image_url':'https://www.cultura.gal/sites/default/files/images/evento/novo.jpg'}
        rows,_,_=imp.merge([e],[other])
        self.assertEqual(rows[0]['image_url'],jpg)
        self.assertEqual(rows[0]['image_credit'],e['image_credit'])
        rows,_,_=imp.merge([e],[{k:v for k,v in e.items() if not k.startswith('image_') and k!='original_image_url'}])
        self.assertEqual(rows[0]['original_image_url'],jpg)
        approved={**sample('Manual'),'image_path':'images/events/organizador.webp','image_credit':'Organizador'}
        new={**approved,'image_path':'images/events/incorrecta.webp','image_credit':'Outra foto','source_id':'cultura:5'}
        rows,_,_=imp.merge([approved],[new])
        self.assertEqual(rows[0]['image_path'],approved['image_path'])
    def test_cultura_detail_requires_matching_title_and_event_image(self):
        e=sample()
        e['source_url']='https://www.cultura.gal/gl/evento/1/2/3'
        meta='<meta property="og:image" content="/sites/default/files/images/evento/cartel.jpg">'
        imp.enrich_cultura_image(e,f'<html><head>{meta}</head><body><h1>Outro evento</h1></body></html>')
        self.assertNotIn('image_url',e)
        imp.enrich_cultura_image(e,f'<html><head>{meta}</head><body><h1>Evento: Exemplo</h1></body></html>')
        self.assertTrue(e['image_url'].endswith('/cartel.jpg'))
    def test_uned_program_exact_nonconsecutive_and_split_sessions(self):
        doc=imp.parse_html("""<ul id="programa">
          <li><span class="fechas_programa">lunes, 11 de enero</span><ul><li><span class="h">10:00-11:00 h.</span></li><li><span class="h">15:00-17:00 h.</span></li></ul></li>
          <li><span class="fechas_programa">jueves, 14 de enero</span><ul><li><span class="h">16:30-19:30 h.</span></li></ul></li>
        </ul>""")
        expected=[{'date':'2027-01-11','time':'10:00','end_time':'11:00'},{'date':'2027-01-11','time':'15:00','end_time':'17:00'},{'date':'2027-01-14','time':'16:30','end_time':'19:30'}]
        self.assertEqual(imp.parse_uned_program(doc,date(2027,1,11),date(2027,1,14)),expected)
        self.assertEqual(imp.parse_uned_program(doc,date(2027,1,12),date(2027,1,14)),[])
        e={**sample(),'date':'2027-01-11','end_date':'2027-01-14','sessions':expected}
        self.assertFalse(validate([e]))
        self.assertTrue(validate([{**e,'sessions':[{'date':'2027-01-15'}]}]))
        self.assertTrue(validate([{**e,'sessions':[expected[0],expected[0]]}]))
        self.assertTrue(validate([{**e,'sessions':[{'date':'2027-01-11','time':'17:00','end_time':'16:00'}]}]))
        e['source_id']='uned:1'
        fresh={k:v for k,v in e.items() if k!='sessions'}
        rows,_,_=imp.merge([e],[fresh])
        self.assertEqual(rows[0]['sessions'],expected)
        rows,_,_=imp.merge([e],[{**fresh,'date':'2027-01-20','end_date':'2027-01-21'}])
        self.assertNotIn('sessions',rows[0])
    def test_uned_geo_and_modalities(self):
        card='<div class="contenidoActividad"><div class="tituloActividad">Curso {}</div><a href="/actividad/idactividad/{}">Ficha</a><div class="fechaActividad">del 11 al 14 de enero de 2027</div><div class="nombreTipologia">Extensión Universitaria</div><div class="etiquetaCentroActividad">{}</div><div class="modalidadActividad">{}</div></div>'
        page=('<div>'+card.format('Lugo',1,'Lugo','Presencial')+card.format('Otro',2,'Madrid','Presencial')+card.format('Remoto',3,'Madrid','Online o presencial')+'</div>').encode()
        events,review=imp.parse_uned_listing(page,TODAY)
        self.assertFalse(review);self.assertEqual([e['town'] for e in events],['Lugo','Online'])
        self.assertEqual([e['modality'] for e in events],['presencial','online'])
    def test_detail_price_and_registration(self):
        e=imp.base('Curso','Lugo','UNED Lugo',date(2027,1,11),'https://extension.uned.es/actividad/idactividad/1','Cursos','adult','online',TODAY,source_id='uned:1')
        e['end_date']='2027-01-14'
        data=b'<div><h2 itemprop="name">Curso</h2><span itemprop="description" content="Actividad Online">Online</span><dl><dt>Lugar y fechas</dt><dd>Del 11 al 14 de enero de 2027<br>De 16:30 a 19:30 h.</dd></dl><table class="tabla_precios"><thead><tr><th></th><th idtipousuario="2">Other</th><th idtipousuario="1">Ord</th></tr></thead><tbody><tr><th>Precio</th><td content="5">5</td><td content="35">35</td></tr></tbody></table><a href="https://extension.uned.es/inscripcion/idactividad/1">Matricula</a></div>'
        actual=imp.enrich_uned(e,data)
        self.assertEqual(actual['price'],35);self.assertEqual(actual['time'],'16:30');self.assertIn('registration_url',actual)

    def test_press_discovery_never_counts_as_verified_import(self):
        source={'name':'Press','url':'https://example.org/agenda','type':'press_discovery','status':'validated'}
        with tempfile.TemporaryDirectory() as temp:
            events=Path(temp)/'events.json'
            events.write_text(json.dumps([sample()]))
            with patch.object(imp,'EVENTS',events):
                for markup,expected in [
                    ('<a href="/noticia/1">Concierto de música en Lugo</a>','partial'),
                    ('<html><body>No links</body></html>','error')]:
                    if expected=='error':
                        with self.assertRaises(RuntimeError):
                            imp.import_events(dry_run=True,today=TODAY,sources={'sources':[source]},fetch=lambda url:markup)
                    else:
                        report,result=imp.import_events(dry_run=True,today=TODAY,sources={'sources':[source]},fetch=lambda url:markup)
                        self.assertEqual(report['results'][0]['status'],expected)
                        self.assertEqual(report['results'][0]['verified'],0)
                        self.assertEqual(report['results'][0]['integration_mode'],'discovery_only')
                        self.assertEqual(report['added'],0)

if __name__=='__main__': unittest.main()

