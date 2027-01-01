import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from import_events import library_ics_times, enrich_library_candidate

ICS='BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:20270109T110000Z\nDTEND:20270109T120000Z\nEND:VEVENT\nEND:VCALENDAR'

class LibraryCalendarTests(unittest.TestCase):
    def test_utc_conversion(self):
        start,end=library_ics_times(ICS)
        self.assertEqual(start.isoformat(),'2027-01-09T12:00:00+01:00')
        self.assertEqual(end.hour,13)
    def test_cancelled(self):
        with self.assertRaises(ValueError):
            library_ics_times(ICS.replace('END:VEVENT','STATUS:CANCELLED\nEND:VEVENT'))
    def test_unknown_timezone(self):
        with self.assertRaises(ValueError):
            library_ics_times(ICS.replace('110000Z','110000'))
    def test_detail(self):
        url='https://bibliotecas.xunta.gal/gl/lugo/axenda/contos'
        result=enrich_library_candidate({'url':url,'status':'pending_review'},lambda u: ICS if u.endswith('.ics') else '<a href="/calendar.ics">ICS</a>')
        self.assertEqual(result['calendar_start'],'2027-01-09T12:00:00+01:00')
        self.assertEqual(result['status'],'pending_review')

    def test_xunta_unknown_duration(self):
        result=enrich_library_candidate({'url':'https://bibliotecas.xunta.gal/gl/lugo/axenda/contos',
                                         'status':'pending_review'},
            lambda u: ICS.replace('120000Z','110000Z') if u.endswith('.ics')
            else '<a href="/calendar.ics">ICS</a><a href="/musical">Music</a>')
        self.assertEqual(result['calendar_start'],'2027-01-09T12:00:00+01:00')
        self.assertNotIn('calendar_end',result)
        self.assertIn('calendar_warning',result)
        self.assertEqual(result['status'],'pending_review')

    def test_ticket_evidence_survives_bad_calendar(self):
        detail="""<p>Reserva externa</p><div class="field field--name-body">
          <p>Contos</p><p>Inscrición previa (15&nbsp;prazas)</p></div>
          <a data-views-filter-name="ticket_type">Entrada de balde</a>
          <a href="/calendar.ics">ICS</a>"""
        result=enrich_library_candidate({'url':'https://bibliotecas.xunta.gal/gl/lugo/axenda/contos'},
            lambda u: ICS.replace('120000Z','100000Z') if u.endswith('.ics') else detail)
        self.assertEqual(result['registration_evidence'],['Inscrición previa (15 prazas)'])
        self.assertEqual(result['ticket_types'],['Entrada de balde'])
        self.assertIn('detail_error',result)
        self.assertNotIn('calendar_start',result)

class LibraryPublicationTests(unittest.TestCase):
    def setUp(self):
        self.item={'title':'Contos','url':'https://bibliotecas.xunta.gal/gl/lugo/axenda/contos'}
        self.detail="""<h1>Contos</h1><article class="node node--view-mode-full">
        <div class="field--name-field-event-datetime">09 de xaneiro 2027, 12:00</div>
        <div class="field--name-field-venue">Biblioteca Pública de Lugo</div>
        <div class="field--name-field-administrative-area">Lugo</div>
        <a data-views-filter-name="ticket_type">Entrada de balde</a>
        <a href="/calendar.ics">ICS</a><article><a href="/other.ics">Other</a>
        <div class="field--name-field-event-datetime">10 de xaneiro 2027, 12:00</div>
        <a data-views-filter-name="ticket_type">Inscrición previa</a></article></article>"""
        self.ics=ICS.replace('DTSTART','SUMMARY:Contos\nLOCATION:Biblioteca Pública de Lugo, Lugo\nDTSTART')

    def event(self,detail):
        from datetime import date
        from import_events import verified_library_event
        data=enrich_library_candidate(self.item,lambda u:self.ics if u.endswith('.ics') else detail)
        return verified_library_event(data,date(2027,1,1))

    def test_ignores_related_articles(self):
        e=self.event(self.detail)
        self.assertEqual((e['date'],e['time'],e['end_time'],e['price']),('2027-01-09','12:00','13:00',0))
        self.assertFalse(e['registration_required'])

    def test_mismatches_require_review(self):
        for value in ('12:00','Contos','Biblioteca Pública de Lugo','Entrada de balde','node--view-mode-full'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.event(self.detail.replace(value,'Other'))

    def test_registration_requires_evidence(self):
        detail=self.detail.replace('<a href="/calendar.ics">','<a data-views-filter-name="ticket_type">Inscrición previa</a><a href="/calendar.ics">')
        with self.assertRaises(ValueError): self.event(detail)
        body='<div class="field--name-body"><p>Inscrición previa na sala</p></div>'
        self.assertTrue(self.event(detail.replace('<article>',body+'<article>'))['registration_required'])

    def test_cancelled_detail(self):
        with self.assertRaises(ValueError): self.event(self.detail.replace('ICS','Cancelado'))

    def test_existing_cultura_record_is_enriched_once(self):
        from import_events import merge
        incoming=self.event(self.detail)
        old={**incoming,'id':'original','source_id':'cultura:42','price':None,
             'source_url':'https://www.cultura.gal/gl/evento/42','image_url':'https://example.org/a.jpg'}
        result,added,updated=merge([old],[incoming])
        self.assertEqual((added,updated),(0,1))
        self.assertEqual(result[0]['id'],'original')
        self.assertEqual(result[0]['image_url'],old['image_url'])
        self.assertEqual(result[0]['price'],0)
        self.assertEqual(merge(result,[incoming])[1:],(0,0))
