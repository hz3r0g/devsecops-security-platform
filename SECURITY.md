# Security policy

## Reporting a vulnerability

Use **Security → Report a vulnerability** on the GitHub repository if private reporting is available. Otherwise, contact the maintainer through a private channel listed on their profile. If neither option is available, open an issue requesting a private contact method and leave out technical details.

Include the affected commit, component, expected behavior, observed impact and a minimal example using synthetic data. Remove credentials, internal addresses, full console logs and personal identifiers. If a credential was exposed, revoke or rotate it before sharing the report.

## Supported scope

The current `main` branch is the maintenance target. This is a single-user learning environment. It has no production support commitment. Reports about the Express sample, pipeline scripts, gate policy, Compose configuration and dashboard are welcome.

## Trust boundaries

- Run the stack on a dedicated VM. Docker-in-Docker runs privileged. Jenkins holds Docker client certificates and executes repository code. Review the Jenkinsfile, build scripts and image definitions before building changes from another contributor. Keep untrusted pull requests off this controller.
- Keep Jenkins and the dashboard on loopback. The dashboard has no user login. Use SSH forwarding for remote access and verify the VM host key.
- The read-only Git daemon and dashboard receiver listen on the Docker bridge. The Git protocol does not authenticate readers. The receiver restricts the source IP and checks the payload schema. IP filtering alone does not authenticate a publisher. Keep unrelated workloads off the bridge.
- Use synthetic API data. The sample has no authentication or durable storage. ZAP only checks two routes passively.
- Keep local credentials, Docker certificates, Jenkins home, raw reports and logs out of Git. Gitleaks output is reduced to locations, but other scanner artifacts may include source fragments or internal metadata. Review screenshots and exports before sharing.
- A passing gate reflects the configured checks and thresholds for one build. Rule sets, vulnerability databases and image tags can change between runs.
