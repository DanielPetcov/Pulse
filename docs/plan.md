# Junior DevOps internship: 4-week prep plan

Dec 12, 2026 · @daniel

## Where you stand

The basics check scored 7/8 (88%); the only miss was Docker port mapping, where `-p 8080:80` sends host port 8080 to container port 80 (`HOST:CONTAINER`).

The quiz covered Linux, Git, DNS, Docker, CI/CD and SQL. It did not test cloud, Kubernetes, Terraform or monitoring, so this plan treats those as new.

## Daily structure

At 6 hours a day, split the time and build one project all month.

- 1.5 hours: learning (docs or a course)
- 4 hours: building the project
- 30 minutes: notes and a Git commit

The project is a small web app (Python Flask or Node) with Postgres. It gets containerized, tested, deployed through CI/CD, provisioned with Terraform and monitored. One repo showing app, Docker, CI/CD, cloud and monitoring is stronger on a CV than a list of courses.

## Week 1 (Dec 14–20): Foundations and Docker

Deliverable: a repo with the app, Dockerfile, compose file and scripts.

- [ ] Mon–Tue, Linux and Bash: practice `grep`, `awk`, `sed`, `find`, `systemd`, `cron`, SSH and permissions; write 3 scripts (log rotation, backup, service health check)
- [ ] Wed, networking: TCP/IP, DNS, HTTP status codes, ports and firewalls; use `curl -v`, `dig`, `ss` and `traceroute` on real sites
- [ ] Thu–Fri, Docker: multi-stage Dockerfile, volumes, networks and port mapping; run the app plus Postgres with docker-compose
- [ ] Sat, build the app and push it to GitHub with a proper README

## Week 2 (Dec 21–27): CI/CD and SQL

Deliverable: a green pipeline badge in the README.

- [ ] Mon–Tue, GitHub Actions: lint, test, build image and push to a registry; add secrets and caching
- [ ] Wed, SQL: JOINs, GROUP BY/HAVING, indexes and transactions on Postgres; add real queries and migrations to the app
- [ ] Thu–Fri, cloud basics: free-tier AWS (or Azure/GCP) account; IAM, VPC, EC2 and security groups; deploy the container to a VM by hand
- [ ] Dec 25–27: light days, review and catch-up only

## Week 3 (Dec 28–Jan 3): Infrastructure as Code and automation

Deliverable: a push to `main` triggers a fresh deployment.

- [ ] Mon–Wed, Terraform: provision the VM, network and security group from code; learn state and variables; destroy and re-create it twice
- [ ] Thu, Ansible: one playbook that installs Docker and deploys the app
- [ ] Fri, extend the pipeline to deploy to the VM automatically
- [ ] Sat, document the architecture with a diagram in the README

## Week 4 (Jan 4–10): Observability, Kubernetes and the application

Deliverable: everything pinned on your GitHub profile.

- [ ] Mon–Tue, monitoring: run Prometheus and Grafana, expose app metrics, build a dashboard and add one alert
- [ ] Wed–Thu, Kubernetes: kind or minikube; Deployment, Service and ConfigMap manifests; `kubectl logs`, `describe` and `rollout`; deploy the app
- [ ] Fri, troubleshooting drills: break things on purpose (wrong port, bad image, full disk) and fix them
- [ ] Sat, finish CV and cover letter; practice "explain your project" and "what happens when you type a URL?"; do one mock interview

## Application tips

- Apply after Week 2, with the pipeline repo linked, and say you are still building the rest. Your basics already match the required list; Kubernetes and Terraform are only nice to have, and intakes can fill early.
- Add a short note to your CV or README on how you use AI tools in development, since professional AI usage in the SDLC is part of the Academy.
