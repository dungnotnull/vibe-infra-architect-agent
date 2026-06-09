# Security Policy

## Reporting a Vulnerability

We take security seriously. If you discover a vulnerability, please report it privately.

**Do NOT create a public GitHub issue.**

Instead, email: security@vibe-infra.dev

### What to include:
- Description of the vulnerability
- Steps to reproduce
- Affected versions
- Possible mitigation

### Response timeline:
- Acknowledgment: within 48 hours
- Initial assessment: within 7 days
- Fix: depends on severity (critical: 7 days, high: 14 days, medium: 30 days)

## Security Features

Vibe Infra Architect includes built-in security features:
- SSL/TLS configuration with Lets Encrypt
- Secrets management (Vault, AWS Secrets Manager, GCP Secret Manager)
- Container security scanning
- Firewall generation (UFW)
- Security checklists (OWASP)
- Server hardening scripts
- HSTS and security headers
