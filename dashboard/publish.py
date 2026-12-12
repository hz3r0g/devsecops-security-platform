"""Send the same summary Jenkins just archived. A sync outage does not override the gate."""
import os
from http.client import HTTPConnection, HTTPException
from pathlib import Path

build = int(os.environ['BUILD_NUMBER'])
payload = Path(f'reports/dashboard-{build}.json').read_bytes()
connection = HTTPConnection('172.18.0.1', 18763, timeout=5)
try:
    connection.request('POST', '/devsecops-test', payload, {'Content-Type': 'application/json'})
    response = connection.getresponse()
    if response.status == 201:
        print(f'Live dashboard updated to build #{build}')
    else:
        print(f'WARNING: Dashboard rejected update (HTTP {response.status})')
except (OSError, HTTPException) as error:
    print(f'WARNING: Dashboard unavailable ({type(error).__name__}). Snapshot archived.')
finally:
    connection.close()
