import unittest
from datetime import date
from scripts.discover_agendas import discover


class AgendaTests(unittest.TestCase):
    def read(self, host, markup):
        source = dict(name='Test', url='https://' + host + '/agenda',
                      integration_strategy='daily_discovery_and_review')
        result = discover(lambda url: markup, [source], date(2027, 1, 1))
        self.assertEqual(len(result['sources']), 1)
        return result['sources'][0]

    def test_sarria_one_row_per_day(self):
        day = '<a title="<strong>2 Eventos</strong><br>Un, dous" href="/gl/turismo/que-facer/ferias-festas-eventos/día/01-03-2027/763">3</a>'
        record = self.read('www.sarria.gal', day * 2 + day.replace('01-03-2027', '12-31-2026'))
        self.assertEqual(len(record['links']), 1)
        row = record['links'][0]
        self.assertEqual((row['day'], row['listed_count']), ('2027-01-03', 2))
        self.assertIn('d%C3%ADa', row['url'])

    def test_empty_and_broken_are_different(self):
        host = 'concellodelugo.gal'
        cell = '<td id="agenda-2027-01-02" class="mini has-no-events">2</td>'
        self.assertEqual(self.read(host, cell)['status'], 'empty')
        self.assertEqual(self.read(host, '<p>Oops</p>')['status'], 'error')
        result = self.read(host, cell.replace('has-no-events','has-events'))
        self.assertEqual(result['links'][0]['day'], '2027-01-02')

    def test_provincial_disagreement_kept_for_review(self):
        row = """<article about="/gl/node/42" class="node node--type-event">
          <span class="field--name-title">Festa</span>
          <time datetime="2027-06-07">7 de xaneiro</time></article>"""
        host = 'turismo.deputacionlugo.gal'
        record = self.read(host, row * 2)
        self.assertEqual(record['status'], 'review_required')
        self.assertEqual(len(record['links']), 1)
        self.assertEqual(record['links'][0]['displayed_dates'], ['7 de xaneiro'])
        self.assertEqual(record['links'][0]['calendar_values'], ['2027-06-07'])
        self.assertEqual(self.read(host, row.replace('/gl/node/42','//other.example/'))['status'], 'error')

    def test_sarria_shared_detail_does_not_invent_sessions(self):
        import json
        from scripts.discover_agendas import sarria_details
        root = 'https://www.sarria.gal'
        path = '/gl/turismo/que-facer/ferias-festas-eventos/evento/802-aura'
        days = [dict(day='2027-01-0'+n, url=root+'/day/'+n, listed_count=1) for n in '12']
        event = {'@type':'Event', 'name':'Aura', 'url':root+path,
                 'eventStatus':'https://schema.org/EventScheduled',
                 'startDate':'2026-12-20T18:00:00+01:00','endDate':'2027-01-07T18:00:00+01:00',
                 'location':{'name':'Praza da Vila'}}
        calls = []
        def fetch(url):
            calls.append(url)
            if url == event['url']:
                return ('<h1>Aura</h1><div id="rsepro-event-location"><a>Praza da Vila</a></div>'
                        '<script type="application/ld+json">'+json.dumps(event)+'</script>')
            return '<a class="rs_event_link" href="'+path+'">Aura</a>'
        entry, = sarria_details(days, fetch)
        self.assertEqual(calls.count(event['url']), 1)
        self.assertEqual(entry['listed_days'], [d['day'] for d in days])
        self.assertEqual(entry['venue'], 'Praza da Vila')
        self.assertNotIn('sessions',entry)
        event['endDate']='2027-01-01T18:00:00+01:00'
        self.assertIn('outside',sarria_details(days,fetch)[0]['reason'])
        event['eventStatus']='https://schema.org/EventCancelled'
        self.assertIn('status',sarria_details(days,fetch)[0]['reason'])

    def test_sarria_untrusted_detail_stays_in_review(self):
        from scripts.discover_agendas import sarria_details
        day = dict(day='2027-01-01',url='https://www.sarria.gal/day',listed_count=1)
        calls = []
        def fetch(url):
            calls.append(url)
            return '<a class="rs_event_link" href="//other.example/802-aura">Aura</a>'
        entry, = sarria_details([day],fetch)
        self.assertEqual(calls,[day['url']])
        self.assertIn('counts differ',entry['reason'])

    def test_calendar_order_and_madrid_summer_time(self):
        from scripts.discover_agendas import calendar_warnings
        stamp = '2027-09-17T10:00:00Z'
        self.assertEqual(calendar_warnings([stamp], ['Vie, 17/09/2027 - 12:00']), [])
        self.assertTrue(calendar_warnings([stamp], ['Vie, 17/09/2027 - 10:00']))
        self.assertIn('End precedes start', calendar_warnings(
            [stamp, '2026-01-31T22:56:56Z'], ['17/09/2027 - 12:00', '31/01/2026 - 23:56']))
        self.assertTrue(calendar_warnings(['bad'], ['bad']))

    def test_lugo_retries_only_timeouts_once(self):
        from scripts.discover_agendas import fetch_agenda
        from urllib.error import URLError, HTTPError
        from unittest.mock import Mock
        url = 'https://concellodelugo.gal/gl/turismo/axenda-en-curso'
        fetch = Mock(side_effect=[URLError(TimeoutError()), b'ok'])
        self.assertEqual(fetch_agenda(fetch, url), b'ok')
        self.assertEqual(fetch.call_count, 2)
        for error, count in [(HTTPError(url,429,'Too many requests',{},None),1),(TimeoutError(),2)]:
            fetch = Mock(side_effect=error)
            with self.assertRaises(type(error)):
                fetch_agenda(fetch,url)
            self.assertEqual(fetch.call_count,count)

    def test_monforte_distinguishes_empty_grid_and_missing_markup(self):
        host = 'www.monfortedelemos.es'
        empty = '<td class="single-day no-entry" data-date="2027-01-03"></td>'
        self.assertEqual(self.read(host, empty)['status'], 'empty')
        self.assertEqual(self.read(host, '<p>Unavailable</p>')['status'], 'error')
        cell = '<td class="single-day" data-date="2027-01-03"><a href="/gl/node/12">Teatro</a></td>'
        record = self.read(host, cell + cell)
        self.assertEqual(len(record['links']), 1)
        self.assertEqual(record['links'][0]['day'], '2027-01-03')
        self.assertEqual(self.read(host, cell.replace('/gl/node/12','//other.example/'))['status'], 'error')

    def test_viveiro_keeps_yearless_and_archived_cards_for_review(self):
        card = '<a class="ev" href="/eventos/festa/"><h2>Festa</h2><ul><li>Praza</li><li>3 de maio</li></ul></a>'
        past = card.replace('festa/', 'outra/').replace('maio','maio de 2026')
        record = self.read('viveiro.gal', card + card + past)
        self.assertEqual(record['status'], 'review_required')
        first, second = record['links']
        self.assertIn('Year missing', first['warnings'][0])
        self.assertEqual(second['warnings'], ['Past edition'])
        self.assertNotIn('date', first)
        self.assertEqual(first['venue'], 'Praza')
