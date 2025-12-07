"""Filesystem utilities for file operations"""

from pathlib import Path
from typing import Optional
import shutil


class FileSystem:
    """Centralized filesystem operations"""

    @staticmethod
    def ensure_directory(path: Path) -> Path:
        """
        Ensure directory exists, create if necessary

        Args:
            path: Directory path

        Returns:
            Path object
        """
        path.mkdir(parents=True, exist_ok=True)
        return path

    @staticmethod
    def safe_write_path(base_path: Path, filename: str) -> Path:
        """
        Generate a safe write path that doesn't overwrite existing files

        Args:
            base_path: Base directory
            filename: Desired filename

        Returns:
            Path that doesn't exist or has a numbered suffix
        """
        FileSystem.ensure_directory(base_path)

        target_path = base_path / filename

        # If file doesn't exist, use it
        if not target_path.exists():
            return target_path

        # Otherwise, add numbered suffix
        stem = target_path.stem
        suffix = target_path.suffix
        counter = 1

        while True:
            new_path = base_path / f"{stem}_{counter}{suffix}"
            if not new_path.exists():
                return new_path
            counter += 1

    @staticmethod
    def copy_file(source: Path, destination: Path) -> Path:
        """
        Copy file from source to destination

        Args:
            source: Source file path
            destination: Destination file path

        Returns:
            Destination path
        """
        if not source.exists():
            raise FileNotFoundError(f"Source file not found: {source}")

        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        return destination

    @staticmethod
    def read_binary(file_path: Path) -> bytes:
        """
        Read binary file

        Args:
            file_path: File path

        Returns:
            File contents as bytes
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        with open(file_path, "rb") as f:
            return f.read()

    @staticmethod
    def write_binary(file_path: Path, content: bytes) -> Path:
        """
        Write binary file

        Args:
            file_path: File path
            content: Binary content

        Returns:
            File path
        """
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, "wb") as f:
            f.write(content)

        return file_path

    @staticmethod
    def get_file_extension(file_path: Path) -> str:
        """
        Get file extension (lowercase, without dot)

        Args:
            file_path: File path

        Returns:
            Extension string
        """
        return file_path.suffix.lower().lstrip(".")

    @staticmethod
    def validate_file_type(file_path: Path, allowed_extensions: list) -> bool:
        """
        Validate if file has an allowed extension

        Args:
            file_path: File path
            allowed_extensions: List of allowed extensions (without dot)

        Returns:
            True if valid, False otherwise
        """
        ext = FileSystem.get_file_extension(file_path)
        return ext in [e.lower() for e in allowed_extensions]
