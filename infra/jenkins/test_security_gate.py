import json
import tempfile
import unittest
from pathlib import Path

from security_gate import evaluate


class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.results = []
        self.leaks = []
        self.alerts = []
        self.npm = dict(Type='npm', Target='package-lock.json', Packages=[{'Name': 'express'}])
        self.os = dict(Class='os-pkgs', Packages=[{'Name': 'musl'}])
        self.data = {
            'semgrep': dict(errors=[], paths={'scanned': [p.as_posix() for p in Path('app/src').rglob('*.js')]},
                            results=self.results),
            'gitleaks': self.leaks,
            'trivy': dict(Results=[self.npm]),
            'trivy-image': dict(ArtifactType='container_image', Results=[self.os, {'Packages': [{'Name': 'express'}]}]),
            'zap': {'@version': 'test', 'site': [{'@name': 'http://127.0.0.1:3000', 'alerts': self.alerts}]},
        }

    def check(self, expected):
        for tool, data in self.data.items():
            (self.root / f'{tool}-42.json').write_text(json.dumps(data))
        summary = evaluate(self.root, '42')
        self.assertEqual(summary['decision'], expected)
        return summary['checks']

    def test_clean(self):
        self.data['zap']['site'] = []
        self.check('PASS')

    def test_advisories(self):
        self.results.append({'extra': {'severity': 'WARNING'}})
        self.alerts.append({'riskcode': '1'})
        self.npm['Vulnerabilities'] = [{'Severity': 'MEDIUM'}]
        self.check('PASS')

    def test_all_blockers_reported(self):
        self.results.append({'extra': {'severity': 'ERROR'}})
        self.leaks.append(dict(RuleID='example', File='demo', StartLine=1, Commit='abc'))
        self.npm['Vulnerabilities'] = [{'Severity': 'HIGH'}]
        self.os['Vulnerabilities'] = [{'Severity': 'CRITICAL'}]
        self.alerts.append({'riskcode': '2'})
        checks = self.check('BLOCK')
        self.assertEqual(set(checks), set(self.data))
        for check in checks.values():
            self.assertEqual(check['blocked'], 1)

    def test_high_zap(self):
        self.alerts.append({'riskcode': '3'})
        self.check('BLOCK')

    def test_invalid(self):
        self.alerts.append({'riskcode': '9'})
        self.assertEqual(self.check('ERROR')['zap']['status'], 'ERROR')

    def test_wrong_build(self):
        self.check('PASS')
        self.assertEqual(evaluate(self.root, '43')['decision'], 'ERROR')


if __name__ == '__main__':
    unittest.main()
