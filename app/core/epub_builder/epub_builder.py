"""EPUB builder for creating EPUB files from Book model"""

import zipfile
import uuid
from pathlib import Path
from datetime import datetime
from typing import Optional
from ..models.book_models import Book, Resource
from ..models.metadata_models import Metadata


class EpubBuilder:
    """Builds EPUB files from Book and Metadata"""

    # EPUB 3 mimetype
    MIMETYPE = "application/epub+zip"

    # Default CSS for Kindle optimization
    DEFAULT_CSS = """
    body {
        font-family: serif;
        font-size: 1em;
        line-height: 1.5;
        margin: 1em;
        text-align: justify;
    }

    h1, h2, h3, h4, h5, h6 {
        font-family: sans-serif;
        font-weight: bold;
        margin-top: 1em;
        margin-bottom: 0.5em;
        text-align: left;
    }

    h1 { font-size: 1.8em; }
    h2 { font-size: 1.5em; }
    h3 { font-size: 1.3em; }

    p {
        margin: 0;
        text-indent: 1.5em;
    }

    p:first-of-type, h1 + p, h2 + p, h3 + p {
        text-indent: 0;
    }

    img {
        max-width: 100%;
        height: auto;
    }
    """

    def __init__(self, kindle_optimized: bool = True):
        """
        Initialize EPUB builder

        Args:
            kindle_optimized: Apply Kindle-specific optimizations
        """
        self.kindle_optimized = kindle_optimized

    def build(
        self,
        book: Book,
        metadata: Metadata,
        output_path: Path,
    ) -> Path:
        """
        Build EPUB file

        Args:
            book: Book model
            metadata: Metadata model
            output_path: Output file path for EPUB

        Returns:
            Path to created EPUB file
        """
        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Create EPUB package
        with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as epub:
            # Add mimetype (uncompressed, first file)
            epub.writestr("mimetype", self.MIMETYPE, compress_type=zipfile.ZIP_STORED)

            # Add META-INF/container.xml
            epub.writestr("META-INF/container.xml", self._create_container_xml())

            # Add content.opf
            epub.writestr("OEBPS/content.opf", self._create_content_opf(book, metadata))

            # Add toc.ncx
            epub.writestr("OEBPS/toc.ncx", self._create_toc_ncx(book, metadata))

            # Add nav.xhtml (EPUB 3)
            epub.writestr("OEBPS/nav.xhtml", self._create_nav_xhtml(book, metadata))

            # Add CSS
            css_content = book.css_content or self.DEFAULT_CSS
            epub.writestr("OEBPS/styles/style.css", css_content)

            # Add chapters
            for idx, chapter in enumerate(book.chapters):
                chapter_html = self._create_chapter_html(chapter, idx)
                file_name = chapter.file_name or f"chapter_{idx:03d}.xhtml"
                epub.writestr(f"OEBPS/text/{file_name}", chapter_html)

            # Add resources (images, fonts, etc.)
            for resource in book.resources:
                if resource.content:
                    epub.writestr(f"OEBPS/{resource.path}", resource.content)

        return output_path

    def _create_container_xml(self) -> str:
        """Create META-INF/container.xml"""
        return """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
    <rootfiles>
        <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
    </rootfiles>
</container>"""

    def _create_content_opf(self, book: Book, metadata: Metadata) -> str:
        """Create OEBPS/content.opf package document"""
        book_id = metadata.get_identifier("uuid") or str(uuid.uuid4())
        modified_date = datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")

        # Metadata section
        authors_dc = "\n".join(
            f'        <dc:creator id="creator{i}">{author}</dc:creator>'
            for i, author in enumerate(metadata.authors)
        )

        subjects_dc = "\n".join(
            f"        <dc:subject>{subject}</dc:subject>" for subject in metadata.subject
        )

        # Manifest section
        manifest_items = ['        <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>']
        manifest_items.append('        <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>')
        manifest_items.append('        <item id="css" href="styles/style.css" media-type="text/css"/>')

        for idx, chapter in enumerate(book.chapters):
            file_name = chapter.file_name or f"chapter_{idx:03d}.xhtml"
            manifest_items.append(
                f'        <item id="chapter{idx}" href="text/{file_name}" media-type="application/xhtml+xml"/>'
            )

        for idx, resource in enumerate(book.resources):
            manifest_items.append(
                f'        <item id="resource{idx}" href="{resource.path}" media-type="{resource.media_type}"/>'
            )

        # Spine section
        spine_items = [f'        <itemref idref="chapter{idx}"/>' for idx in range(len(book.chapters))]

        return f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="book-id">
    <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
        <dc:identifier id="book-id">{book_id}</dc:identifier>
        <dc:title>{metadata.title}</dc:title>
{authors_dc}
        <dc:language>{metadata.language}</dc:language>
        <meta property="dcterms:modified">{modified_date}</meta>
{subjects_dc}
    </metadata>
    <manifest>
{chr(10).join(manifest_items)}
    </manifest>
    <spine toc="ncx">
{chr(10).join(spine_items)}
    </spine>
</package>"""

    def _create_toc_ncx(self, book: Book, metadata: Metadata) -> str:
        """Create OEBPS/toc.ncx navigation document (EPUB 2 compatibility)"""
        book_id = metadata.get_identifier("uuid") or str(uuid.uuid4())

        nav_points = []
        for idx, toc_entry in enumerate(book.toc, start=1):
            nav_points.append(f"""    <navPoint id="navPoint-{idx}" playOrder="{idx}">
        <navLabel>
            <text>{toc_entry.title}</text>
        </navLabel>
        <content src="text/{toc_entry.href}"/>
    </navPoint>""")

        return f"""<?xml version="1.0" encoding="UTF-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
    <head>
        <meta name="dtb:uid" content="{book_id}"/>
        <meta name="dtb:depth" content="1"/>
        <meta name="dtb:totalPageCount" content="0"/>
        <meta name="dtb:maxPageNumber" content="0"/>
    </head>
    <docTitle>
        <text>{metadata.title}</text>
    </docTitle>
    <navMap>
{chr(10).join(nav_points)}
    </navMap>
</ncx>"""

    def _create_nav_xhtml(self, book: Book, metadata: Metadata) -> str:
        """Create OEBPS/nav.xhtml navigation document (EPUB 3)"""
        toc_items = []
        for toc_entry in book.toc:
            toc_items.append(f'            <li><a href="text/{toc_entry.href}">{toc_entry.title}</a></li>')

        return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<head>
    <title>{metadata.title}</title>
    <meta charset="UTF-8"/>
</head>
<body>
    <nav epub:type="toc" id="toc">
        <h1>Tabla de Contenidos</h1>
        <ol>
{chr(10).join(toc_items)}
        </ol>
    </nav>
</body>
</html>"""

    def _create_chapter_html(self, chapter, idx: int) -> str:
        """Create XHTML file for a chapter"""
        return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml">
<head>
    <title>{chapter.title}</title>
    <meta charset="UTF-8"/>
    <link rel="stylesheet" type="text/css" href="../styles/style.css"/>
</head>
<body>
    <h1>{chapter.title}</h1>
    {chapter.content}
</body>
</html>"""
