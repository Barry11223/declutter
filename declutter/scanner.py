"""File scanning and metadata collection."""

import os
from datetime import datetime
from pathlib import Path

from .models import FileInfo


def is_app_bundle(path: Path) -> bool:
    """Check if a path is a macOS .app bundle."""
    return path.is_dir() and path.suffix == ".app"


def get_file_times(path: Path) -> tuple[datetime, datetime]:
    """Get modified and created times for a file."""
    stat = path.stat()
    modified = datetime.fromtimestamp(stat.st_mtime)
    # st_birthtime is macOS-specific for creation time
    created = datetime.fromtimestamp(getattr(stat, "st_birthtime", stat.st_ctime))
    return modified, created


def scan_directory(directory: Path, include_hidden: bool = False) -> list[FileInfo]:
    """
    Scan a directory and collect file metadata.

    Args:
        directory: Path to scan
        include_hidden: Whether to include hidden files (default False)

    Returns:
        List of FileInfo objects for each file/folder
    """
    files: list[FileInfo] = []

    if not directory.exists():
        raise FileNotFoundError(f"Directory not found: {directory}")

    if not directory.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")

    with os.scandir(directory) as entries:
        for entry in entries:
            path = Path(entry.path)

            # Skip hidden files unless requested
            if not include_hidden and entry.name.startswith("."):
                continue

            # Skip .DS_Store explicitly
            if entry.name == ".DS_Store":
                continue

            try:
                is_dir = entry.is_dir(follow_symlinks=False)
                is_app = is_app_bundle(path)

                # Get file stats
                stat = entry.stat(follow_symlinks=False)
                modified = datetime.fromtimestamp(stat.st_mtime)
                created = datetime.fromtimestamp(
                    getattr(stat, "st_birthtime", stat.st_ctime)
                )

                # For directories, size is 0 (we don't calculate recursive size)
                size = 0 if is_dir else stat.st_size

                file_info = FileInfo(
                    path=path,
                    name=entry.name,
                    extension=path.suffix.lower().lstrip(".") if path.suffix else "",
                    size=size,
                    modified=modified,
                    created=created,
                    is_directory=is_dir and not is_app,
                    is_app_bundle=is_app,
                )
                files.append(file_info)

            except (PermissionError, OSError) as e:
                # Skip files we can't access
                continue

    # Sort by name for consistent output
    files.sort(key=lambda f: f.name.lower())
    return files


def format_size(size: int) -> str:
    """Format file size in human-readable format."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size < 1024:
            return f"{size:.1f} {unit}" if unit != "B" else f"{size} {unit}"
        size /= 1024
    return f"{size:.1f} PB"
