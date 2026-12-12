"""Apply the image severity threshold to the archived Trivy report."""

import json
import sys
from collections import Counter

from check_report import trivy_image


def main():
    try:
        report = trivy_image(json.load(sys.stdin))
        counts = Counter(
            finding['Severity'].upper()
            for result in report['Results']
            for finding in result.get('Vulnerabilities', [])
        )
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        print(f'Invalid image report: {error}', file=sys.stderr)
        return 2

    blocked = counts['CRITICAL'] + counts['HIGH']
    decision = 'BLOCK' if blocked else 'PASS'
    print(f"Image gate {decision}: CRITICAL={counts['CRITICAL']} HIGH={counts['HIGH']}")
    return 1 if blocked else 0


if __name__ == '__main__':
    sys.exit(main())
