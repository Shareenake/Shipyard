"""Shipyard command-line interface."""

from pathlib import Path
from typing import Annotated

import typer
import uvicorn
from rich.console import Console
from rich.table import Table

from shipyard.config.models_loader import load_models_config
from shipyard.events.models import EventResult
from shipyard.events.replay import replay_directory, replay_file, run_for_pr
from shipyard.settings import get_settings

cli = typer.Typer(
    name="shipyard",
    help="Shipyard - Multi-agent GitHub DevOps system",
    no_args_is_help=True,
)

console = Console()


def _print_result(result: EventResult) -> None:
    event = result.event
    if event is None:
        console.print(
            f"[yellow]{result.status}[/yellow] {result.delivery_id}: {result.reason}"
        )
        return
    console.print(
        f"[green]{result.status}[/green] delivery={event.delivery_id} "
        f"kind={event.kind} action={event.action} repo={event.repo} "
        f"pr={event.pr_number} sha={event.head_sha[:12]} "
        f"run_id={event.run_id} attempt={event.run_attempt} conclusion={event.conclusion}"
    )


@cli.command()
def serve(
    host: str = typer.Option("127.0.0.1", help="Host address for the API server"),
    port: int = typer.Option(8000, help="Port for the API server"),
    reload: bool = typer.Option(False, help="Enable automatic code reloading"),
) -> None:
    """Start the Shipyard API server."""
    settings = get_settings()
    console.print(f"[green]Starting {settings.app_name} API...[/green]")
    uvicorn.run(
        "shipyard.main:app",
        host=host,
        port=port,
        reload=reload,
    )


@cli.command()
def check_config() -> None:
    """Validate application and model configuration."""
    try:
        settings = get_settings()
        models_config = load_models_config()

        console.print("[green]Configuration loaded successfully![/green]")
        console.print(f"Application: {settings.app_name}")
        console.print(f"Environment: {settings.environment}")
        console.print(f"Dry run: {settings.dry_run}")
        console.print(f"Event storage: {settings.event_storage_path}")
        console.print(f"Audit DB: {settings.audit_database_path}")

        console.print("\nConfigured AI model roles:")
        for role, model in models_config.models.items():
            console.print(f"  {role}: {model.provider} / {model.model}")
    except Exception as exc:
        console.print(f"[red]Configuration error: {exc}[/red]")
        raise typer.Exit(code=1) from exc


@cli.command()
def replay(
    event_file: Annotated[
        Path,
        typer.Argument(
            exists=True,
            dir_okay=False,
            readable=True,
            help="Path to a recorded webhook event JSON file.",
        ),
    ],
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Run the handler without performing GitHub write actions.",
    ),
) -> None:
    """Replay a single recorded webhook event through handle_event()."""
    try:
        result = replay_file(event_file, dry_run=dry_run)
        _print_result(result)
    except Exception as exc:
        console.print(f"[red]Replay failed: {exc}[/red]")
        raise typer.Exit(code=1) from exc


@cli.command()
def run(
    pr: int = typer.Option(
        ...,
        "--pr",
        min=1,
        help="Pull request number to fetch and process.",
    ),
    owner: str | None = typer.Option(
        None,
        "--owner",
        help="GitHub repository owner (defaults to GITHUB_REPO_OWNER).",
    ),
    repo: str | None = typer.Option(
        None,
        "--repo",
        help="GitHub repository name (defaults to GITHUB_REPO_NAME).",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Run the handler without performing GitHub write actions.",
    ),
) -> None:
    """Fetch a pull request and process it through handle_event()."""
    try:
        result = run_for_pr(pr, owner=owner, repo=repo, dry_run=dry_run)
        _print_result(result)
    except Exception as exc:
        console.print(f"[red]Run failed: {exc}[/red]")
        raise typer.Exit(code=1) from exc


@cli.command(name="replay-dir")
def replay_dir(
    events_dir: Annotated[
        Path,
        typer.Argument(
            exists=True,
            file_okay=False,
            readable=True,
            help="Directory containing recorded webhook event JSON files.",
        ),
    ],
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Run the handler without performing GitHub write actions.",
    ),
) -> None:
    """Replay every recorded JSON event in a directory through handle_event()."""
    try:
        results = replay_directory(events_dir, dry_run=dry_run)
    except Exception as exc:
        console.print(f"[red]Replay directory failed: {exc}[/red]")
        raise typer.Exit(code=1) from exc

    table = Table(title=f"Replay summary ({len(results)} events)")
    table.add_column("Delivery ID")
    table.add_column("Status")
    table.add_column("Kind")
    table.add_column("PR")
    table.add_column("Conclusion")
    table.add_column("SHA")

    for result in results:
        event = result.event
        table.add_row(
            result.delivery_id,
            result.status,
            event.kind if event else "-",
            str(event.pr_number) if event and event.pr_number is not None else "-",
            event.conclusion if event and event.conclusion else "-",
            event.head_sha[:12] if event and event.head_sha else "-",
        )

    console.print(table)


def main() -> None:
    """CLI entry point."""
    cli()


if __name__ == "__main__":
    main()
