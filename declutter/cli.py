"""CLI entry point for Declutter."""

from pathlib import Path

import click
from rich.console import Console

from .analyzer import analyze_files
from .executor import execute_plan
from .presenter import (
    console,
    display_plan,
    display_results,
    display_scan_results,
    prompt_approval,
)
from .scanner import scan_directory


@click.group(invoke_without_command=True)
@click.option("--directory", "-D", type=click.Path(exists=True, path_type=Path), default=None, help="Directory to organize (defaults to ~/Desktop)")
@click.option("--dry-run", "-d", is_flag=True, help="Preview changes without executing")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation prompt")
@click.option("--verbose", "-v", is_flag=True, help="Show verbose output")
@click.pass_context
def cli(ctx: click.Context, directory: Path | None, dry_run: bool, yes: bool, verbose: bool) -> None:
    """Declutter - AI-Powered Desktop Organization Tool.

    Organizes files in the specified directory (defaults to ~/Desktop).

    Examples:

        declutter                     # Organize ~/Desktop

        declutter -D ~/Downloads      # Organize Downloads folder

        declutter --dry-run           # Preview without making changes

        declutter scan                # Only scan, show file list

        declutter scan -D ~/Documents # Scan a specific directory
    """
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose
    ctx.obj["directory"] = directory

    # If a subcommand is invoked, don't run default behavior
    if ctx.invoked_subcommand is not None:
        return

    # Default to Desktop if no directory specified
    if directory is None:
        directory = Path.home() / "Desktop"

    organize(directory, dry_run, yes, verbose)


@cli.command()
@click.option("--directory", "-D", type=click.Path(exists=True, path_type=Path), default=None, help="Directory to scan")
@click.option("--verbose", "-v", is_flag=True, help="Show verbose output")
def scan(directory: Path | None, verbose: bool) -> None:
    """Scan directory and show files without organizing."""
    if directory is None:
        directory = Path.home() / "Desktop"

    console.print(f"[bold]Scanning:[/bold] {directory}\n")

    try:
        files = scan_directory(directory)
        display_scan_results(files, directory)
    except (FileNotFoundError, NotADirectoryError) as e:
        console.print(f"[red]Error:[/red] {e}")
        raise SystemExit(1)


def organize(directory: Path, dry_run: bool, skip_confirm: bool, verbose: bool) -> None:
    """Main organization workflow."""
    console.print(f"[bold blue]Declutter[/bold blue] - Organizing {directory}\n")

    # Step 1: Scan
    console.print("[bold]Step 1:[/bold] Scanning files...")
    try:
        files = scan_directory(directory)
    except (FileNotFoundError, NotADirectoryError) as e:
        console.print(f"[red]Error:[/red] {e}")
        raise SystemExit(1)

    if not files:
        console.print("[yellow]No files found to organize.[/yellow]")
        return

    console.print(f"  Found {len(files)} items\n")

    if verbose:
        display_scan_results(files, directory)
        console.print()

    # Step 2: Analyze with Claude
    console.print("[bold]Step 2:[/bold] Analyzing with AI...")
    try:
        plan = analyze_files(files, directory)
    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise SystemExit(1)

    if not plan.operations:
        console.print("[yellow]No organization needed - files are already well organized![/yellow]")
        return

    console.print("  Analysis complete\n")

    # Step 3: Present plan
    console.print("[bold]Step 3:[/bold] Organization Plan\n")
    display_plan(plan, directory)

    # Step 4: Get approval
    if dry_run:
        choice = "dry-run"
    elif skip_confirm:
        choice = "yes"
    else:
        choice = prompt_approval()

    if choice == "no":
        console.print("\n[yellow]Operation cancelled.[/yellow]")
        return

    # Step 5: Execute
    console.print(f"\n[bold]Step 4:[/bold] {'Dry run...' if choice == 'dry-run' else 'Executing...'}")
    created, moved, failed = execute_plan(plan, dry_run=(choice == "dry-run"))

    # Step 6: Report results
    display_results(created, moved, failed, dry_run=(choice == "dry-run"))


def main() -> None:
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
