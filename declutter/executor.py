"""Execute file operations with dry-run support."""

import shutil
from pathlib import Path

from .models import OrganizationPlan


def execute_plan(
    plan: OrganizationPlan,
    dry_run: bool = False,
) -> tuple[list[Path], list[tuple[Path, Path]], list[tuple[Path, str]]]:
    """
    Execute the organization plan.

    Args:
        plan: The organization plan to execute
        dry_run: If True, don't actually make changes

    Returns:
        Tuple of (created_folders, moved_files, failed_operations)
    """
    created_folders: list[Path] = []
    moved_files: list[tuple[Path, Path]] = []
    failed: list[tuple[Path, str]] = []

    # Create folders first
    for folder in plan.folders_to_create:
        try:
            if not dry_run:
                folder.mkdir(parents=True, exist_ok=True)
            created_folders.append(folder)
        except (PermissionError, OSError) as e:
            failed.append((folder, str(e)))

    # Move files
    for op in plan.operations:
        try:
            # Check source exists
            if not op.source.exists():
                failed.append((op.source, "Source file not found"))
                continue

            # Check destination doesn't already exist
            if op.destination.exists():
                failed.append((op.source, f"Destination already exists: {op.destination.name}"))
                continue

            # Ensure destination directory exists
            if not dry_run:
                op.destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(op.source), str(op.destination))

            moved_files.append((op.source, op.destination))

        except (PermissionError, OSError) as e:
            failed.append((op.source, str(e)))

    return created_folders, moved_files, failed
