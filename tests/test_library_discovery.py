import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from import_events import discover_library
from datetime import date

class LibraryDiscoveryTests(unittest.TestCase):
    def test_only_official_detail_links(self):
        source={'url':'https://bibliotecas.xunta.gal/gl/lugo/axenda'}
        html='<a href="/gl/lugo/axenda/contos">Contos</a><a href="/gl/lugo/axenda/contos">Contos</a><a href="https://example.org/event">Other</a>'
        result=discover_library(source,lambda url:html,date(2027,1,1))
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]['status'],'pending_review')
    def test_empty_listing_fails(self):
        with self.assertRaises(ValueError):
            discover_library({'url':'https://bibliotecas.xunta.gal/gl/lugo/axenda'},lambda url:'<html></html>',date(2027,1,1))
