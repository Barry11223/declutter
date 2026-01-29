"""Display organization plan using Rich terminal UI."""

from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.tree import Tree

from .models import FileInfo, OrganizationPlan
from .scanner import format_size


console = Console()


def display_scan_results(files: list[FileInfo], directory: Path) -> None:
    """Display scan results in a table."""
    table = Table(title=f"Files in {directory}")

    table.add_column("Name", style="cyan", no_wrap=True)
    table.add_column("Type", style="magenta")
    table.add_column("Size", justify="right", style="green")
    table.add_column("Modified", style="yellow")

    for f in files:
        size_str = format_size(f.size) if not f.is_directory else "-"
        modified_str = f.modified.strftime("%Y-%m-%d %H:%M")

        table.add_row(f.name, f.display_type, size_str, modified_str)

    console.print(table)
    console.print(f"\n[bold]Total:[/bold] {len(files)} items")


def display_plan(plan: OrganizationPlan, base_path: Path) -> None:
    """Display the organization plan with folder tree and operations."""
    # Folder structure tree
    tree = Tree(f"[bold blue]{base_path.name}/[/bold blue]")

    folder_nodes = {}
    for folder in plan.folders_to_create:
        folder_name = folder.name
        folder_nodes[folder_name] = tree.add(f"[bold yellow]📁 {folder_name}/[/bold yellow] [dim](new)[/dim]")

    console.print(Panel(tree, title="[bold]Proposed Folder Structure[/bold]", border_style="blue"))

    # Operations table
    if plan.operations:
        table = Table(title="File Operations")
        table.add_column("File", style="cyan", no_wrap=True)
        table.add_column("Destination", style="green")
        table.add_column("Reason", style="yellow")

        for op in plan.operations:
            dest_rel = op.destination.relative_to(base_path)
            table.add_row(op.source.name, str(dest_rel), op.reason)

        console.print(table)

    # Skipped files
    if plan.skipped:
        console.print("\n[bold]Skipped Files:[/bold]")
        for path, reason in plan.skipped:
            console.print(f"  [dim]•[/dim] {path.name}: [italic]{reason}[/italic]")

    # Summary
    console.print(
        f"\n[bold]Summary:[/bold] "
        f"{plan.total_folders} folders to create, "
        f"{plan.total_operations} files to move, "
        f"{len(plan.skipped)} skipped"
    )


def prompt_approval() -> str:
    """Prompt user for approval and return response."""
    console.print("\n[bold]Proceed with organization?[/bold]")
    console.print("  [green]Y[/green]es - Execute the plan")
    console.print("  [yellow]D[/yellow]ry-run - Show what would happen")
    console.print("  [red]N[/red]o - Cancel")

    while True:
        choice = console.input("\n[bold]Your choice [Y/D/N]:[/bold] ").strip().lower()
        if choice in ("y", "yes"):
            return "yes"
        elif choice in ("d", "dry", "dry-run"):
            return "dry-run"
        elif choice in ("n", "no"):
            return "no"
        else:
            console.print("[red]Invalid choice. Please enter Y, D, or N.[/red]")


def display_results(
    created_folders: list[Path],
    moved_files: list[tuple[Path, Path]],
    failed: list[tuple[Path, str]],
    dry_run: bool = False,
) -> None:
    """Display execution results."""
    prefix = "[DRY RUN] " if dry_run else ""

    if created_folders:
        console.print(f"\n[bold green]{prefix}Created Folders:[/bold green]")
        for folder in created_folders:
            console.print(f"  ✓ {folder.name}/")

    if moved_files:
        console.print(f"\n[bold green]{prefix}Moved Files:[/bold green]")
        for source, dest in moved_files:
            console.print(f"  ✓ {source.name} → {dest.parent.name}/")

    if failed:
        console.print(f"\n[bold red]Failed Operations:[/bold red]")
        for path, error in failed:
            console.print(f"  ✗ {path.name}: {error}")

    # Final summary
    status = "would be" if dry_run else "successfully"
    console.print(
        f"\n[bold]{prefix}Complete:[/bold] "
        f"{len(created_folders)} folders {status} created, "
        f"{len(moved_files)} files {status} moved"
    )
    if failed:
        console.print(f"[red]{len(failed)} operations failed[/red]")
