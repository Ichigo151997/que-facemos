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
