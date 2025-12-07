"""EPUB loader for repair functionality"""

import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field


@dataclass
class EpubStructure:
    """Represents the structure of an EPUB file"""

    opf_path: str
    base_dir: str
    manifest: Dict[str, Dict[str, str]] = field(default_factory=dict)
    spine: List[str] = field(default_factory=list)
    metadata: Dict[str, any] = field(default_factory=dict)
    toc_available: bool = False
    cover_id: Optional[str] = None
    chapters: List[Dict[str, str]] = field(default_factory=list)
    resources: List[Dict[str, str]] = field(default_factory=list)
    issues: List[str] = field(default_factory=list)


class EpubLoader:
    """Load and analyze EPUB files for repair"""

    NAMESPACES = {
        "opf": "http://www.idpf.org/2007/opf",
        "dc": "http://purl.org/dc/elements/1.1/",
        "xhtml": "http://www.w3.org/1999/xhtml",
        "ncx": "http://www.daisy.org/z3986/2005/ncx/",
    }

    def __init__(self, epub_path: Path):
        """
        Initialize EPUB loader

        Args:
            epub_path: Path to EPUB file
        """
        self.epub_path = epub_path
        self.structure = None

    def load(self) -> EpubStructure:
        """
        Load and analyze EPUB structure

        Returns:
            EpubStructure object with complete information
        """
        if not self.epub_path.exists():
            raise FileNotFoundError(f"EPUB file not found: {self.epub_path}")

        with zipfile.ZipFile(self.epub_path, "r") as epub_zip:
            # Find OPF file
            opf_path = self._find_opf_path(epub_zip)
            base_dir = str(Path(opf_path).parent)
            if base_dir == ".":
                base_dir = ""

            # Parse OPF
            opf_content = epub_zip.read(opf_path).decode("utf-8")
            opf_root = ET.fromstring(opf_content)

            # Create structure
            self.structure = EpubStructure(opf_path=opf_path, base_dir=base_dir)

            # Extract information
            self._extract_metadata(opf_root)
            self._extract_manifest(opf_root, base_dir)
            self._extract_spine(opf_root)
            self._analyze_toc(epub_zip, base_dir)
            self._categorize_items()
            self._detect_issues(epub_zip)

        return self.structure

    def _find_opf_path(self, epub_zip: zipfile.ZipFile) -> str:
        """Find the path to the OPF file"""
        try:
            container_content = epub_zip.read("META-INF/container.xml").decode("utf-8")
            container_root = ET.fromstring(container_content)
            rootfile = container_root.find(
                ".//{urn:oasis:names:tc:opendocument:xmlns:container}rootfile"
            )
            if rootfile is not None:
                return rootfile.get("full-path")
        except Exception:
            pass

        # Fallback: search for .opf files
        for name in epub_zip.namelist():
            if name.endswith(".opf"):
                return name

        raise ValueError("Could not find OPF file in EPUB")

    def _extract_metadata(self, opf_root: ET.Element):
        """Extract metadata from OPF"""
        metadata_elem = opf_root.find("opf:metadata", self.NAMESPACES)
        if metadata_elem is None:
            metadata_elem = opf_root.find("metadata")

        if metadata_elem is None:
            self.structure.issues.append("No metadata section found")
            return

        # Extract common metadata fields
        fields = {
            "title": "dc:title",
            "creator": "dc:creator",
            "language": "dc:language",
            "publisher": "dc:publisher",
            "date": "dc:date",
            "description": "dc:description",
            "identifier": "dc:identifier",
        }

        for key, tag in fields.items():
            elements = metadata_elem.findall(tag, self.NAMESPACES)
            if elements:
                if key in ["creator", "identifier"]:
                    self.structure.metadata[key] = [el.text for el in elements if el.text]
                else:
                    self.structure.metadata[key] = elements[0].text if elements[0].text else ""
            else:
                self.structure.metadata[key] = [] if key in ["creator", "identifier"] else ""

        # Check for required metadata
        if not self.structure.metadata.get("title"):
            self.structure.issues.append("Missing title in metadata")
        if not self.structure.metadata.get("creator"):
            self.structure.issues.append("Missing author/creator in metadata")
        if not self.structure.metadata.get("language"):
            self.structure.issues.append("Missing language in metadata")

    def _extract_manifest(self, opf_root: ET.Element, base_dir: str):
        """Extract manifest from OPF"""
        manifest_elem = opf_root.find("opf:manifest", self.NAMESPACES)
        if manifest_elem is None:
            manifest_elem = opf_root.find("manifest")

        if manifest_elem is None:
            self.structure.issues.append("No manifest section found")
            return

        for item in manifest_elem.findall("opf:item", self.NAMESPACES):
            item_id = item.get("id")
            href = item.get("href")
            media_type = item.get("media-type")
            properties = item.get("properties", "")

            if item_id and href:
                full_href = str(Path(base_dir) / href) if base_dir else href

                self.structure.manifest[item_id] = {
                    "href": full_href,
                    "media_type": media_type or "unknown",
                    "properties": properties,
                }

                # Check for cover
                if "cover" in properties.lower() or "cover" in item_id.lower():
                    self.structure.cover_id = item_id

        # Fallback without namespace
        if not self.structure.manifest:
            for item in manifest_elem.findall("item"):
                item_id = item.get("id")
                href = item.get("href")
                media_type = item.get("media-type")

                if item_id and href:
                    full_href = str(Path(base_dir) / href) if base_dir else href
                    self.structure.manifest[item_id] = {
                        "href": full_href,
                        "media_type": media_type or "unknown",
                        "properties": "",
                    }

    def _extract_spine(self, opf_root: ET.Element):
        """Extract spine from OPF"""
        spine_elem = opf_root.find("opf:spine", self.NAMESPACES)
        if spine_elem is None:
            spine_elem = opf_root.find("spine")

        if spine_elem is None:
            self.structure.issues.append("No spine section found")
            return

        for itemref in spine_elem.findall("opf:itemref", self.NAMESPACES):
            idref = itemref.get("idref")
            if idref:
                self.structure.spine.append(idref)

        # Fallback without namespace
        if not self.structure.spine:
            for itemref in spine_elem.findall("itemref"):
                idref = itemref.get("idref")
                if idref:
                    self.structure.spine.append(idref)

        if not self.structure.spine:
            self.structure.issues.append("Empty spine (no reading order)")

    def _analyze_toc(self, epub_zip: zipfile.ZipFile, base_dir: str):
        """Analyze table of contents"""
        # Check for NCX
        ncx_found = False
        for item_id, item_info in self.structure.manifest.items():
            if "ncx" in item_info["media_type"]:
                ncx_found = True
                break

        # Check for nav document (EPUB 3)
        nav_found = False
        for item_id, item_info in self.structure.manifest.items():
            if "nav" in item_info.get("properties", ""):
                nav_found = True
                break

        self.structure.toc_available = ncx_found or nav_found

        if not self.structure.toc_available:
            self.structure.issues.append("No table of contents found (NCX or nav)")

    def _categorize_items(self):
        """Categorize manifest items into chapters and resources"""
        for item_id in self.structure.spine:
            if item_id in self.structure.manifest:
                item_info = self.structure.manifest[item_id]
                self.structure.chapters.append({
                    "id": item_id,
                    "href": item_info["href"],
                    "media_type": item_info["media_type"],
                })

        for item_id, item_info in self.structure.manifest.items():
            media_type = item_info["media_type"]

            # Skip HTML content files
            if "html" in media_type:
                continue

            self.structure.resources.append({
                "id": item_id,
                "href": item_info["href"],
                "media_type": media_type,
            })

    def _detect_issues(self, epub_zip: zipfile.ZipFile):
        """Detect common issues in EPUB"""
        # Check for missing files in manifest
        for item_id, item_info in self.structure.manifest.items():
            href = item_info["href"]
            try:
                epub_zip.getinfo(href)
            except KeyError:
                self.structure.issues.append(f"Missing file referenced in manifest: {href}")

        # Check for orphaned files (files not in manifest)
        manifest_files = {item["href"] for item in self.structure.manifest.values()}
        for file_path in epub_zip.namelist():
            # Skip META-INF and mimetype
            if file_path.startswith("META-INF") or file_path == "mimetype":
                continue

            if file_path not in manifest_files and not file_path.endswith("/"):
                self.structure.issues.append(f"Orphaned file not in manifest: {file_path}")

        # Summary
        if not self.structure.issues:
            self.structure.issues.append("No issues detected")

    def get_summary(self) -> Dict[str, any]:
        """Get summary of EPUB structure"""
        if not self.structure:
            return {}

        return {
            "title": self.structure.metadata.get("title", "Unknown"),
            "authors": self.structure.metadata.get("creator", []),
            "language": self.structure.metadata.get("language", "Unknown"),
            "chapters_count": len(self.structure.chapters),
            "resources_count": len(self.structure.resources),
            "has_toc": self.structure.toc_available,
            "has_cover": self.structure.cover_id is not None,
            "issues_count": len(self.structure.issues),
            "issues": self.structure.issues,
        }
