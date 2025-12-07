"""Main EPUB repair orchestrator"""

import zipfile
import shutil
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass

from .epub_loader import EpubLoader, EpubStructure
from .epub_metadata import EpubMetadataRepairer
from .epub_css_cleanup import EpubCssCleanup
from ..models.metadata_models import Metadata


@dataclass
class RepairOptions:
    """Options for EPUB repair"""

    normalize_metadata: bool = True
    clean_css: bool = True
    remove_inline_styles: bool = True
    optimize_for_kindle: bool = True
    rebuild_toc: bool = False
    fix_missing_files: bool = True


class EpubRepairer:
    """Main class for repairing EPUB files"""

    def __init__(self, epub_path: Path):
        """
        Initialize EPUB repairer

        Args:
            epub_path: Path to EPUB file to repair
        """
        self.epub_path = epub_path
        self.loader = EpubLoader(epub_path)
        self.structure: Optional[EpubStructure] = None

    def analyze(self) -> EpubStructure:
        """
        Analyze EPUB and detect issues

        Returns:
            EpubStructure with analysis results
        """
        self.structure = self.loader.load()
        return self.structure

    def repair(
        self,
        output_path: Path,
        options: RepairOptions,
        custom_metadata: Optional[Dict] = None,
    ) -> Dict[str, any]:
        """
        Repair EPUB file

        Args:
            output_path: Path for repaired EPUB
            options: Repair options
            custom_metadata: Custom metadata to apply

        Returns:
            Dictionary with repair results
        """
        if not self.structure:
            self.analyze()

        results = {
            "success": False,
            "actions_taken": [],
            "errors": [],
        }

        try:
            # Create temporary directory for working
            temp_dir = output_path.parent / f"_temp_epub_{output_path.stem}"
            temp_dir.mkdir(exist_ok=True)

            # Extract EPUB to temp directory
            with zipfile.ZipFile(self.epub_path, "r") as epub_zip:
                epub_zip.extractall(temp_dir)

            # Repair metadata
            if options.normalize_metadata:
                self._repair_metadata(temp_dir, custom_metadata, results)

            # Clean CSS
            if options.clean_css:
                self._clean_css_files(temp_dir, options.optimize_for_kindle, results)

            # Remove inline styles
            if options.remove_inline_styles:
                self._remove_inline_styles(temp_dir, results)

            # Rebuild TOC (if needed)
            if options.rebuild_toc and not self.structure.toc_available:
                self._rebuild_toc(temp_dir, results)

            # Recreate EPUB
            self._create_epub(temp_dir, output_path)

            # Cleanup
            shutil.rmtree(temp_dir, ignore_errors=True)

            results["success"] = True
            results["output_path"] = str(output_path)

        except Exception as e:
            results["errors"].append(f"Repair failed: {str(e)}")

        return results

    def _repair_metadata(
        self,
        temp_dir: Path,
        custom_metadata: Optional[Dict],
        results: Dict,
    ):
        """Repair metadata in OPF file"""
        opf_path = temp_dir / self.structure.opf_path

        if not opf_path.exists():
            results["errors"].append("OPF file not found")
            return

        # Read OPF
        with open(opf_path, "r", encoding="utf-8") as f:
            opf_content = f.read()

        # Repair metadata
        repairer = EpubMetadataRepairer()
        opf_content = repairer.normalize_metadata(opf_content)

        # Apply custom metadata if provided
        if custom_metadata:
            opf_content = repairer.fill_missing_metadata(opf_content, custom_metadata)

        # Write back
        with open(opf_path, "w", encoding="utf-8") as f:
            f.write(opf_content)

        results["actions_taken"].append("Metadata normalized and updated")

    def _clean_css_files(
        self,
        temp_dir: Path,
        optimize_for_kindle: bool,
        results: Dict,
    ):
        """Clean all CSS files"""
        cleaner = EpubCssCleanup(aggressive=False)
        css_count = 0

        # Find and clean all CSS files
        for css_file in temp_dir.rglob("*.css"):
            try:
                with open(css_file, "r", encoding="utf-8") as f:
                    css_content = f.read()

                # Clean CSS
                if optimize_for_kindle:
                    cleaned_css = cleaner.optimize_for_kindle(css_content)
                else:
                    cleaned_css = cleaner.clean_css(css_content)

                # Write back
                with open(css_file, "w", encoding="utf-8") as f:
                    f.write(cleaned_css)

                css_count += 1

            except Exception as e:
                results["errors"].append(f"Error cleaning CSS {css_file.name}: {str(e)}")

        if css_count > 0:
            results["actions_taken"].append(f"Cleaned {css_count} CSS file(s)")

    def _remove_inline_styles(self, temp_dir: Path, results: Dict):
        """Remove inline styles from HTML files"""
        cleaner = EpubCssCleanup()
        html_count = 0

        # Find and clean all HTML files
        for html_file in temp_dir.rglob("*.xhtml"):
            try:
                with open(html_file, "r", encoding="utf-8") as f:
                    html_content = f.read()

                # Clean inline styles
                cleaned_html = cleaner.clean_inline_styles(html_content)

                # Write back
                with open(html_file, "w", encoding="utf-8") as f:
                    f.write(cleaned_html)

                html_count += 1

            except Exception:
                pass

        # Also check .html files
        for html_file in temp_dir.rglob("*.html"):
            try:
                with open(html_file, "r", encoding="utf-8") as f:
                    html_content = f.read()

                cleaned_html = cleaner.clean_inline_styles(html_content)

                with open(html_file, "w", encoding="utf-8") as f:
                    f.write(cleaned_html)

                html_count += 1

            except Exception:
                pass

        if html_count > 0:
            results["actions_taken"].append(f"Removed inline styles from {html_count} file(s)")

    def _rebuild_toc(self, temp_dir: Path, results: Dict):
        """Rebuild table of contents"""
        # This is a placeholder - full TOC rebuild is complex
        results["actions_taken"].append("TOC rebuild requested (not yet implemented)")

    def _create_epub(self, source_dir: Path, output_path: Path):
        """Create EPUB file from directory"""
        with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as epub_zip:
            # Add mimetype first (uncompressed)
            mimetype_path = source_dir / "mimetype"
            if mimetype_path.exists():
                epub_zip.write(
                    mimetype_path,
                    "mimetype",
                    compress_type=zipfile.ZIP_STORED
                )

            # Add all other files
            for file_path in source_dir.rglob("*"):
                if file_path.is_file() and file_path.name != "mimetype":
                    arcname = str(file_path.relative_to(source_dir))
                    epub_zip.write(file_path, arcname)
