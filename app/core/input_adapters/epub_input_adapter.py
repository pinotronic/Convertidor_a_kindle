"""EPUB input adapter for reading existing EPUB files"""

import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Tuple, List, Dict, Optional
import re

from ..models.book_models import Book, Chapter, Resource
from ..models.metadata_models import Metadata


class EpubInputAdapter:
    """Adapter for reading EPUB files and converting to Book model"""

    # Common namespaces in EPUB
    NAMESPACES = {
        "opf": "http://www.idpf.org/2007/opf",
        "dc": "http://purl.org/dc/elements/1.1/",
        "xhtml": "http://www.w3.org/1999/xhtml",
        "epub": "http://www.idpf.org/2007/ops",
    }

    def __init__(self):
        """Initialize EPUB adapter"""
        pass

    def read(self, file_path: Path) -> Tuple[Book, Metadata]:
        """
        Read EPUB file and convert to Book model

        Args:
            file_path: Path to EPUB file

        Returns:
            Tuple of (Book, Metadata)
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Open EPUB (ZIP file)
        with zipfile.ZipFile(file_path, "r") as epub_zip:
            # Find OPF file
            opf_path = self._find_opf_path(epub_zip)

            # Parse OPF
            opf_content = epub_zip.read(opf_path).decode("utf-8")
            opf_root = ET.fromstring(opf_content)

            # Extract metadata
            metadata = self._extract_metadata(opf_root)

            # Extract book content
            book = self._extract_book(epub_zip, opf_root, opf_path)

        return book, metadata

    def _find_opf_path(self, epub_zip: zipfile.ZipFile) -> str:
        """Find the path to the OPF file"""
        # Read container.xml
        try:
            container_content = epub_zip.read("META-INF/container.xml").decode("utf-8")
            container_root = ET.fromstring(container_content)

            # Find rootfile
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

    def _extract_metadata(self, opf_root: ET.Element) -> Metadata:
        """Extract metadata from OPF file"""
        # Find metadata element
        metadata_elem = opf_root.find("opf:metadata", self.NAMESPACES)
        if metadata_elem is None:
            metadata_elem = opf_root.find("metadata")

        if metadata_elem is None:
            return Metadata(title="Unknown Title", authors=["Unknown Author"])

        # Title
        title_elem = metadata_elem.find("dc:title", self.NAMESPACES)
        title = title_elem.text if title_elem is not None and title_elem.text else "Unknown Title"

        # Authors
        authors = []
        for creator_elem in metadata_elem.findall("dc:creator", self.NAMESPACES):
            if creator_elem.text:
                authors.append(creator_elem.text)

        if not authors:
            authors = ["Unknown Author"]

        # Language
        lang_elem = metadata_elem.find("dc:language", self.NAMESPACES)
        language = lang_elem.text if lang_elem is not None and lang_elem.text else "es"

        # Publisher
        publisher_elem = metadata_elem.find("dc:publisher", self.NAMESPACES)
        publisher = publisher_elem.text if publisher_elem is not None else None

        # Description
        desc_elem = metadata_elem.find("dc:description", self.NAMESPACES)
        description = desc_elem.text if desc_elem is not None else None

        # Subjects
        subjects = []
        for subject_elem in metadata_elem.findall("dc:subject", self.NAMESPACES):
            if subject_elem.text:
                subjects.append(subject_elem.text)

        # Create metadata
        metadata = Metadata(
            title=title,
            authors=authors,
            language=language,
            publisher=publisher,
            description=description,
            subject=subjects,
        )

        # Identifiers
        for identifier_elem in metadata_elem.findall("dc:identifier", self.NAMESPACES):
            if identifier_elem.text:
                scheme = identifier_elem.get("opf:scheme") or identifier_elem.get("scheme") or "uuid"
                metadata.add_identifier(scheme, identifier_elem.text)

        return metadata

    def _extract_book(
        self, epub_zip: zipfile.ZipFile, opf_root: ET.Element, opf_path: str
    ) -> Book:
        """Extract book content from EPUB"""
        book = Book()

        # Get base directory of OPF file
        base_dir = str(Path(opf_path).parent)
        if base_dir == ".":
            base_dir = ""

        # Parse manifest
        manifest = self._parse_manifest(opf_root, base_dir)

        # Parse spine (reading order)
        spine_items = self._parse_spine(opf_root)

        # Extract chapters in spine order
        for item_id in spine_items:
            if item_id in manifest:
                item_info = manifest[item_id]

                # Only process XHTML/HTML content files
                if "html" in item_info["media_type"]:
                    try:
                        content = epub_zip.read(item_info["href"]).decode("utf-8")
                        chapter = self._extract_chapter(content, item_info["href"])
                        if chapter:
                            book.add_chapter(chapter)
                    except Exception:
                        continue

        # Extract resources (images, CSS, etc.)
        for item_id, item_info in manifest.items():
            media_type = item_info["media_type"]

            # Skip HTML files (already processed)
            if "html" in media_type:
                continue

            # Extract resource
            try:
                content = epub_zip.read(item_info["href"])
                # Calculate relative path from OEBPS
                resource_path = item_info["href"]
                if base_dir:
                    resource_path = str(Path(item_info["href"]).relative_to(base_dir))

                resource = Resource(
                    path=resource_path,
                    media_type=media_type,
                    content=content,
                )
                book.add_resource(resource)
            except Exception:
                continue

        # Build table of contents
        book.build_toc_from_chapters()

        return book

    def _parse_manifest(self, opf_root: ET.Element, base_dir: str) -> Dict:
        """Parse manifest section"""
        manifest = {}

        manifest_elem = opf_root.find("opf:manifest", self.NAMESPACES)
        if manifest_elem is None:
            manifest_elem = opf_root.find("manifest")

        if manifest_elem is not None:
            for item in manifest_elem.findall("opf:item", self.NAMESPACES):
                item_id = item.get("id")
                href = item.get("href")
                media_type = item.get("media-type")

                if item_id and href:
                    # Construct full path
                    if base_dir:
                        full_href = str(Path(base_dir) / href)
                    else:
                        full_href = href

                    manifest[item_id] = {
                        "href": full_href,
                        "media_type": media_type or "application/octet-stream",
                    }

            # Fallback without namespace
            if not manifest:
                for item in manifest_elem.findall("item"):
                    item_id = item.get("id")
                    href = item.get("href")
                    media_type = item.get("media-type")

                    if item_id and href:
                        if base_dir:
                            full_href = str(Path(base_dir) / href)
                        else:
                            full_href = href

                        manifest[item_id] = {
                            "href": full_href,
                            "media_type": media_type or "application/octet-stream",
                        }

        return manifest

    def _parse_spine(self, opf_root: ET.Element) -> List[str]:
        """Parse spine section (reading order)"""
        spine_items = []

        spine_elem = opf_root.find("opf:spine", self.NAMESPACES)
        if spine_elem is None:
            spine_elem = opf_root.find("spine")

        if spine_elem is not None:
            for itemref in spine_elem.findall("opf:itemref", self.NAMESPACES):
                idref = itemref.get("idref")
                if idref:
                    spine_items.append(idref)

            # Fallback without namespace
            if not spine_items:
                for itemref in spine_elem.findall("itemref"):
                    idref = itemref.get("idref")
                    if idref:
                        spine_items.append(idref)

        return spine_items

    def _extract_chapter(self, html_content: str, file_path: str) -> Optional[Chapter]:
        """Extract chapter from HTML content"""
        try:
            # Parse HTML
            # Remove XML declaration if present
            html_content = re.sub(r'<\?xml[^>]*\?>', '', html_content)

            root = ET.fromstring(html_content)

            # Find title (from h1, h2, h3, or title tag)
            title = self._extract_title(root)

            # Extract body content
            body = root.find(".//xhtml:body", self.NAMESPACES)
            if body is None:
                body = root.find(".//body")
            if body is None:
                body = root  # Use entire document

            # Convert to HTML string
            content_html = self._element_to_html(body)

            return Chapter(
                title=title or Path(file_path).stem,
                content=content_html,
                level=1,
            )

        except Exception:
            # If parsing fails, return None
            return None

    def _extract_title(self, root: ET.Element) -> Optional[str]:
        """Extract title from HTML root"""
        # Try h1
        for h1 in root.findall(".//xhtml:h1", self.NAMESPACES):
            if h1.text:
                return h1.text.strip()

        for h1 in root.findall(".//h1"):
            if h1.text:
                return h1.text.strip()

        # Try h2
        for h2 in root.findall(".//xhtml:h2", self.NAMESPACES):
            if h2.text:
                return h2.text.strip()

        for h2 in root.findall(".//h2"):
            if h2.text:
                return h2.text.strip()

        # Try title
        title = root.find(".//xhtml:title", self.NAMESPACES)
        if title is not None and title.text:
            return title.text.strip()

        title = root.find(".//title")
        if title is not None and title.text:
            return title.text.strip()

        return None

    def _element_to_html(self, elem: ET.Element) -> str:
        """Convert XML element to HTML string"""
        # Simple conversion - just extract text with basic tags
        html_parts = []

        def process_element(el, depth=0):
            tag = el.tag.split("}")[-1] if "}" in el.tag else el.tag

            # Skip certain tags
            if tag in ["html", "head", "body", "title"]:
                for child in el:
                    process_element(child, depth)
                return

            # Process text content
            if tag in ["p", "h1", "h2", "h3", "h4", "h5", "h6", "div", "li", "blockquote"]:
                text = "".join(el.itertext()).strip()
                if text:
                    html_parts.append(f"<{tag}>{text}</{tag}>")
            elif tag == "br":
                html_parts.append("<br/>")
            elif tag == "img":
                src = el.get("src", "")
                html_parts.append(f'<img src="{src}" alt="Image"/>')
            else:
                # Process children
                for child in el:
                    process_element(child, depth + 1)

        process_element(elem)

        return "\n".join(html_parts)
