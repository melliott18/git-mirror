import importlib.util
from pathlib import Path
import unittest
s=importlib.util.spec_from_file_location('dispatch',Path(__file__).parents[1]/'scripts/mirror/dispatch.py')
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class DispatchTest(unittest.TestCase):
 def test_oldest_due_fairness_and_disabled(self):
  repos=[{'source_id':1,'enabled':True},{'source_id':2,'enabled':True},{'source_id':3,'enabled':False}]
  self.assertEqual(m.choose_due(repos,{'1':9800,'2':200},10000),'2')
  self.assertIsNone(m.choose_due(repos,{'1':9800,'2':9900},10000))
 def test_longer_interval_does_not_block_next_repo(self):
  repos=[{'source_id':1,'enabled':True,'interval_seconds':14400},{'source_id':2,'enabled':True}]
  self.assertEqual(m.choose_due(repos,{'1':200,'2':300},10000),'2')
 def test_reject_unit_name_injection(self):
  with self.assertRaises(ValueError):m.choose_due([{'source_id':'1;reboot','enabled':True}],{},1000)
