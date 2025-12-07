"""TXT input adapter for converting plain text files to Book model"""

import re
from pathlib import Path
from typing import Tuple, List
from ..models.book_models import Book, Chapter
from ..models.metadata_models import Metadata


class TxtInputAdapter:
    """Adapter for reading TXT files and converting to Book model"""

    # Common chapter patterns in Spanish and English
    CHAPTER_PATTERNS = [
        r"^Cap[ií]tulo\s+(\d+|[IVXLCDM]+)[\s:.\-]*(.*)$",
        r"^Chapter\s+(\d+|[IVXLCDM]+)[\s:.\-]*(.*)$",
        r"^CAPÍTULO\s+(\d+|[IVXLCDM]+)[\s:.\-]*(.*)$",
        r"^CHAPTER\s+(\d+|[IVXLCDM]+)[\s:.\-]*(.*)$",
        r"^Parte\s+(\d+|[IVXLCDM]+)[\s:.\-]*(.*)$",
        r"^Part\s+(\d+|[IVXLCDM]+)[\s:.\-]*(.*)$",
    ]

    def __init__(self, chapter_patterns: List[str] = None):
        """
        Initialize TXT adapter

        Args:
            chapter_patterns: Custom regex patterns for detecting chapters
        """
        if chapter_patterns:
            self.chapter_patterns = chapter_patterns
        else:
            self.chapter_patterns = self.CHAPTER_PATTERNS

    def read(self, file_path: Path) -> Tuple[Book, Metadata]:
        """
        Read TXT file and convert to Book model

        Args:
            file_path: Path to TXT file

        Returns:
            Tuple of (Book, Metadata)
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Try different encodings
        content = self._read_with_encoding(file_path)

        # Extract metadata from filename
        metadata = self._extract_metadata(file_path)

        # Create book from content
        book = self._parse_content(content)

        return book, metadata

    def _read_with_encoding(self, file_path: Path) -> str:
        """Try reading file with different encodings"""
        encodings = ["utf-8", "latin-1", "cp1252", "iso-8859-1"]

        for encoding in encodings:
            try:
                with open(file_path, "r", encoding=encoding) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue

        raise ValueError(f"Could not decode file with any supported encoding: {file_path}")

    def _extract_metadata(self, file_path: Path) -> Metadata:
        """Extract basic metadata from filename"""
        # Use filename as title (without extension)
        title = file_path.stem

        # Default metadata
        metadata = Metadata(
            title=title,
            authors=["Unknown Author"],
            language="es",
        )

        return metadata

    def _parse_content(self, content: str) -> Book:
        """Parse text content into chapters"""
        book = Book()
        lines = content.split("\n")

        current_chapter_title = None
        current_chapter_content = []
        chapter_number = 0

        for line in lines:
            # Check if line matches a chapter pattern
            chapter_match = self._match_chapter(line)

            if chapter_match:
                # Save previous chapter
                if current_chapter_content:
                    chapter = self._create_chapter(
                        current_chapter_title or f"Capítulo {chapter_number}",
                        current_chapter_content,
                    )
                    book.add_chapter(chapter)

                # Start new chapter
                chapter_number += 1
                current_chapter_title = chapter_match.strip() or f"Capítulo {chapter_number}"
                current_chapter_content = []
            else:
                # Add line to current chapter
                current_chapter_content.append(line)

        # Add final chapter
        if current_chapter_content:
            chapter = self._create_chapter(
                current_chapter_title or f"Capítulo {chapter_number}" if chapter_number > 0 else "Contenido",
                current_chapter_content,
            )
            book.add_chapter(chapter)

        # If no chapters were detected, create a single chapter with all content
        if book.get_chapter_count() == 0:
            chapter = self._create_chapter("Contenido", lines)
            book.add_chapter(chapter)

        # Build table of contents
        book.build_toc_from_chapters()

        return book

    def _match_chapter(self, line: str) -> str | None:
        """Check if line matches any chapter pattern"""
        line = line.strip()

        for pattern in self.chapter_patterns:
            match = re.match(pattern, line, re.IGNORECASE)
            if match:
                # Return the full matched line as chapter title
                return line

        return None

    def _create_chapter(self, title: str, content_lines: List[str]) -> Chapter:
        """Create a Chapter object from title and content lines"""
        # Convert plain text to simple HTML
        html_content = self._text_to_html(content_lines)

        return Chapter(
            title=title,
            content=html_content,
            level=1,
        )

    def _text_to_html(self, lines: List[str]) -> str:
        """Convert plain text lines to simple HTML"""
        html_parts = []

        for line in lines:
            line = line.rstrip()

            # Empty line -> paragraph break
            if not line:
                html_parts.append("<br/>")
            else:
                # Escape HTML special characters
                line = (
                    line.replace("&", "&amp;")
                    .replace("<", "&lt;")
                    .replace(">", "&gt;")
                    .replace('"', "&quot;")
                )
                html_parts.append(f"<p>{line}</p>")

        return "\n".join(html_parts)
