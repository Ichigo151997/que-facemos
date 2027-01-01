import sys
import unittest
from pathlib import Path
from unittest.mock import patch

with patch.object(sys, 'path', [str(Path(__file__).resolve().parents[1]/'scripts'), *sys.path]):
    from scripts.check_sources import retain_history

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
