"""Nginx configuration generator — reverse proxy with SSL termination, rate limiting, and Let's Encrypt support."""

from __future__ import annotations

from vibe_infra.models.architecture import ArchitecturePlan
from vibe_infra.models.infrastructure import NginxSpec, InfrastructureOutput
from vibe_infra.models.service import ServiceType
from vibe_infra.generator.base import BaseGenerator


class NginxGenerator(BaseGenerator):
    """Generates production-grade Nginx reverse proxy configuration with SSL and rate limiting."""

    def generate(self) -> InfrastructureOutput:
        output = InfrastructureOutput()

        app_services = {
            name: svc
            for name, svc in self.plan.service_map.services.items()
            if svc.service_type in (ServiceType.WEB_APP, ServiceType.API)
        }

        if not app_services:
            return output

        nginx = self._generate_nginx(app_services)
        output.nginx = nginx
        output.add_file("nginx/nginx.conf", nginx.content)

        for name, svc in app_services.items():
            site_config = self._generate_server_block(name, svc)
            output.add_file(f"nginx/conf.d/{name}.conf", site_config)

        output.add_file("nginx/ssl/README.md", self._ssl_readme())
        output.add_file("scripts/ssl-setup.sh", self._generate_certbot_script())

        return output

    def _generate_nginx(self, app_services: dict) -> NginxSpec:
        server_names = list(app_services.keys())
        upstreams = {}
        for name, svc in app_services.items():
            upstreams[name] = [f"{name}:{svc.port or 3000}"]
        ssl_enabled = bool(self.plan.network.ssl_required)
        content = self._build_main_config(upstreams, ssl_enabled)
        return NginxSpec(
            content=content,
            server_names=server_names,
            upstreams=upstreams,
            ssl_enabled=ssl_enabled,
            rate_limiting=True,
        )

    def _build_main_config(self, upstreams: dict, ssl: bool) -> str:
        upstream_blocks = []
        for name, servers in upstreams.items():
            servers_str = "\n        ".join(f"server {s};" for s in servers)
            upstream_blocks.append(f"    upstream {name} {{\n        {servers_str}\n    }}")

        upstreams_section = "\n\n".join(upstream_blocks)

        ssl_dhparam = ""
        ssl_session = ""
        if ssl:
            ssl_dhparam = "    # DH parameters (generate with: openssl dhparam -out dhparam.pem 2048)\n    # ssl_dhparam /etc/nginx/ssl/dhparam.pem;\n"
            ssl_session = """    # SSL Session
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;
    ssl_session_tickets off;
"""

        return (
            "worker_processes auto;\n"
            "error_log /var/log/nginx/error.log warn;\n"
            "pid /var/run/nginx.pid;\n"
            "\n"
            "events {\n"
            "    worker_connections 2048;\n"
            "    multi_accept on;\n"
            "}\n"
            "\n"
            "http {\n"
            "    include /etc/nginx/mime.types;\n"
            "    default_type application/octet-stream;\n"
            "\n"
            "    log_format main '$remote_addr - $remote_user [$time_local] \"$request\" '\n"
            "                    '$status $body_bytes_sent \"$http_referer\" '\n"
            "                    '\"$http_user_agent\" \"$http_x_forwarded_for\"';\n"
            "\n"
            "    access_log /var/log/nginx/access.log main;\n"
            "\n"
            "    sendfile on;\n"
            "    tcp_nopush on;\n"
            "    tcp_nodelay on;\n"
            "    keepalive_timeout 65;\n"
            "    types_hash_max_size 2048;\n"
            "    server_tokens off;\n"
            "    client_max_body_size 100M;\n"
            "\n"
            "    # Rate limiting zones\n"
            "    limit_req_zone $binary_remote_addr zone=api:10m rate=100r/s;\n"
            "    limit_req_zone $binary_remote_addr zone=general:10m rate=50r/s;\n"
            "    limit_req_zone $binary_remote_addr zone=auth:10m rate=5r/m;\n"
            "\n"
            "    # Gzip compression\n"
            "    gzip on;\n"
            "    gzip_vary on;\n"
            "    gzip_proxied any;\n"
            "    gzip_comp_level 6;\n"
            "    gzip_min_length 256;\n"
            "    gzip_types\n"
            "        text/plain\n"
            "        text/css\n"
            "        application/json\n"
            "        application/javascript\n"
            "        text/xml\n"
            "        application/xml\n"
            "        application/xml+rss\n"
            "        text/javascript;\n"
            "\n"
            "    # Connection upgrade for WebSocket\n"
            "    map $http_upgrade $connection_upgrade {\n"
            "        default upgrade;\n"
            "        '' close;\n"
            "    }\n"
            "\n"
            f"{ssl_dhparam}"
            f"{ssl_session}"
            "\n"
            "    # Upstream definitions\n"
            f"{upstreams_section}\n"
            "\n"
            "    # Include site configurations\n"
            "    include /etc/nginx/conf.d/*.conf;\n"
            "}\n"
        )

    def _generate_server_block(self, name: str, svc) -> str:
        port = svc.port or 3000
        health = svc.health_check_path or "/health"

        http_block = (
            f"# HTTP -> HTTPS redirect\n"
            f"server {{\n"
            f"    listen 80;\n"
            f"    server_name {name}.example.com;\n"
            f"\n"
            f"    # Let's Encrypt challenge\n"
            f"    location /.well-known/acme-challenge/ {{\n"
            f"        root /var/www/certbot;\n"
            f"    }}\n"
            f"\n"
            f"    location / {{\n"
            f"        return 301 https://$host$request_uri;\n"
            f"    }}\n"
            f"}}\n"
            f"\n"
            f"# HTTPS server\n"
            f"server {{\n"
            f"    listen 443 ssl;\n"
            f"    server_name {name}.example.com;\n"
            f"\n"
            f"    # SSL certificates (managed by Certbot)\n"
            f"    ssl_certificate /etc/letsencrypt/live/{name}.example.com/fullchain.pem;\n"
            f"    ssl_certificate_key /etc/letsencrypt/live/{name}.example.com/privkey.pem;\n"
            f"\n"
            f"    # SSL configuration\n"
            f"    ssl_protocols TLSv1.2 TLSv1.3;\n"
            f"    ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305:DHE-RSA-AES128-GCM-SHA256:DHE-RSA-AES256-GCM-SHA384;\n"
            f"    ssl_prefer_server_ciphers off;\n"
            f"\n"
            f"    # HSTS (6 months)\n"
            f'    add_header Strict-Transport-Security "max-age=15768000; includeSubDomains; preload" always;\n'
            f"\n"
            f"    # Security headers\n"
            f'    add_header X-Frame-Options "SAMEORIGIN" always;\n'
            f'    add_header X-Content-Type-Options "nosniff" always;\n'
            f'    add_header X-XSS-Protection "1; mode=block" always;\n'
            f'    add_header Referrer-Policy "strict-origin-when-cross-origin" always;\n'
            f'    add_header Content-Security-Policy "default-src \'self\'; script-src \'self\' \'unsafe-inline\'; style-src \'self\' \'unsafe-inline\';" always;\n'
            f"\n"
            f"    # Proxy to upstream\n"
            f"    location / {{\n"
            f"        proxy_pass http://{name};\n"
            f"        proxy_set_header Host $host;\n"
            f"        proxy_set_header X-Real-IP $remote_addr;\n"
            f"        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;\n"
            f"        proxy_set_header X-Forwarded-Proto $scheme;\n"
            f"        proxy_set_header Connection $connection_upgrade;\n"
            f"        proxy_set_header Upgrade $http_upgrade;\n"
            f"\n"
            f"        # Timeouts\n"
            f"        proxy_connect_timeout 60s;\n"
            f"        proxy_send_timeout 60s;\n"
            f"        proxy_read_timeout 60s;\n"
            f"    }}\n"
            f"\n"
            f"    # Health check endpoint (no logging)\n"
            f"    location {health} {{\n"
            f"        proxy_pass http://{name}{health};\n"
            f"        access_log off;\n"
            f"    }}\n"
            f"\n"
            f"    # Nginx health check\n"
            f"    location /nginx-health {{\n"
            f"        access_log off;\n"
            f"        return 200 'healthy';\n"
            f"        add_header Content-Type text/plain;\n"
            f"    }}\n"
            f"}}\n"
        )

        return http_block

    def _ssl_readme(self) -> str:
        return """# SSL Certificate Setup

This directory should contain SSL certificates managed by Let's Encrypt / Certbot.

## Initial Setup

Run the SSL setup script:

```bash
bash scripts/ssl-setup.sh
```

The script will:
1. Install certbot if not present
2. Obtain SSL certificates for your domains
3. Set up auto-renewal via cron

## Certificate Files

- `fullchain.pem` - Full certificate chain
- `privkey.pem` - Private key
- `chain.pem` - Certificate chain
- `cert.pem` - Server certificate only

## Auto-Renewal

Certificates auto-renew via cron. Check with:

```bash
certbot renew --dry-run
```
"""

    def _generate_certbot_script(self) -> str:
        domains = []
        for name, svc in self.plan.service_map.services.items():
            if svc.service_type in (ServiceType.WEB_APP, ServiceType.API):
                domains.append(f"{name}.example.com")

        domain_args = " ".join(f"-d {d}" for d in domains)

        return f"""#!/bin/bash
set -euo pipefail

# SSL Certificate Setup Script — Let's Encrypt / Certbot
# Generated by Vibe Infra Architect

echo "=== SSL Certificate Setup ==="

DOMAINS="{domain_args}"
EMAIL="{{ACME_EMAIL:-admin@example.com}}"
CERTBOT_DIR="./certbot"

# Install certbot if not present
if ! command -v certbot &> /dev/null; then
    echo "Installing certbot..."
    if command -v apt-get &> /dev/null; then
        apt-get update && apt-get install -y certbot python3-certbot-nginx
    elif command -v yum &> /dev/null; then
        yum install -y certbot python3-certbot-nginx
    else
        echo "Please install certbot manually: https://certbot.eff.org/"
        exit 1
    fi
fi

# Create directories
mkdir -p "$CERTBOT_DIR/conf"
mkdir -p "$CERTBOT_DIR/www"

# Obtain certificates
echo "Obtaining SSL certificates..."
certbot certonly \\
    --webroot \\
    --webroot-path="$CERTBOT_DIR/www" \\
    --email "$EMAIL" \\
    --agree-tos \\
    --no-eff-email \\
    --non-interactive \\
    $DOMAINS

# Copy certificates to nginx ssl directory
for domain in $DOMAINS; do
    domain=$(echo $domain | sed 's/-d //')
    cp "/etc/letsencrypt/live/$domain/fullchain.pem" "./nginx/ssl/$domain-fullchain.pem"
    cp "/etc/letsencrypt/live/$domain/privkey.pem" "./nginx/ssl/$domain-privkey.pem"
done

# Set up auto-renewal cron
echo "Setting up auto-renewal cron job..."
(crontab -l 2>/dev/null; echo "0 0 * * * certbot renew --quiet --deploy-hook 'systemctl reload nginx'") | crontab -

echo "=== SSL Setup Complete ==="
echo "Certificates obtained for: $DOMAINS"
echo "Auto-renewal is configured via cron."
"""
