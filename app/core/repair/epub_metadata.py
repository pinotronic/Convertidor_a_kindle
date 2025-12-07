"""EPUB metadata repair and normalization"""

import xml.etree.ElementTree as ET
from typing import Dict, Optional
from datetime import datetime


class EpubMetadataRepairer:
    """Repair and normalize EPUB metadata"""

    NAMESPACES = {
        "opf": "http://www.idpf.org/2007/opf",
        "dc": "http://purl.org/dc/elements/1.1/",
    }

    def __init__(self):
        """Initialize metadata repairer"""
        pass

    def normalize_metadata(self, opf_content: str) -> str:
        """
        Normalize EPUB metadata

        Args:
            opf_content: OPF file content as string

        Returns:
            Normalized OPF content
        """
        # Register namespaces
        for prefix, uri in self.NAMESPACES.items():
            ET.register_namespace(prefix, uri)
        ET.register_namespace("", "http://www.idpf.org/2007/opf")

        root = ET.fromstring(opf_content)

        metadata_elem = root.find("opf:metadata", self.NAMESPACES)
        if metadata_elem is None:
            metadata_elem = root.find("metadata")

        if metadata_elem is None:
            return opf_content

        # Normalize title
        self._normalize_title(metadata_elem)

        # Normalize creators
        self._normalize_creators(metadata_elem)

        # Normalize language
        self._normalize_language(metadata_elem)

        # Add/update modified date
        self._update_modified_date(metadata_elem)

        # Normalize identifiers
        self._normalize_identifiers(metadata_elem)

        return ET.tostring(root, encoding="unicode")

    def _normalize_title(self, metadata_elem: ET.Element):
        """Normalize title metadata"""
        title_elem = metadata_elem.find("dc:title", self.NAMESPACES)

        if title_elem is None or not title_elem.text or not title_elem.text.strip():
            # Add or fix title
            if title_elem is None:
                title_elem = ET.SubElement(
                    metadata_elem, f"{{{self.NAMESPACES['dc']}}}title"
                )
            title_elem.text = "Untitled Book"
        else:
            # Normalize whitespace
            title_elem.text = " ".join(title_elem.text.split())

    def _normalize_creators(self, metadata_elem: ET.Element):
        """Normalize creator/author metadata"""
        creators = metadata_elem.findall("dc:creator", self.NAMESPACES)

        if not creators:
            # Add default creator
            creator_elem = ET.SubElement(
                metadata_elem, f"{{{self.NAMESPACES['dc']}}}creator"
            )
            creator_elem.text = "Unknown Author"
        else:
            # Normalize existing creators
            for creator in creators:
                if creator.text:
                    creator.text = " ".join(creator.text.split())

    def _normalize_language(self, metadata_elem: ET.Element):
        """Normalize language metadata"""
        lang_elem = metadata_elem.find("dc:language", self.NAMESPACES)

        if lang_elem is None or not lang_elem.text or not lang_elem.text.strip():
            # Add or fix language
            if lang_elem is None:
                lang_elem = ET.SubElement(
                    metadata_elem, f"{{{self.NAMESPACES['dc']}}}language"
                )
            lang_elem.text = "es"
        else:
            # Normalize language code (lowercase)
            lang_elem.text = lang_elem.text.strip().lower()

    def _update_modified_date(self, metadata_elem: ET.Element):
        """Update or add dcterms:modified metadata"""
        # Look for existing modified date
        modified_elem = None
        for meta in metadata_elem.findall("opf:meta", self.NAMESPACES):
            if meta.get("property") == "dcterms:modified":
                modified_elem = meta
                break

        # Update or create
        current_date = datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")

        if modified_elem is not None:
            modified_elem.text = current_date
        else:
            # Add new meta element
            meta_elem = ET.SubElement(metadata_elem, f"{{{self.NAMESPACES['opf']}}}meta")
            meta_elem.set("property", "dcterms:modified")
            meta_elem.text = current_date

    def _normalize_identifiers(self, metadata_elem: ET.Element):
        """Normalize identifier metadata"""
        identifiers = metadata_elem.findall("dc:identifier", self.NAMESPACES)

        if not identifiers:
            # Add UUID identifier
            import uuid
            identifier_elem = ET.SubElement(
                metadata_elem, f"{{{self.NAMESPACES['dc']}}}identifier"
            )
            identifier_elem.set("id", "book-id")
            identifier_elem.text = str(uuid.uuid4())

    def fill_missing_metadata(
        self, opf_content: str, metadata: Dict[str, any]
    ) -> str:
        """
        Fill missing metadata fields with provided values

        Args:
            opf_content: OPF file content
            metadata: Dictionary with metadata values

        Returns:
            Updated OPF content
        """
        root = ET.fromstring(opf_content)

        metadata_elem = root.find("opf:metadata", self.NAMESPACES)
        if metadata_elem is None:
            metadata_elem = root.find("metadata")

        if metadata_elem is None:
            return opf_content

        # Update title if provided
        if metadata.get("title"):
            title_elem = metadata_elem.find("dc:title", self.NAMESPACES)
            if title_elem is not None:
                title_elem.text = metadata["title"]

        # Update creators if provided
        if metadata.get("authors"):
            # Remove existing creators
            for creator in metadata_elem.findall("dc:creator", self.NAMESPACES):
                metadata_elem.remove(creator)

            # Add new creators
            for author in metadata["authors"]:
                creator_elem = ET.SubElement(
                    metadata_elem, f"{{{self.NAMESPACES['dc']}}}creator"
                )
                creator_elem.text = author

        # Update language if provided
        if metadata.get("language"):
            lang_elem = metadata_elem.find("dc:language", self.NAMESPACES)
            if lang_elem is not None:
                lang_elem.text = metadata["language"]

        # Update publisher if provided
        if metadata.get("publisher"):
            pub_elem = metadata_elem.find("dc:publisher", self.NAMESPACES)
            if pub_elem is None:
                pub_elem = ET.SubElement(
                    metadata_elem, f"{{{self.NAMESPACES['dc']}}}publisher"
                )
            pub_elem.text = metadata["publisher"]

        # Update description if provided
        if metadata.get("description"):
            desc_elem = metadata_elem.find("dc:description", self.NAMESPACES)
            if desc_elem is None:
                desc_elem = ET.SubElement(
                    metadata_elem, f"{{{self.NAMESPACES['dc']}}}description"
                )
            desc_elem.text = metadata["description"]

        return ET.tostring(root, encoding="unicode")
