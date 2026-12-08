import argparse
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
import main
from run_daily import run_daily

class DailyTests(unittest.TestCase):
    def test_retry_then_success_then_skip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);now=datetime(2026,10,5,15,30)
            failed=Mock(return_value=SimpleNamespace(returncode=1))
            self.assertEqual(run_daily(root,now,root,failed),1)
            self.assertFalse((root/'.daily_run.json').exists())
            report=root/'ai_research_digest_2026-10-05.html'
            def success(*a,**kw): report.write_text('report');return SimpleNamespace(returncode=0)
            runner=Mock(side_effect=success)
            self.assertEqual(run_daily(root,now,root,runner),0)
            self.assertEqual(run_daily(root,now,root,runner),0)
            self.assertEqual(runner.call_count,1)

    def test_before_nine_skips(self):
        runner=Mock()
        self.assertEqual(run_daily(now=datetime(2026,10,5,8),runner=runner),0)
        runner.assert_not_called()

    def test_missing_output_does_not_mark_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.assertEqual(run_daily(root,datetime(2026,10,5,9),root,Mock(return_value=SimpleNamespace(returncode=0))),1)
            self.assertFalse((root/'.daily_run.json').exists())

    def test_all_sources_failed_is_failure(self):
        with patch.object(main,'load_dotenv'),patch.object(main,'parse_args',return_value=argparse.Namespace(output=None)),patch.object(main,'load_recent_history',return_value={}),patch.object(main,'fetch_all_feeds',return_value=([],[f'{name}: source unavailable' for name in [*main.FEEDS,'Hugging Face Models']])):
            self.assertEqual(main.main(),1)

    def test_quiet_day_writes_report_without_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'report.html'
            with patch.object(main,'load_dotenv'),patch.object(main,'parse_args',return_value=argparse.Namespace(output=out)),patch.object(main,'load_recent_history',return_value={}),patch.object(main,'fetch_all_feeds',return_value=([],[])),patch.object(main,'save_history') as save:
                self.assertEqual(main.main(),0)
                self.assertIn('No new eligible items',out.read_text())
                save.assert_not_called()

    def test_healthcare_profile_has_own_marker_and_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);now=datetime(2026,10,5,10)
            report=root/'ai_healthcare_digest_2026-10-05.html'
            def success(cmd,**kw): report.write_text('report');return SimpleNamespace(returncode=0)
            runner=Mock(side_effect=success)
            self.assertEqual(run_daily(root,now,root,runner,profile='healthcare'),0)
            self.assertIn('--profile',runner.call_args[0][0])
            self.assertTrue((root/'.daily_run_healthcare.json').exists())
            self.assertFalse((root/'.daily_run.json').exists())

    def test_healthcare_render_uses_title_and_spotlight(self):
        main.apply_profile('healthcare')
        try:
            article=main.Article(source='HIT Consultant',title='Health system deploys ambient AI scribe',link='https://example.com/a',published='today',source_text='HIT Consultant reports a hospital rollout of an ambient scribe across clinics.',is_research=False,extraction_quality='rss_summary')
            headline=main.Article(source='Scribe & RCM headlines',title='Payer adds AI to prior authorization - Example News',link='https://news.google.com/x',published='today',source_text='',is_research=False,content_type='Headline',source_tier='aggregator')
            page=main.render_html({'executive_summary':'x'},[article,headline],[])
            self.assertIn('AI in Healthcare Digest',page)
            self.assertIn('Spotlight: scribes, RCM and agents',page)
            self.assertIn('Headline only',page)
            self.assertTrue(main.history_path().name.endswith('_healthcare.json'))
        finally:
            main.apply_profile('general')

if __name__=='__main__':unittest.main()
