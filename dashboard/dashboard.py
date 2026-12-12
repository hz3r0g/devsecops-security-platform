"""Export aggregate metrics only, from the current Jenkins job's local artifacts."""
import json
import os
from collections import Counter
from pathlib import Path


def array(values):
    if not isinstance(values, list):
        raise ValueError('Expected list')
    return values


def levels(tool, data):
    if tool == 'gitleaks':
        return ['SECRET'] * len(array(data))
    if tool == 'semgrep':
        if data.get('errors'):
            raise ValueError('Incomplete scan')
        return [r['extra']['severity'] for r in array(data['results'])]
    if tool == 'zap':
        risk = {'0': 'INFO', '1': 'LOW', '2': 'MEDIUM', '3': 'HIGH'}
        return [risk[str(a['riskcode'])] for s in array(data['site']) for a in array(s['alerts'])]
    if not data['Results']:
        raise ValueError('No inventory')
    return [v['Severity'] for r in array(data['Results']) for v in array(r.get('Vulnerabilities', []))]


def summarize(root, number):
    row = dict(tools={}, gate=None, checks={}, sbom=None)
    states = ('PASS', 'BLOCK', 'ERROR')
    for tool in ('semgrep', 'gitleaks', 'trivy', 'trivy-image', 'zap', 'sbom', 'security-gate'):
        path = root / f'{tool}-{number}.json'
        if not path.is_file() or path.is_symlink():
            continue
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
            if tool == 'security-gate':
                if str(data['build']) == str(number) and data['decision'] in states:
                    row['checks'] = {k: c['status'] for k, c in data['checks'].items()
                                     if k in row['tools'] and c['status'] in states}
                    row['gate'] = data['decision']
            elif tool == 'sbom':
                row['sbom'] = len(array(data['components']))
            else:
                allowed = {'SECRET', 'INFO', 'LOW', 'MEDIUM', 'WARNING', 'ERROR', 'HIGH', 'CRITICAL'}
                row['tools'][tool] = Counter(s if s in allowed else 'UNKNOWN' for s in levels(tool, data))
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            print(f'Invalid {tool} report for build {number}')
    return row


def export(rows, number, archives, out):
    history = []
    for line in rows:
        n, status, start, duration = line.split()
        n = int(n)
        folder = out if n == number else archives / str(n) / 'archive/reports'
        history.append(dict(n=n, status=status, start=int(start), duration=int(duration),
                            **summarize(folder, n)))
    payload = json.dumps(history, separators=(',', ':')).replace('<', r'\u003c')
    template = Path(__file__).with_name('index.html').read_text(encoding='utf-8')
    out.mkdir(exist_ok=True)
    (out / f'dashboard-{number}.json').write_text(payload, encoding='utf-8')
    (out / f'dashboard-{number}.html').write_text(template.replace('/*HISTORY*/[]', payload), encoding='utf-8')
    print(f'Dashboard: {len(history)} builds, {sum(bool(b["tools"]) for b in history)} with scan data')


if __name__ == '__main__':
    builds = Path(os.environ['JENKINS_HOME']) / 'jobs/devsecops-test/builds'
    export(Path('reports/history.txt').read_text().splitlines(),
           int(os.environ['BUILD_NUMBER']), builds, Path('reports'))
