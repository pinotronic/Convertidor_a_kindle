"""Book models for internal representation"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict
from pathlib import Path


@dataclass
class Resource:
    """Represents a resource (image, CSS, font, etc.)"""

    path: str  # Relative path within the eBook
    media_type: str  # MIME type
    content: Optional[bytes] = None  # Binary content
    source_path: Optional[Path] = None  # Original file path

    def __post_init__(self):
        """Ensure path uses forward slashes"""
        self.path = self.path.replace("\\", "/")


@dataclass
class Chapter:
    """Represents a chapter or section"""

    title: str
    content: str  # HTML content
    level: int = 1  # Hierarchy level (1 = main chapter, 2 = subsection, etc.)
    file_name: Optional[str] = None  # Suggested filename for EPUB

    def __post_init__(self):
        """Validate chapter data"""
        if not self.title:
            self.title = "Untitled Chapter"

        if self.level < 1:
            self.level = 1

        # Generate filename if not provided
        if not self.file_name:
            # Sanitize title for filename
            safe_title = "".join(
                c if c.isalnum() or c in (" ", "-", "_") else "_" for c in self.title
            )
            safe_title = safe_title.replace(" ", "_").lower()[:50]
            self.file_name = f"chapter_{safe_title}.xhtml"


@dataclass
class TableOfContentsEntry:
    """Represents an entry in the table of contents"""

    title: str
    href: str  # Link to chapter file
    level: int = 1
    children: List["TableOfContentsEntry"] = field(default_factory=list)


@dataclass
class Book:
    """Internal representation of a book"""

    chapters: List[Chapter] = field(default_factory=list)
    resources: List[Resource] = field(default_factory=list)
    toc: List[TableOfContentsEntry] = field(default_factory=list)
    css_content: Optional[str] = None  # Base CSS stylesheet

    def add_chapter(self, chapter: Chapter):
        """Add a chapter to the book"""
        self.chapters.append(chapter)

    def add_resource(self, resource: Resource):
        """Add a resource to the book"""
        # Avoid duplicates
        if not any(r.path == resource.path for r in self.resources):
            self.resources.append(resource)

    def get_resource(self, path: str) -> Optional[Resource]:
        """Get a resource by path"""
        path = path.replace("\\", "/")
        for resource in self.resources:
            if resource.path == path:
                return resource
        return None

    def build_toc_from_chapters(self):
        """Build table of contents from chapters"""
        self.toc = []
        for idx, chapter in enumerate(self.chapters):
            entry = TableOfContentsEntry(
                title=chapter.title,
                href=chapter.file_name or f"chapter_{idx:03d}.xhtml",
                level=chapter.level,
            )
            self.toc.append(entry)

    def get_chapter_count(self) -> int:
        """Get total number of chapters"""
        return len(self.chapters)

    def get_resource_count(self) -> int:
        """Get total number of resources"""
        return len(self.resources)
