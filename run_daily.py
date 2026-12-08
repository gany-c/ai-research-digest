"""Retry the daily digests after 9 AM until successful, without duplicate runs."""
import fcntl
import json
import logging
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# profile name -> (report file prefix, success-marker file)
REPORTS = {
    'general': ('ai_research_digest', '.daily_run.json'),
    'healthcare': ('ai_healthcare_digest', '.daily_run_healthcare.json'),
}

def run_daily(root=ROOT, now=None, desktop=None, runner=subprocess.run, profile='general'):
    now = now or datetime.now().astimezone()
    if now.hour < 9:
        return 0
    today = now.date().isoformat()
    prefix, state_name = REPORTS[profile]
    report = (desktop or Path.home() / 'Desktop') / f'{prefix}_{today}.html'
    state_path = root / state_name
    with (root / '.daily_run.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        try:
            state = json.loads(state_path.read_text()) if state_path.exists() else {}
            if not isinstance(state, dict):
                state = {}
        except (ValueError, OSError):
            state = {}
        if state.get('completed') == today and report.is_file():
            return 0
        logging.info('Daily %s digest attempt for %s', profile, today)
        command = ['/bin/bash', str(root / 'run_digest_cron.sh')]
        if profile != 'general':
            command += ['--profile', profile]
        result = runner(command, cwd=root)
        if result.returncode:
            logging.error('%s digest failed; next scheduled check will retry', profile)
            return result.returncode
        if not report.is_file():
            logging.error('Digest exited successfully but expected report is missing: %s', report)
            return 1
        temporary = state_path.with_suffix('.json.tmp')
        temporary.write_text(json.dumps({'completed': today, 'report': str(report)}) + '\n')
        temporary.replace(state_path)
        logging.info('Daily report completed: %s', report)
        return 0

def run_all(**kwargs):
    # Run reports one after another so they never compete for Ollama; one failing does not block the other.
    return max(run_daily(profile=profile, **kwargs) for profile in REPORTS)

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', choices=[*REPORTS, 'all'], default='all',
                        help='Which report to build today (cron picks it by weekday); default builds every report')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    raise SystemExit(run_all() if args.profile == 'all' else run_daily(profile=args.profile))
