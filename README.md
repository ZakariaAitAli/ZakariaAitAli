<a href="https://github.com/ZakariaAitAli">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/header-compact-dark.svg">
    <source media="(max-width: 600px)" srcset="assets/header-compact-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">
    <img src="assets/header-light.svg" width="100%" alt="Zakaria Ait Ali, DevOps and Cloud Engineer. A delivery pipeline from plan to observe, beside network, cluster and service layers.">
  </picture>
</a>

I build and run cloud infrastructure on AWS: containers on ECS Fargate and Kubernetes on EKS, provisioned with Terraform and delivered through GitHub Actions. I work closely with backend developers, from the first environment to the database, queue and deployment problems that follow.

On my own time I build small systems and break them on purpose, then keep the evidence: what failed, what I measured and what I changed.

[LinkedIn](https://www.linkedin.com/in/zakariaaitali/) · [Email](mailto:zakaria-aitali@outlook.com) · Morocco

## Featured work

### [Zero-to-Prod](https://github.com/ZakariaAitAli/zero-to-prod)

**Active** · single-host lab, not deployed to production · Go, PostgreSQL, RabbitMQ, React, Docker Compose

A Go API and worker over PostgreSQL and RabbitMQ, used to study what happens at the boundaries where production systems fail.

- A processing job and its outbox row are committed in one transaction before the broker is contacted, so accepted work survives a crash.
- Delivery is at least once and database effects are idempotent. A random delivery identity stops stale messages from acting on reused IDs after a restore.
- Separate, opt-in labs for identity and TLS, observability, capacity, failover and restore, release and rollback, and incident response.

### [ShipTrace](https://github.com/ZakariaAitAli/shiptrace)

**Early development** · only a health-checked service skeleton is merged · Python, FastAPI, PostgreSQL

A deployment-tracking service: pipelines report deployments, and people see what runs in each environment, the last good version, deployment frequency and change failure rate.

- Deployment events are append-only and status is derived from them, so history cannot be quietly rewritten.
- The specification, architecture, decision records, threat model and an ASVS assessment were written before the code.

## What I work with

| Area | Tools |
| :-- | :-- |
| Cloud | AWS: ECS Fargate, EKS, ECR, VPC, ALB, IAM, S3, SQS, Lambda, CloudFront |
| Infrastructure as code | Terraform, CloudFormation with AWS Copilot |
| Containers and delivery | Docker, Kubernetes, Helm, Karpenter, GitHub Actions with OIDC, Argo CD |
| Supply chain | SHA-pinned actions, Trivy, Syft SBOMs, Checkov |
| Observability | CloudWatch, Prometheus, Grafana, Elasticsearch and Kibana |
| Networking | VPC design and peering, NAT, DNS, TLS, load balancing, Cloudflare |
| Languages | Go, Python, Bash |

## Contribution activity

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/ZakariaAitAli/ZakariaAitAli/output/contribution-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/ZakariaAitAli/ZakariaAitAli/output/contribution-light.svg">
  <img src="https://raw.githubusercontent.com/ZakariaAitAli/ZakariaAitAli/output/contribution-light.svg" width="100%" alt="My GitHub contribution grid for the past year, with an animated snake travelling across the active days.">
</picture>

<sub>Redrawn every day from my public contribution calendar with <a href="https://github.com/Platane/snk">Platane/snk</a>.</sub>

## Education and certification

**State Engineer's Degree in Computer Engineering, Information Systems** · ENSA Tétouan · 2019 to 2024

**AWS Certified Cloud Practitioner** · issued October 2024, valid until October 2027 · [verify on Credly](https://www.credly.com/badges/260ea192-22a9-4d76-9ba4-87c7e255b535/public_url)

Languages: Arabic (native), French (professional, DELF B2), English (professional)
