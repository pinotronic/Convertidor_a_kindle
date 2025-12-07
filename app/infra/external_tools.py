"""External tools integration (Calibre, epubcheck, etc.)"""

import subprocess
import shutil
from pathlib import Path
from typing import Optional, Tuple
from .logging_utils import get_logger


class ExternalToolsManager:
    """Manages external tools integration"""

    def __init__(self, calibre_path: Optional[str] = None, epubcheck_path: Optional[str] = None):
        """
        Initialize external tools manager

        Args:
            calibre_path: Custom path to Calibre ebook-convert
            epubcheck_path: Custom path to epubcheck
        """
        self.logger = get_logger()
        self.calibre_path = calibre_path
        self.epubcheck_path = epubcheck_path

    def find_calibre(self) -> Optional[Path]:
        """
        Find Calibre ebook-convert executable

        Returns:
            Path to ebook-convert or None if not found
        """
        # Try custom path first
        if self.calibre_path:
            custom_path = Path(self.calibre_path)
            if custom_path.exists():
                return custom_path

        # Try to find in PATH
        ebook_convert = shutil.which("ebook-convert")
        if ebook_convert:
            return Path(ebook_convert)

        # Common installation paths
        common_paths = [
            Path("C:/Program Files/Calibre2/ebook-convert.exe"),
            Path("C:/Program Files (x86)/Calibre2/ebook-convert.exe"),
            Path("/usr/bin/ebook-convert"),
            Path("/usr/local/bin/ebook-convert"),
            Path.home() / "Applications/calibre.app/Contents/MacOS/ebook-convert",
        ]

        for path in common_paths:
            if path.exists():
                return path

        return None

    def find_epubcheck(self) -> Optional[Path]:
        """
        Find epubcheck executable

        Returns:
            Path to epubcheck or None if not found
        """
        # Try custom path first
        if self.epubcheck_path:
            custom_path = Path(self.epubcheck_path)
            if custom_path.exists():
                return custom_path

        # Try to find in PATH
        epubcheck = shutil.which("epubcheck")
        if epubcheck:
            return Path(epubcheck)

        return None

    def convert_to_azw3(
        self, epub_path: Path, azw3_path: Path, timeout: int = 300
    ) -> Tuple[bool, str]:
        """
        Convert EPUB to AZW3 using Calibre

        Args:
            epub_path: Input EPUB file
            azw3_path: Output AZW3 file
            timeout: Timeout in seconds

        Returns:
            Tuple of (success, message)
        """
        calibre = self.find_calibre()

        if not calibre:
            return False, "Calibre not found. Please install Calibre or configure its path."

        if not epub_path.exists():
            return False, f"Input file not found: {epub_path}"

        try:
            # Run ebook-convert
            cmd = [
                str(calibre),
                str(epub_path),
                str(azw3_path),
                "--output-profile=kindle",
            ]

            self.logger.info(f"Running Calibre conversion: {epub_path.name} -> AZW3")

            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=timeout, encoding="utf-8"
            )

            if result.returncode == 0:
                if azw3_path.exists():
                    self.logger.info(f"AZW3 conversion successful: {azw3_path}")
                    return True, "Conversion successful"
                else:
                    return False, "Conversion completed but output file not found"
            else:
                error_msg = result.stderr or result.stdout or "Unknown error"
                self.logger.error(f"Calibre conversion failed: {error_msg}")
                return False, f"Calibre error: {error_msg}"

        except subprocess.TimeoutExpired:
            return False, f"Conversion timeout ({timeout}s)"
        except Exception as e:
            self.logger.error(f"Calibre conversion error: {str(e)}")
            return False, f"Error: {str(e)}"

    def validate_epub(self, epub_path: Path, timeout: int = 120) -> Tuple[bool, str]:
        """
        Validate EPUB file using epubcheck

        Args:
            epub_path: EPUB file to validate
            timeout: Timeout in seconds

        Returns:
            Tuple of (is_valid, message)
        """
        epubcheck = self.find_epubcheck()

        if not epubcheck:
            return True, "epubcheck not found (validation skipped)"

        if not epub_path.exists():
            return False, f"File not found: {epub_path}"

        try:
            cmd = [str(epubcheck), str(epub_path)]

            self.logger.info(f"Validating EPUB: {epub_path.name}")

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)

            if result.returncode == 0:
                self.logger.info(f"EPUB validation successful: {epub_path.name}")
                return True, "EPUB is valid"
            else:
                output = result.stdout or result.stderr or "Unknown validation errors"
                self.logger.warning(f"EPUB validation warnings: {output}")
                return False, f"Validation issues: {output}"

        except subprocess.TimeoutExpired:
            return False, f"Validation timeout ({timeout}s)"
        except Exception as e:
            self.logger.error(f"Validation error: {str(e)}")
            return False, f"Error: {str(e)}"
