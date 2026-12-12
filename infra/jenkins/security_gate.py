"""Evaluate this build's scanner reports without logging finding contents."""

import json
import sys
from collections import Counter
from pathlib import Path

from check_report import gitleaks, semgrep, trivy, trivy_image


def array(items):
    if not isinstance(items, list):
        raise ValueError('Expected an array')
    return items


def semgrep_levels(data):
    return [r['extra']['severity'].upper() for r in array(semgrep(data)['results'])]


def trivy_levels(data):
    return [f['Severity'].upper() for r in data['Results']
            for f in array(r.get('Vulnerabilities', []))]


def zap_levels(data):
    if not data['@version']:
        raise ValueError('Missing ZAP version')
    levels = []
    for site in array(data['site']):
        if site['@name'] != 'http://127.0.0.1:3000':
            raise ValueError('Unexpected ZAP target')
        for alert in array(site['alerts']):
            levels.append({'0': 'INFO', '1': 'LOW', '2': 'MEDIUM', '3': 'HIGH'}[str(alert['riskcode'])])
    return levels


TRIVY = {'UNKNOWN', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'}
BLOCK_TRIVY = {'HIGH', 'CRITICAL'}
POLICY = {
    'semgrep': (semgrep_levels, {'INFO', 'WARNING', 'LOW', 'MEDIUM', 'ERROR', 'HIGH', 'CRITICAL'},
                {'ERROR', 'HIGH', 'CRITICAL'}),
    'gitleaks': (lambda d: ['SECRET'] * len(gitleaks(d)), {'SECRET'}, {'SECRET'}),
    'trivy': (lambda d: trivy_levels(trivy(d)), TRIVY, BLOCK_TRIVY),
    'trivy-image': (lambda d: trivy_levels(trivy_image(d)), TRIVY, BLOCK_TRIVY),
    'zap': (zap_levels, {'INFO', 'LOW', 'MEDIUM', 'HIGH'}, {'MEDIUM', 'HIGH'}),
}


def evaluate(root, build):
    checks = {}
    for tool, (extract, allowed, blocking) in POLICY.items():
        try:
            with (root / f'{tool}-{build}.json').open(encoding='utf-8') as stream:
                counts = Counter(extract(json.load(stream)))
            if counts.keys() - allowed:
                raise ValueError('Unknown severity')
            blocked = sum(counts[level] for level in blocking)
            checks[tool] = dict(status='BLOCK' if blocked else 'PASS', blocked=blocked, counts=counts)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            checks[tool] = dict(status='ERROR', error=type(exc).__name__)
    statuses = {check['status'] for check in checks.values()}
    decision = 'ERROR' if 'ERROR' in statuses else 'BLOCK' if 'BLOCK' in statuses else 'PASS'
    return dict(build=build, decision=decision, checks=checks)


if __name__ == '__main__':
    build = sys.argv[1]
    root = Path('reports')
    root.mkdir(exist_ok=True)
    result = evaluate(root, build)
    output = json.dumps(result, indent=2)
    (root / f'security-gate-{build}.json').write_text(output + '\n', encoding='utf-8')
    print(output)
    sys.exit({'PASS': 0, 'BLOCK': 1, 'ERROR': 2}[result['decision']])
