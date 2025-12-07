"""Metadata models for eBooks"""

from dataclasses import dataclass, field
from typing import List, Optional
from datetime import date


@dataclass
class Metadata:
    """Represents eBook metadata"""

    title: str
    authors: List[str] = field(default_factory=list)
    language: str = "es"
    publisher: Optional[str] = None
    publication_date: Optional[date] = None
    description: Optional[str] = None
    identifiers: dict = field(default_factory=dict)  # ISBN, UUID, etc.
    subject: List[str] = field(default_factory=list)  # Tags/categories
    rights: Optional[str] = None
    cover_image_path: Optional[str] = None

    def __post_init__(self):
        """Validate and normalize metadata"""
        self.title = self._normalize_string(self.title)
        if not self.title:
            raise ValueError("Title cannot be empty")

        self.authors = [self._normalize_string(author) for author in self.authors]

        if not self.language:
            self.language = "es"

        if self.publisher:
            self.publisher = self._normalize_string(self.publisher)

        if self.description:
            self.description = self._normalize_string(self.description)

    @staticmethod
    def _normalize_string(text: str) -> str:
        """Normalize whitespace in strings"""
        if not text:
            return ""
        return " ".join(text.split())

    def add_identifier(self, scheme: str, value: str):
        """Add an identifier (ISBN, UUID, etc.)"""
        self.identifiers[scheme] = value

    def get_identifier(self, scheme: str) -> Optional[str]:
        """Get an identifier by scheme"""
        return self.identifiers.get(scheme)

    def add_author(self, author: str):
        """Add an author"""
        author = self._normalize_string(author)
        if author and author not in self.authors:
            self.authors.append(author)

    def add_subject(self, subject: str):
        """Add a subject/tag"""
        subject = self._normalize_string(subject)
        if subject and subject not in self.subject:
            self.subject.append(subject)
