import copy
import unittest

from live import validate


class LiveTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(n=12, start=100, duration=40, status='SUCCESS',
                          tools={'trivy': {'HIGH': 1}}, checks={'trivy': 'BLOCK'},
                          gate='BLOCK', sbom=87)]

    def test_valid(self):
        validate(self.rows)

    def test_no_raw_findings(self):
        self.rows[0]['tools']['gitleaks'] = {'File': 'sensitive'}
        with self.assertRaises(ValueError):
            validate(self.rows)

    def test_order(self):
        self.rows.append(copy.deepcopy(self.rows[0]))
        with self.assertRaises(ValueError):
            validate(self.rows)

    def test_invalid_status(self):
        self.rows[0]['status'] = '<tag>'
        with self.assertRaises(ValueError):
            validate(self.rows)

    def test_extra_data(self):
        self.rows[0]['log'] = 'message'
        with self.assertRaises(ValueError):
            validate(self.rows)


if __name__ == '__main__':
    unittest.main()
