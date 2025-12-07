"""DOCX input adapter for converting Microsoft Word files to Book model"""

from pathlib import Path
from typing import Tuple, List
from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl
from docx.table import _Cell, Table
from docx.enum.style import WD_STYLE_TYPE
import io

from ..models.book_models import Book, Chapter, Resource
from ..models.metadata_models import Metadata


class DocxInputAdapter:
    """Adapter for reading DOCX files and converting to Book model"""

    # Heading styles that indicate chapter starts
    HEADING_STYLES = [
        "Heading 1",
        "Heading1",
        "Título 1",
        "Heading 2",
        "Heading2",
        "Título 2",
    ]

    def __init__(self):
        """Initialize DOCX adapter"""
        pass

    def read(self, file_path: Path) -> Tuple[Book, Metadata]:
        """
        Read DOCX file and convert to Book model

        Args:
            file_path: Path to DOCX file

        Returns:
            Tuple of (Book, Metadata)
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Load document
        doc = Document(file_path)

        # Extract metadata
        metadata = self._extract_metadata(doc, file_path)

        # Extract book content
        book = self._extract_book(doc)

        return book, metadata

    def _extract_metadata(self, doc: Document, file_path: Path) -> Metadata:
        """Extract metadata from DOCX document"""
        core_props = doc.core_properties

        # Title
        title = core_props.title or file_path.stem

        # Author
        authors = []
        if core_props.author:
            authors.append(core_props.author)
        else:
            authors.append("Unknown Author")

        # Language (default to Spanish)
        language = "es"

        # Publisher
        publisher = None
        if hasattr(core_props, "publisher"):
            publisher = core_props.publisher

        # Description/comments
        description = core_props.comments if core_props.comments else None

        # Create metadata
        metadata = Metadata(
            title=title,
            authors=authors,
            language=language,
            publisher=publisher,
            description=description,
        )

        return metadata

    def _extract_book(self, doc: Document) -> Book:
        """Extract book content from DOCX document"""
        book = Book()

        # Extract images
        images = self._extract_images(doc)
        for resource in images:
            book.add_resource(resource)

        # Process paragraphs and detect chapters
        chapters = self._detect_chapters(doc)

        for chapter in chapters:
            book.add_chapter(chapter)

        # If no chapters detected, create a single chapter
        if book.get_chapter_count() == 0:
            content_html = self._document_to_html(doc)
            chapter = Chapter(
                title="Contenido",
                content=content_html,
                level=1,
            )
            book.add_chapter(chapter)

        # Build table of contents
        book.build_toc_from_chapters()

        return book

    def _extract_images(self, doc: Document) -> List[Resource]:
        """Extract images from DOCX document"""
        resources = []

        # Access document parts
        try:
            for rel in doc.part.rels.values():
                if "image" in rel.target_ref:
                    try:
                        image_part = rel.target_part
                        image_bytes = image_part.blob

                        # Determine media type
                        content_type = image_part.content_type

                        # Generate filename
                        ext = content_type.split("/")[-1]
                        if ext == "jpeg":
                            ext = "jpg"

                        filename = f"image_{len(resources):03d}.{ext}"

                        resource = Resource(
                            path=f"images/{filename}",
                            media_type=content_type,
                            content=image_bytes,
                        )
                        resources.append(resource)
                    except Exception:
                        continue
        except Exception:
            pass

        return resources

    def _detect_chapters(self, doc: Document) -> List[Chapter]:
        """Detect chapters based on heading styles"""
        chapters = []
        current_chapter_title = None
        current_chapter_paragraphs = []
        chapter_level = 1

        for paragraph in doc.paragraphs:
            # Check if this is a heading
            is_heading = False
            heading_level = 1

            if paragraph.style.name in self.HEADING_STYLES:
                is_heading = True
                if "1" in paragraph.style.name:
                    heading_level = 1
                elif "2" in paragraph.style.name:
                    heading_level = 2
                else:
                    heading_level = 1

            # Also check for bold, large text as potential headings
            if not is_heading and paragraph.text.strip():
                if self._looks_like_heading(paragraph):
                    is_heading = True
                    heading_level = 1

            if is_heading and paragraph.text.strip():
                # Save previous chapter
                if current_chapter_paragraphs:
                    chapter = Chapter(
                        title=current_chapter_title or "Capítulo",
                        content=self._paragraphs_to_html(current_chapter_paragraphs),
                        level=chapter_level,
                    )
                    chapters.append(chapter)

                # Start new chapter
                current_chapter_title = paragraph.text.strip()
                current_chapter_paragraphs = []
                chapter_level = heading_level
            else:
                # Add to current chapter
                current_chapter_paragraphs.append(paragraph)

        # Add final chapter
        if current_chapter_paragraphs:
            chapter = Chapter(
                title=current_chapter_title or "Capítulo",
                content=self._paragraphs_to_html(current_chapter_paragraphs),
                level=chapter_level,
            )
            chapters.append(chapter)

        return chapters

    def _looks_like_heading(self, paragraph: Paragraph) -> bool:
        """Check if paragraph looks like a heading"""
        text = paragraph.text.strip()

        # Short text (less than 100 chars)
        if len(text) > 100:
            return False

        # Check for bold
        if paragraph.runs:
            bold_count = sum(1 for run in paragraph.runs if run.bold)
            if bold_count > 0:
                return True

        # Check for chapter keywords
        heading_keywords = [
            "capítulo",
            "chapter",
            "parte",
            "part",
            "sección",
            "section",
        ]

        text_lower = text.lower()
        for keyword in heading_keywords:
            if text_lower.startswith(keyword):
                return True

        return False

    def _document_to_html(self, doc: Document) -> str:
        """Convert entire document to HTML"""
        return self._paragraphs_to_html(doc.paragraphs)

    def _paragraphs_to_html(self, paragraphs: List[Paragraph]) -> str:
        """Convert list of paragraphs to HTML"""
        html_parts = []

        for paragraph in paragraphs:
            html = self._paragraph_to_html(paragraph)
            if html:
                html_parts.append(html)

        return "\n".join(html_parts)

    def _paragraph_to_html(self, paragraph: Paragraph) -> str:
        """Convert a single paragraph to HTML"""
        if not paragraph.text.strip():
            return "<br/>"

        # Build HTML with inline formatting
        html_content = ""

        for run in paragraph.runs:
            text = run.text
            if not text:
                continue

            # Escape HTML
            text = (
                text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
            )

            # Apply formatting
            if run.bold:
                text = f"<strong>{text}</strong>"
            if run.italic:
                text = f"<em>{text}</em>"
            if run.underline:
                text = f"<u>{text}</u>"

            html_content += text

        # Wrap in paragraph tag
        return f"<p>{html_content}</p>"
