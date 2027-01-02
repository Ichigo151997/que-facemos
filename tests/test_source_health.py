import sys
import unittest
from pathlib import Path
from unittest.mock import patch

with patch.object(sys, 'path', [str(Path(__file__).resolve().parents[1]/'scripts'), *sys.path]):
    from scripts.check_sources import retain_history, canonical_url, summarize_sources

class SourceHealthTests(unittest.TestCase):
    def test_rotation_retains_history_and_resets_errors(self):
        old={'a':{'status':'error','checks':2,'consecutive_errors':2},'b':{'status':'reachable_not_import_verified','checks':1},'removed':{}}
        result=retain_history(old,{'a':{'status':'reachable_not_import_verified'}},'2027-01-01',['a','b'])
        self.assertEqual(result['a']['checks'],3)
        self.assertEqual(result['a']['consecutive_errors'],0)
        self.assertEqual(result['b'],old['b'])
        self.assertNotIn('removed',result)
        result=retain_history(result,{'a':{'status':'error'}},'2027-01-02',['a','b'])
        self.assertEqual(result['a']['consecutive_errors'],1)

    def test_canonical_url_preserves_query_and_normalizes_safe_variants(self):
        self.assertEqual(canonical_url('http://EXAMPLE.COM/agenda/#calendar'), 'https://example.com/agenda')
        self.assertEqual(canonical_url('https://example.com/agenda/?page=1'), 'https://example.com/agenda?page=1')
        self.assertNotEqual(canonical_url('https://example.com/?page=1'), canonical_url('https://example.com/?page=2'))
        self.assertEqual(canonical_url('https://example.com:443/a/'), 'https://example.com/a')

    def test_summary_counts_unique_urls_not_rows(self):
        rows = [
            {'name':'A','url':'https://a.test/','status':'not_checked_this_run'},
            {'name':'B','url':'https://a.test/','status':'not_checked_this_run'},
            {'name':'C','url':'https://b.test/','status':'not_checked_this_run'},
            {'name':'D','url':None,'status':'manual_review'},
        ]
        history = {
            'https://a.test/':{'status':'reachable_not_import_verified'},
            'https://b.test/':{'status':'error'},
        }
        summary = summarize_sources(rows, history, {'https://a.test/', 'https://b.test/'})
        self.assertEqual(summary['source_rows'], 4)
        self.assertEqual(summary['unique_urls_configured'], 2)
        self.assertEqual(summary['duplicate_url_rows'], 1)
        self.assertEqual(summary['manual_review_rows'], 1)
        self.assertEqual(summary['unique_urls_reachable'], 1)
        self.assertEqual(summary['unique_urls_error'], 1)
        self.assertEqual(summary['unique_urls_not_observed'], 0)
