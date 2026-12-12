"""Check scanner coverage before Jenkins archives a report."""

import json
import sys
from pathlib import Path


def semgrep(data):
    expected = {path.as_posix() for path in Path('app/src').rglob('*.js')}
    scanned = {Path(path).as_posix() for path in data['paths']['scanned']}
    if not expected or not expected.issubset(scanned) or data['errors']:
        raise ValueError('Incomplete Semgrep scan')
    print(f"Semgrep: {len(scanned)} files, {len(data['results'])} findings", file=sys.stderr)
    return data


def trivy(data):
    targets = [item for item in data['Results']
               if item['Type'] == 'npm' and Path(item['Target']).name == 'package-lock.json']
    if not targets or not all(item.get('Packages') for item in targets):
        raise ValueError('Trivy did not inventory the npm lockfile')
    packages = sum(len(item['Packages']) for item in targets)
    findings = sum(len(item.get('Vulnerabilities', [])) for item in targets)
    print(f'Trivy: {packages} npm packages, {findings} vulnerabilities', file=sys.stderr)
    return data


def gitleaks(data):
    if not isinstance(data, list):
        raise ValueError('Expected a Gitleaks results array')
    # Keep only the fields needed to locate a finding. Even commit messages can contain secrets.
    fields = ('RuleID', 'File', 'StartLine', 'Commit')
    locations = [{key: item[key] for key in fields} for item in data]
    print(f'Gitleaks: {len(locations)} findings', file=sys.stderr)
    return locations


def trivy_image(data):
    results = data['Results']
    os_packages = any(r.get('Class') == 'os-pkgs' and r.get('Packages') for r in results)
    express = any(p['Name'] == 'express' for r in results for p in r.get('Packages', []))
    if data['ArtifactType'] != 'container_image' or not os_packages or not express:
        raise ValueError('Expected an API image inventory with OS packages and Express')
    findings = sum(len(r.get('Vulnerabilities', [])) for r in results)
    print(f'Trivy image: {findings} vulnerabilities', file=sys.stderr)
    return data


def sbom(data):
    components = data['components']
    if data['bomFormat'] != 'CycloneDX' or not any(c['name'] == 'express' for c in components):
        raise ValueError('Expected a CycloneDX inventory containing Express')
    print(f'CycloneDX: {len(components)} components', file=sys.stderr)
    return data


if __name__ == '__main__':
    check = {'semgrep': semgrep, 'trivy': trivy, 'gitleaks': gitleaks,
             'trivy-image': trivy_image, 'sbom': sbom}[sys.argv[1]]
    json.dump(check(json.load(sys.stdin)), sys.stdout, indent=2)
