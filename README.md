# DevSecOps Security Platform

A Jenkins pipeline tests a Node.js API, evaluates five security reports and publishes a live dashboard. The lab tracks how changes to the runtime image and HTTP headers affect the next build.

[Run the lab](docs/SETUP.md) · [Pipeline](Jenkinsfile) · [Gate implementation](infra/jenkins/security_gate.py) · [Security policy](SECURITY.md) · [MIT license](LICENSE)

![Build 14 dashboard showing a 92.9% build pass rate, five passing checks and the drop in Trivy image findings after build 6](docs/images/dashboard.jpg)

**Build #14** passed all 10 API tests and all five security checks. Jenkins published the result after a VM reboot, and the open dashboard updated without a page reload. The 92.9% figure covers 13 successful builds out of 14, including runs before the multi-tool gate existed.

## What changed between builds?

| Evidence | Before | After | Change |
| --- | --- | --- | --- |
| Trivy image findings | #6 · 51 | #7 · 0 | [Multi-stage build](app/Dockerfile) kept npm and npx out of the runtime. |
| CycloneDX components | #6 · 284 | #7 · 86 | The runtime kept Node.js, production dependencies and the application on Alpine. |
| ZAP passive alerts | #8 · 1 Low | #9 · 0 | [Helmet middleware](app/src/app.js) added `X-Content-Type-Options: nosniff`. [Tests](app/tests/api.test.js) check both monitored routes. |

Trivy reported **1 critical, 34 high, 15 medium and 1 low** finding under npm in build #6. These are report entries, which can include the same advisory in multiple packages. The component count rose to 87 after adding Helmet. Counts reflect the scanner data available during each run. A clean report covers only the checks performed.

## Architecture

![Read-only Git feeds Jenkins. Jenkins uses a TLS-protected Docker daemon to run checks. Results feed the gate, archive and live dashboard.](docs/images/architecture.svg)

The [Compose stack](compose.yaml) runs on a dedicated Kali VM. Jenkins checks out a committed revision, then starts short-lived test and scanner containers through Docker-in-Docker. The [runtime check](infra/jenkins/build-image.sh) verifies a non-root user, the absence of npm tooling and a working health endpoint. Trivy scans the same image used for the CycloneDX inventory.

The [ZAP plan](infra/jenkins/zap.yaml) makes two ordinary GET requests to a temporary API instance with no external network. It checks responses from `/health` and `/api/findings` passively. The exercise ends with a build decision and archived evidence. There is no production deployment.

## How the gate decides

| Report | Coverage | Build-blocking findings |
| --- | --- | --- |
| Semgrep | JavaScript in `app/src` | ERROR, HIGH or CRITICAL |
| Gitleaks | Git history reachable from the build commit | Any finding |
| Trivy SCA | npm lockfile, including development dependencies | HIGH or CRITICAL |
| Trivy Image | OS and application packages in the runtime image | HIGH or CRITICAL |
| OWASP ZAP | Passive checks on two API routes | MEDIUM or HIGH |

The [gate](infra/jenkins/security_gate.py) evaluates every report for the current build. It returns `PASS` (0), `BLOCK` (1) or `ERROR` (2). Missing reports, failed coverage checks and unrecognized severity labels produce an error. Trivy findings count even when no fix is available. Test and scanner failures can independently fail the build. The SBOM is an inventory.

## From build to dashboard

Jenkins archives the reports by build number. The [exporter](dashboard/dashboard.py) summarizes up to 50 builds, excluding raw findings. A [local service](dashboard/live.py) receives the summary and the dashboard checks for changes every 10 seconds. Missing reports appear as gaps. Select a build to inspect its tools or export the filtered history as CSV.

<details>
<summary>Jenkins console · build #14 published the live update and finished successfully</summary>

![Jenkins console for devsecops-test build 14, showing dashboard publication and Finished SUCCESS](docs/images/jenkins.jpg)

</details>

## Try the API locally

Use Node.js 22 and npm. The [Express API](app/src/app.js) stores example findings in memory. Restarting it clears the data. The dashboard reads Jenkins artifacts independently.

```sh
cd app
npm ci --ignore-scripts --no-audit --no-fund
npm test
npm start
```

In another terminal, run `curl -fsS http://127.0.0.1:3000/health`. Expect `{"status":"ok"}`.

For the full pipeline, follow the [setup and verification guide](docs/SETUP.md). The Docker daemon runs privileged inside the lab VM. Review the [trust boundaries](SECURITY.md) before running any pipeline changes.

## License

[MIT](LICENSE) · Copyright (c) 2026 DevSecOps Lab
