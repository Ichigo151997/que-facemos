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
