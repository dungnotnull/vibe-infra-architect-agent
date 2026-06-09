"""CLI entry point for the Vibe Infra Architect Agent."""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.tree import Tree

from vibe_infra.config import VibeInfraConfig
from vibe_infra.pipeline.orchestrator import Orchestrator
from vibe_infra.output import OutputWriter
from vibe_infra.models.pipeline import StageStatus

console = Console()


def setup_logging(verbose: bool = False) -> None:
    """Configure logging."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


@click.group()
@click.version_option(version="0.1.0")
def app():
    """Vibe Infra Architect — AI Infrastructure Architect + Deployment Copilot."""
    pass


@app.command()
@click.argument("source_path", type=click.Path(exists=True))
@click.option("--name", "-n", default="", help="Project name (auto-detected if omitted)")
@click.option("--cloud", "-c", default="aws", type=click.Choice(["aws", "gcp", "azure"]), help="Cloud provider")
@click.option("--output", "-o", default="./infra-output", help="Output directory")
@click.option("--dry-run", is_flag=True, help="Run without writing files")
@click.option("--write", "-w", is_flag=True, help="Write generated files to disk")
@click.option("--verbose", "-v", is_flag=True, help="Verbose logging")
@click.option("--skip-validation", is_flag=True, help="Skip validation stage")
def generate(
    source_path: str,
    name: str,
    cloud: str,
    output: str,
    dry_run: bool,
    write: bool,
    verbose: bool,
    skip_validation: bool,
) -> None:
    """Generate infrastructure from a source code repository."""
    setup_logging(verbose)

    config = VibeInfraConfig(
        source_path=source_path,
        project_name=name,
        cloud_provider=cloud,
        output_dir=output,
        dry_run=dry_run or not write,
        skip_validation=skip_validation,
    )

    console.print(Panel.fit(
        f"[bold blue]Vibe Infra Architect[/bold blue]\n"
        f"Source: {source_path}\n"
        f"Cloud: {cloud}\n"
        f"Output: {output}\n"
        f"Write: {'Yes' if write else 'Dry run'}",
        title="Starting Pipeline",
    ))

    orchestrator = Orchestrator(
        source_path=config.source_path,
        project_name=config.project_name,
        cloud_provider=config.cloud_provider,
        config=config.model_dump(),
    )

    result = orchestrator.run()
    _display_results(result, config)

    if write and result.success:
        writer = OutputWriter(config.get_output_path())
        output_dir = writer.write(result)
        console.print(f"\n[green]Files written to: {output_dir}[/green]")

    sys.exit(0 if result.success else 1)


@app.command()
@click.argument("source_path", type=click.Path(exists=True))
@click.option("--verbose", "-v", is_flag=True, help="Verbose logging")
@click.option("--json", "output_json", is_flag=True, help="Output as JSON")
def scan(source_path: str, verbose: bool, output_json: bool) -> None:
    """Scan a repository and show detected frameworks/services."""
    setup_logging(verbose)

    from vibe_infra.scanner.composer import ScannerComposer

    scanner = ScannerComposer(Path(source_path))
    blueprint = scanner.scan()

    if output_json:
        click.echo(blueprint.model_dump_json(indent=2))
        return

    console.print(Panel.fit(
        f"[bold green]Repository Scan Results[/bold green]\n"
        f"Path: {source_path}",
    ))

    table = Table(title="Project Information")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="white")
    table.add_row("Name", blueprint.project_name)
    table.add_row("Type", blueprint.project_type.value)
    table.add_row("Confidence", f"{blueprint.confidence:.0%}")
    table.add_row("Dockerfile", "Yes" if blueprint.dockerfile_exists else "No")
    table.add_row("Compose", "Yes" if blueprint.compose_exists else "No")
    table.add_row("CI/CD", "Yes" if blueprint.cicd_exists else "No")
    console.print(table)

    if blueprint.frameworks:
        fw_table = Table(title="Detected Frameworks")
        fw_table.add_column("Name", style="cyan")
        fw_table.add_column("Category", style="green")
        fw_table.add_column("Version", style="yellow")
        fw_table.add_column("Entry Point", style="white")
        for fw in blueprint.frameworks:
            fw_table.add_row(fw.name, fw.category, fw.version or "unknown", fw.entry_point or "-")
        console.print(fw_table)

    if blueprint.databases:
        db_table = Table(title="Detected Databases")
        db_table.add_column("Engine", style="cyan")
        db_table.add_column("Version", style="yellow")
        db_table.add_column("Role", style="green")
        for db in blueprint.databases:
            db_table.add_row(db.engine, db.version or "-", db.role)
        console.print(db_table)

    if blueprint.dependencies:
        dep_table = Table(title="Service Dependencies")
        dep_table.add_column("Name", style="cyan")
        dep_table.add_column("Category", style="green")
        dep_table.add_column("Required", style="yellow")
        for dep in blueprint.dependencies[:20]:
            dep_table.add_row(dep.name, dep.category, "Yes" if dep.required else "No")
        console.print(dep_table)

    if blueprint.runtime:
        console.print(f"\n[bold]Runtime:[/bold] {blueprint.runtime.language} {blueprint.runtime.runtime_version or ''} ({blueprint.runtime.package_manager})")

    if blueprint.services:
        console.print(f"\n[bold]Monorepo services:[/bold] {len(blueprint.services)} detected")
        for svc_name, svc in blueprint.services.items():
            svc_frameworks = ", ".join(f.name for f in svc.frameworks)
            console.print(f"  - {svc_name}: {svc_frameworks or 'unknown'}")


@app.command()
def layers() -> None:
    """Show the 8 pipeline layers."""
    console.print(Panel.fit("[bold]Vibe Infra Architect — Pipeline Layers[/bold]"))

    tree = Tree("Pipeline")
    tree.add("1. [cyan]Repository Intelligence[/cyan] — Scan & detect")
    tree.add("2. [cyan]Architecture Planner[/cyan] — Plan & decide")
    tree.add("3. [cyan]Infrastructure Generator[/cyan] — Generate configs")
    tree.add("4. [cyan]Security Engine[/cyan] — SSL, secrets, firewall, container scanning")
    tree.add("5. [cyan]Validation Sandbox[/cyan] — Validate & test outputs")
    tree.add("6. [cyan]Cloud Deployment Engine[/cyan] — AWS, GCP, Azure")
    tree.add("7. [cyan]Cost Optimization[/cyan] — Estimate & recommend")
    tree.add("8. [cyan]Knowledge Brain[/cyan] — Learn & enrich")
    console.print(tree)


@app.command()
@click.option("--host", default="0.0.0.0", help="API server host")
@click.option("--port", default=8000, help="API server port")
def serve(host: str, port: int) -> None:
    """Start the API server."""
    console.print(Panel.fit(
        f"[bold blue]Vibe Infra Architect API Server[/bold blue]\n"
        f"Host: {host}\n"
        f"Port: {port}\n"
        f"Docs: http://{host}:{port}/docs",
    ))
    from vibe_infra.api.server import run_server
    run_server(host=host, port=port)


def _display_results(result, config: VibeInfraConfig) -> None:
    """Display pipeline results in a rich format."""
    stage_table = Table(title="Pipeline Stages")
    stage_table.add_column("Stage", style="cyan")
    stage_table.add_column("Status", style="bold")

    status_colors = {
        StageStatus.COMPLETED: "[green]✓ Completed[/green]",
        StageStatus.FAILED: "[red]✗ Failed[/red]",
        StageStatus.RUNNING: "[yellow]⟳ Running[/yellow]",
        StageStatus.SKIPPED: "[dim]- Skipped[/dim]",
        StageStatus.PENDING: "[dim]○ Pending[/dim]",
    }

    for stage in result.context.stages:
        stage_table.add_row(
            stage.name,
            status_colors.get(stage.status, str(stage.status)),
        )

    console.print(stage_table)

    if result.output_files:
        file_table = Table(title="Generated Files")
        file_table.add_column("File", style="cyan")
        file_table.add_column("Lines", style="yellow", justify="right")
        for path in sorted(result.output_files.keys()):
            lines = result.output_files[path].count("\n") + 1
            file_table.add_row(path, str(lines))
        console.print(file_table)

    if result.context.cost_estimate:
        cost = result.context.cost_estimate
        cost_table = Table(title="Cost Estimate")
        cost_table.add_column("Resource", style="cyan")
        cost_table.add_column("Monthly Cost", style="yellow", justify="right")
        cost_table.add_column("Type", style="dim")
        for r in cost.resources:
            cost_table.add_row(r.resource_name, f"${r.monthly_cost:.2f}", r.resource_type)
        cost_table.add_row("[bold]Total[/bold]", f"[bold]${cost.total_monthly_cost:.2f}[/bold]", "")
        console.print(cost_table)

        if cost.recommendations:
            rec_table = Table(title="Cost Recommendations")
            rec_table.add_column("Recommendation", style="cyan")
            rec_table.add_column("Savings", style="green", justify="right")
            rec_table.add_column("Effort", style="yellow")
            for rec in cost.recommendations:
                rec_table.add_row(rec.title, f"${rec.potential_savings:.2f}/mo", rec.effort)
            console.print(rec_table)

    # Security summary
    if result.context.security:
        sec = result.context.security
        console.print(Panel.fit(
            f"[bold]Security Summary[/bold]\n"
            f"SSL: {'Enabled' if sec.ssl.enabled else 'Disabled'}\n"
            f"Secrets: {len(sec.secrets.secrets)} configured\n"
            f"Firewall: {'Enabled' if sec.firewall.enabled else 'Disabled'}\n"
            f"Checklist: {len(sec.checklist.items)} items",
        ))

    # Validation summary
    if result.context.validation:
        val = result.context.validation
        passed = sum(1 for c in val.checks if c.status.value == "passed")
        failed = sum(1 for c in val.checks if c.status.value == "failed")
        warnings = sum(1 for c in val.checks if c.status.value == "warning")
        console.print(Panel.fit(
            f"[bold]Validation Summary[/bold]\n"
            f"Overall: {val.overall.value}\n"
            f"Passed: {passed} | Warnings: {warnings} | Failed: {failed}",
        ))

    console.print(Panel.fit(
        result.summary or "Pipeline complete",
        title="[bold blue]Summary[/bold blue]",
    ))


if __name__ == "__main__":
    app()
