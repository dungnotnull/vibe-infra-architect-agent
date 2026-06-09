"""Ansible playbook generator."""

from __future__ import annotations

from vibe_infra.models.architecture import ArchitecturePlan
from vibe_infra.models.infrastructure import AnsibleSpec, InfrastructureOutput
from vibe_infra.generator.base import BaseGenerator


class AnsibleGenerator(BaseGenerator):
    """Generates Ansible playbooks for server provisioning."""

    def generate(self) -> InfrastructureOutput:
        output = InfrastructureOutput()
        playbook = self._generate_playbook()
        output.ansible = playbook
        output.add_file("ansible/playbook.yml", playbook.content)
        return output

    def _generate_playbook(self) -> AnsibleSpec:
        plays = ["setup", "docker", "deploy"]
        roles = ["common", "docker", "nginx", "app"]

        content = """---
- name: Setup infrastructure
  hosts: all
  become: true
  roles:
    - common
    - docker
    - nginx
    - app

- name: Deploy application
  hosts: all
  become: true
  tasks:
    - name: Create application directory
      file:
        path: /opt/app
        state: directory
        mode: '0755'

    - name: Copy docker-compose file
      copy:
        src: ../docker-compose.yml
        dest: /opt/app/docker-compose.yml
        mode: '0644'

    - name: Copy environment file
      template:
        src: ../.env.j2
        dest: /opt/app/.env
        mode: '0600'

    - name: Pull latest images
      community.docker.docker_compose:
        project_src: /opt/app
        pull: true

    - name: Start services
      community.docker.docker_compose:
        project_src: /opt/app
        state: present

    - name: Health check
      uri:
        url: "http://localhost:3000/health"
        method: GET
        status_code: 200
      retries: 10
      delay: 5
"""
        return AnsibleSpec(
            content=content,
            plays=plays,
            roles=roles,
        )
