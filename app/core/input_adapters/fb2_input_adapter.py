"""FB2 input adapter for converting FictionBook 2.0 files to Book model"""

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Tuple, List, Optional
import base64
from ..models.book_models import Book, Chapter, Resource
from ..models.metadata_models import Metadata


class FB2InputAdapter:
    """Adapter for reading FB2 files and converting to Book model"""

    # FB2 namespace
    NS = {"fb": "http://www.gribuser.ru/xml/fictionbook/2.0"}

    def __init__(self):
        """Initialize FB2 adapter"""
        pass

    def read(self, file_path: Path) -> Tuple[Book, Metadata]:
        """
        Read FB2 file and convert to Book model

        Args:
            file_path: Path to FB2 file

        Returns:
            Tuple of (Book, Metadata)
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Parse XML
        tree = ET.parse(file_path)
        root = tree.getroot()

        # Extract metadata
        metadata = self._extract_metadata(root)

        # Extract book content
        book = self._extract_book(root)

        return book, metadata

    def _extract_metadata(self, root: ET.Element) -> Metadata:
        """Extract metadata from FB2 root element"""
        # Find description element
        desc = root.find("fb:description", self.NS)
        if desc is None:
            # Try without namespace
            desc = root.find("description")

        if desc is None:
            return Metadata(title="Unknown Title", authors=["Unknown Author"])

        # Title-info section
        title_info = desc.find("fb:title-info", self.NS)
        if title_info is None:
            title_info = desc.find("title-info")

        if title_info is None:
            return Metadata(title="Unknown Title", authors=["Unknown Author"])

        # Extract title
        title_elem = title_info.find("fb:book-title", self.NS)
        if title_elem is None:
            title_elem = title_info.find("book-title")
        title = title_elem.text if title_elem is not None and title_elem.text else "Unknown Title"

        # Extract authors
        authors = []
        for author_elem in title_info.findall("fb:author", self.NS):
            author_parts = []
            first_name = author_elem.find("fb:first-name", self.NS)
            if first_name is None:
                first_name = author_elem.find("first-name")
            if first_name is not None and first_name.text:
                author_parts.append(first_name.text)

            middle_name = author_elem.find("fb:middle-name", self.NS)
            if middle_name is None:
                middle_name = author_elem.find("middle-name")
            if middle_name is not None and middle_name.text:
                author_parts.append(middle_name.text)

            last_name = author_elem.find("fb:last-name", self.NS)
            if last_name is None:
                last_name = author_elem.find("last-name")
            if last_name is not None and last_name.text:
                author_parts.append(last_name.text)

            if author_parts:
                authors.append(" ".join(author_parts))

        # Fallback for authors without namespace
        if not authors:
            for author_elem in title_info.findall("author"):
                author_parts = []
                for name_type in ["first-name", "middle-name", "last-name"]:
                    name_elem = author_elem.find(name_type)
                    if name_elem is not None and name_elem.text:
                        author_parts.append(name_elem.text)
                if author_parts:
                    authors.append(" ".join(author_parts))

        if not authors:
            authors = ["Unknown Author"]

        # Extract language
        lang_elem = title_info.find("fb:lang", self.NS)
        if lang_elem is None:
            lang_elem = title_info.find("lang")
        language = lang_elem.text if lang_elem is not None and lang_elem.text else "es"

        # Extract genres (subjects)
        subjects = []
        for genre_elem in title_info.findall("fb:genre", self.NS):
            if genre_elem.text:
                subjects.append(genre_elem.text)
        if not subjects:
            for genre_elem in title_info.findall("genre"):
                if genre_elem.text:
                    subjects.append(genre_elem.text)

        # Create metadata
        metadata = Metadata(
            title=title,
            authors=authors,
            language=language,
            subject=subjects,
        )

        # Extract ISBN if available
        publish_info = desc.find("fb:publish-info", self.NS)
        if publish_info is None:
            publish_info = desc.find("publish-info")

        if publish_info is not None:
            isbn_elem = publish_info.find("fb:isbn", self.NS)
            if isbn_elem is None:
                isbn_elem = publish_info.find("isbn")
            if isbn_elem is not None and isbn_elem.text:
                metadata.add_identifier("ISBN", isbn_elem.text)

            publisher_elem = publish_info.find("fb:publisher", self.NS)
            if publisher_elem is None:
                publisher_elem = publish_info.find("publisher")
            if publisher_elem is not None and publisher_elem.text:
                metadata.publisher = publisher_elem.text

        return metadata

    def _extract_book(self, root: ET.Element) -> Book:
        """Extract book content from FB2 root element"""
        book = Book()

        # Extract binary resources (images)
        binaries = {}
        for binary_elem in root.findall("fb:binary", self.NS):
            binary_id = binary_elem.get("id")
            content_type = binary_elem.get("content-type", "image/jpeg")
            if binary_elem.text and binary_id:
                # Decode base64
                try:
                    binary_data = base64.b64decode(binary_elem.text.strip())
                    binaries[binary_id] = (binary_data, content_type)
                except Exception:
                    pass

        # Fallback for binaries without namespace
        if not binaries:
            for binary_elem in root.findall("binary"):
                binary_id = binary_elem.get("id")
                content_type = binary_elem.get("content-type", "image/jpeg")
                if binary_elem.text and binary_id:
                    try:
                        binary_data = base64.b64decode(binary_elem.text.strip())
                        binaries[binary_id] = (binary_data, content_type)
                    except Exception:
                        pass

        # Add binaries as resources
        for binary_id, (data, mime_type) in binaries.items():
            ext = mime_type.split("/")[-1]
            resource = Resource(
                path=f"images/{binary_id}.{ext}",
                media_type=mime_type,
                content=data,
            )
            book.add_resource(resource)

        # Extract body sections
        body = root.find("fb:body", self.NS)
        if body is None:
            body = root.find("body")

        if body is not None:
            self._process_sections(body, book, binaries)

        # Build table of contents
        book.build_toc_from_chapters()

        return book

    def _process_sections(
        self, parent: ET.Element, book: Book, binaries: dict, level: int = 1
    ):
        """Process FB2 sections recursively"""
        for section in parent.findall("fb:section", self.NS):
            self._process_section(section, book, binaries, level)

        # Fallback without namespace
        if not parent.findall("fb:section", self.NS):
            for section in parent.findall("section"):
                self._process_section(section, book, binaries, level)

    def _process_section(
        self, section: ET.Element, book: Book, binaries: dict, level: int
    ):
        """Process a single FB2 section"""
        # Extract title
        title_elem = section.find("fb:title", self.NS)
        if title_elem is None:
            title_elem = section.find("title")

        chapter_title = "Capítulo sin título"
        if title_elem is not None:
            title_parts = []
            for p in title_elem.findall("fb:p", self.NS):
                if p.text:
                    title_parts.append(p.text.strip())
            if not title_parts:
                for p in title_elem.findall("p"):
                    if p.text:
                        title_parts.append(p.text.strip())
            if title_parts:
                chapter_title = " ".join(title_parts)

        # Extract content
        content_html = self._section_to_html(section, binaries)

        # Create chapter
        chapter = Chapter(title=chapter_title, content=content_html, level=level)
        book.add_chapter(chapter)

        # Process subsections
        for subsection in section.findall("fb:section", self.NS):
            self._process_section(subsection, book, binaries, level + 1)

        if not section.findall("fb:section", self.NS):
            for subsection in section.findall("section"):
                self._process_section(subsection, book, binaries, level + 1)

    def _section_to_html(self, section: ET.Element, binaries: dict) -> str:
        """Convert FB2 section to HTML"""
        html_parts = []

        # Process paragraphs
        for elem in section:
            tag = elem.tag.replace("{http://www.gribuser.ru/xml/fictionbook/2.0}", "")

            if tag == "p":
                html_parts.append(self._element_to_html(elem, binaries))
            elif tag == "poem" or tag == "stanza":
                html_parts.append(self._poem_to_html(elem, binaries))
            elif tag == "cite":
                html_parts.append(self._cite_to_html(elem, binaries))
            elif tag == "subtitle":
                text = self._get_element_text(elem)
                html_parts.append(f"<h3>{text}</h3>")
            elif tag == "empty-line":
                html_parts.append("<br/>")
            elif tag == "image":
                html_parts.append(self._image_to_html(elem, binaries))

        return "\n".join(html_parts)

    def _element_to_html(self, elem: ET.Element, binaries: dict, tag: str = "p") -> str:
        """Convert FB2 element to HTML paragraph"""
        text = self._get_element_text_with_formatting(elem, binaries)
        return f"<{tag}>{text}</{tag}>"

    def _get_element_text_with_formatting(self, elem: ET.Element, binaries: dict) -> str:
        """Get element text with inline formatting preserved"""
        result = elem.text or ""

        for child in elem:
            child_tag = child.tag.replace("{http://www.gribuser.ru/xml/fictionbook/2.0}", "")

            if child_tag == "strong":
                child_text = self._get_element_text(child)
                result += f"<strong>{child_text}</strong>"
            elif child_tag == "emphasis":
                child_text = self._get_element_text(child)
                result += f"<em>{child_text}</em>"
            elif child_tag == "style":
                child_text = self._get_element_text(child)
                result += f"<span>{child_text}</span>"
            elif child_tag == "a":
                href = child.get("href", "#")
                child_text = self._get_element_text(child)
                result += f'<a href="{href}">{child_text}</a>'
            elif child_tag == "image":
                result += self._image_to_html(child, binaries)
            else:
                result += self._get_element_text(child)

            result += child.tail or ""

        return result

    def _get_element_text(self, elem: ET.Element) -> str:
        """Get all text from element recursively"""
        text = elem.text or ""
        for child in elem:
            text += self._get_element_text(child)
            text += child.tail or ""
        return text

    def _poem_to_html(self, elem: ET.Element, binaries: dict) -> str:
        """Convert FB2 poem/stanza to HTML"""
        lines = []
        for v in elem.findall("fb:v", self.NS):
            text = self._get_element_text(v)
            lines.append(f"<p><em>{text}</em></p>")

        if not lines:
            for v in elem.findall("v"):
                text = self._get_element_text(v)
                lines.append(f"<p><em>{text}</em></p>")

        return '<div class="poem">\n' + "\n".join(lines) + "\n</div>"

    def _cite_to_html(self, elem: ET.Element, binaries: dict) -> str:
        """Convert FB2 cite to HTML"""
        paragraphs = []
        for p in elem.findall("fb:p", self.NS):
            text = self._get_element_text_with_formatting(p, binaries)
            paragraphs.append(f"<p>{text}</p>")

        if not paragraphs:
            for p in elem.findall("p"):
                text = self._get_element_text_with_formatting(p, binaries)
                paragraphs.append(f"<p>{text}</p>")

        return '<blockquote>\n' + "\n".join(paragraphs) + "\n</blockquote>"

    def _image_to_html(self, elem: ET.Element, binaries: dict) -> str:
        """Convert FB2 image to HTML"""
        href = elem.get("{http://www.w3.org/1999/xlink}href")
        if not href:
            href = elem.get("href")

        if href and href.startswith("#"):
            binary_id = href[1:]
            if binary_id in binaries:
                mime_type = binaries[binary_id][1]
                ext = mime_type.split("/")[-1]
                img_path = f"../images/{binary_id}.{ext}"
                return f'<img src="{img_path}" alt="Image"/>'

        return ""
