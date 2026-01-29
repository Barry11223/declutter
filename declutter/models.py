"""Data classes for Declutter."""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass
class FileInfo:
    """Information about a file or folder."""

    path: Path
    name: str
    extension: str
    size: int
    modified: datetime
    created: datetime
    is_directory: bool
    is_app_bundle: bool = False

    @property
    def display_type(self) -> str:
        """Return a human-readable file type."""
        if self.is_app_bundle:
            return "Application"
        if self.is_directory:
            return "Folder"
        if not self.extension:
            return "File"
        return self.extension.upper()


@dataclass
class FileOperation:
    """A single file operation to perform."""

    source: Path
    destination: Path
    reason: str

    @property
    def destination_folder(self) -> Path:
        """Return the destination folder."""
        return self.destination.parent


@dataclass
class OrganizationPlan:
    """Complete organization plan from Claude."""

    folders_to_create: list[Path] = field(default_factory=list)
    operations: list[FileOperation] = field(default_factory=list)
    skipped: list[tuple[Path, str]] = field(default_factory=list)

    @property
    def total_operations(self) -> int:
        """Return total number of operations."""
        return len(self.operations)

    @property
    def total_folders(self) -> int:
        """Return total number of folders to create."""
        return len(self.folders_to_create)
