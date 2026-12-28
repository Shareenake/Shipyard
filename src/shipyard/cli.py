
import typer
import uvicorn
from rich.console import Console

from shipyard.config.models_loader import load_models_config
from shipyard.settings import get_settings


cli = typer.Typer(
    name="shipyard",
    help="Shipyard - Multi-agent GitHub DevOps system",
    no_args_is_help=True,
)

console = Console()


@cli.command()
def serve(
    host: str = typer.Option(
        "127.0.0.1",
        help="Host address for the API server",
    ),
    port: int = typer.Option(
        8000,
        help="Port for the API server",
    ),
    reload: bool = typer.Option(
        False,
        help="Enable automatic code reloading",
    ),
):
    """Start the Shipyard API server."""

    settings = get_settings()

    console.print(
        f"[green]Starting {settings.app_name} API...[/green]"
    )

    uvicorn.run(
        "shipyard.main:app",
        host=host,
        port=port,
        reload=reload,
    )


@cli.command()
def check_config():
    """Validate application and model configuration."""

    try:
        settings = get_settings()
        models_config = load_models_config()

        console.print("[green]Configuration loaded successfully![/green]")

        console.print(f"Application: {settings.app_name}")
        console.print(f"Environment: {settings.app_env}")
        console.print(f"Dry run: {settings.dry_run}")

        console.print("\nConfigured AI model roles:")

        for role, model in models_config.models.items():
            console.print(
                f"  {role}: {model.provider} / {model.model}"
            )

    except Exception as exc:
        console.print(
            f"[red]Configuration error: {exc}[/red]"
        )
        raise typer.Exit(code=1)


def main():
    cli()


if __name__ == "__main__":
    main()
