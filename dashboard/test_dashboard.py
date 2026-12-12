import json
import tempfile
import unittest
from pathlib import Path
from dashboard import summarize


class Reports(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def put(self, name, value):
        (self.root / f'{name}-7.json').write_text(json.dumps(value))

    def read(self):
        return summarize(self.root, 7)

    def test_missing(self):
        self.put('trivy-image', {})
        self.put('semgrep', {'results': [], 'errors': ['failed']})
        self.assertFalse(self.read()['tools'])
        self.assertIsNone(self.read()['gate'])

    def test_levels(self):
        self.put('trivy-image', {'Results': [{'Vulnerabilities': [{'Severity': 'HIGH'}]*2},
                                             {'Vulnerabilities': [{'Severity': 'LOW'}]}]})
        self.put('trivy', {'Results': [{'Packages': [{}]}]})
        self.put('zap', {'site': [{'alerts': [{'riskcode': '2'}]}]})
        tools = self.read()['tools']
        self.assertEqual(tools['trivy-image'], {'HIGH': 2, 'LOW': 1})
        self.assertEqual(tools['trivy'], {})
        self.assertEqual(tools['zap'], {'MEDIUM': 1})

    def test_privacy(self):
        self.put('semgrep', {'results': [{'extra': {'severity': 'ERROR', 'message': 'private'}}]})
        self.put('gitleaks', [{'File': 'private'}])
        self.put('security-gate', {'build': '7', 'decision': 'BLOCK',
                                    'checks': {'gitleaks': {'status': 'BLOCK'}}})
        data = self.read()
        self.assertEqual(data['tools']['gitleaks'], {'SECRET': 1})
        self.assertEqual(data['gate'], 'BLOCK')
        self.assertNotIn('private', json.dumps(data))

    def test_wrong_number(self):
        self.put('security-gate', {'build': '8', 'decision': 'PASS', 'checks': {}})
        self.assertIsNone(self.read()['gate'])


if __name__ == '__main__':
    unittest.main()
