"""Configuration management"""

import json
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class AppConfig:
    """Application configuration"""

    # Paths
    default_output_dir: str = "output"
    calibre_path: Optional[str] = None
    epubcheck_path: Optional[str] = None

    # Conversion defaults
    default_language: str = "es"
    default_font_size: str = "1em"
    default_margins: str = "1em"

    # Profiles
    active_profile: str = "default"

    # UI
    window_width: int = 1024
    window_height: int = 768
    theme: str = "light"

    @classmethod
    def load(cls, config_file: Path) -> "AppConfig":
        """
        Load configuration from JSON file

        Args:
            config_file: Path to config file

        Returns:
            AppConfig instance
        """
        if not config_file.exists():
            return cls()

        try:
            with open(config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return cls(**data)
        except Exception:
            return cls()

    def save(self, config_file: Path):
        """
        Save configuration to JSON file

        Args:
            config_file: Path to config file
        """
        config_file.parent.mkdir(parents=True, exist_ok=True)

        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(asdict(self), f, indent=4, ensure_ascii=False)

    def get_output_dir(self) -> Path:
        """Get output directory as Path"""
        return Path(self.default_output_dir)


class ConfigManager:
    """Manages application configuration"""

    def __init__(self, config_dir: Optional[Path] = None):
        """
        Initialize config manager

        Args:
            config_dir: Configuration directory (defaults to ~/.kindle_converter)
        """
        if config_dir is None:
            config_dir = Path.home() / ".kindle_converter"

        self.config_dir = config_dir
        self.config_file = config_dir / "config.json"
        self.config = AppConfig.load(self.config_file)

    def save(self):
        """Save current configuration"""
        self.config.save(self.config_file)

    def get(self) -> AppConfig:
        """Get current configuration"""
        return self.config

    def update(self, **kwargs):
        """Update configuration values"""
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
        self.save()
