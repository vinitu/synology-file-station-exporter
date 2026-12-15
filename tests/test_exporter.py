import sys
import json
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import exporter

class FakeClient:
    def __init__(self,*args): pass
    def __enter__(self): return self
    def __exit__(self,*args): return None
    def call(self,*args,**kwargs):
        assert json.loads(args[3]['additional']) == ['volume_status']
        return {'total':1,'shares':[{'name':'share"one','additional':{'volume_status':{'totalspace':100,'freespace':25,'readonly':False}}}]}

class ExporterTests(unittest.TestCase):
    def test_capacity_metrics_and_escaped_label(self):
        with patch.object(exporter,'Client',FakeClient):
            result=exporter.collect().decode()
        self.assertIn('synology_filestation_scrape_success 1',result)
        self.assertIn('synology_filestation_volume_free_bytes{share="share\\"one"} 25',result)
        self.assertIn('synology_filestation_volume_total_bytes{share="share\\"one"} 100',result)

    def test_failed_scrape_is_visible(self):
        with patch.object(exporter,'Client',side_effect=RuntimeError('sensitive')):
            result=exporter.collect().decode()
        self.assertIn('synology_filestation_scrape_success 0',result)
        self.assertNotIn('sensitive',result)

if __name__ == '__main__': unittest.main()
