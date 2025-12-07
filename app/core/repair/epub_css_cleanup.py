"""EPUB CSS cleanup and optimization"""

import re
from typing import List, Set


class EpubCssCleanup:
    """Clean and optimize CSS in EPUB files"""

    # Problematic CSS properties to remove
    PROBLEMATIC_PROPERTIES = [
        "position: fixed",
        "position: absolute",
        "font-family:",  # Remove custom fonts that might not work on Kindle
        "font-size: [0-9]+px",  # Remove fixed pixel sizes
        "width: [0-9]+px",
        "height: [0-9]+px",
        "margin-left: -",  # Negative margins
        "margin-right: -",
        "page-break-before: always",  # Can cause issues
    ]

    # Safe CSS to keep
    SAFE_PROPERTIES = {
        "text-align",
        "text-indent",
        "margin",
        "padding",
        "font-weight",
        "font-style",
        "text-decoration",
        "line-height",
        "color",
    }

    def __init__(self, aggressive: bool = False):
        """
        Initialize CSS cleanup

        Args:
            aggressive: If True, remove more CSS properties
        """
        self.aggressive = aggressive

    def clean_css(self, css_content: str) -> str:
        """
        Clean CSS content

        Args:
            css_content: CSS file content

        Returns:
            Cleaned CSS content
        """
        # Remove comments
        css_content = re.sub(r'/\*.*?\*/', '', css_content, flags=re.DOTALL)

        # Remove problematic properties
        for prop_pattern in self.PROBLEMATIC_PROPERTIES:
            css_content = re.sub(
                rf'{prop_pattern}[^;]*;',
                '',
                css_content,
                flags=re.IGNORECASE
            )

        # Remove empty rules
        css_content = re.sub(r'[^}]+\{\s*\}', '', css_content)

        # Normalize whitespace
        css_content = re.sub(r'\s+', ' ', css_content)
        css_content = re.sub(r'\s*{\s*', ' {\n    ', css_content)
        css_content = re.sub(r'\s*}\s*', '\n}\n', css_content)
        css_content = re.sub(r'\s*;\s*', ';\n    ', css_content)

        # If aggressive mode, keep only safe properties
        if self.aggressive:
            css_content = self._keep_only_safe_properties(css_content)

        return css_content.strip()

    def clean_inline_styles(self, html_content: str) -> str:
        """
        Clean inline styles from HTML

        Args:
            html_content: HTML content

        Returns:
            HTML with cleaned inline styles
        """
        # Remove problematic inline styles
        def clean_style_attribute(match):
            style = match.group(1)

            # Remove problematic properties
            for prop_pattern in self.PROBLEMATIC_PROPERTIES:
                style = re.sub(
                    rf'{prop_pattern}[^;]*;?',
                    '',
                    style,
                    flags=re.IGNORECASE
                )

            # Remove style attribute if empty
            style = style.strip()
            if not style or style == ';':
                return ''

            return f' style="{style}"'

        html_content = re.sub(
            r' style="([^"]*)"',
            clean_style_attribute,
            html_content
        )

        return html_content

    def _keep_only_safe_properties(self, css_content: str) -> str:
        """Keep only safe CSS properties"""
        # Parse CSS rules
        rules = re.findall(r'([^{]+)\{([^}]+)\}', css_content)

        cleaned_rules = []

        for selector, properties in rules:
            selector = selector.strip()
            props = properties.split(';')

            safe_props = []
            for prop in props:
                prop = prop.strip()
                if not prop:
                    continue

                # Get property name
                prop_name = prop.split(':')[0].strip()

                # Keep if safe
                if prop_name in self.SAFE_PROPERTIES:
                    safe_props.append(prop)

            # Add rule if it has safe properties
            if safe_props:
                props_str = ';\n    '.join(safe_props)
                cleaned_rules.append(f'{selector} {{\n    {props_str};\n}}')

        return '\n\n'.join(cleaned_rules)

    def optimize_for_kindle(self, css_content: str) -> str:
        """
        Optimize CSS specifically for Kindle

        Args:
            css_content: CSS content

        Returns:
            Kindle-optimized CSS
        """
        # Clean first
        css_content = self.clean_css(css_content)

        # Add Kindle-friendly base styles
        kindle_base = """
body {
    font-family: serif;
    font-size: 1em;
    line-height: 1.5;
    text-align: justify;
}

p {
    margin: 0;
    text-indent: 1.5em;
}

h1, h2, h3, h4, h5, h6 {
    font-family: sans-serif;
    font-weight: bold;
    text-align: left;
    margin-top: 1em;
    margin-bottom: 0.5em;
}

h1 { font-size: 1.8em; }
h2 { font-size: 1.5em; }
h3 { font-size: 1.3em; }

img {
    max-width: 100%;
    height: auto;
}
"""

        # Combine with cleaned CSS
        return kindle_base + "\n\n" + css_content

    def remove_all_inline_styles(self, html_content: str) -> str:
        """
        Remove all inline styles from HTML

        Args:
            html_content: HTML content

        Returns:
            HTML without inline styles
        """
        return re.sub(r' style="[^"]*"', '', html_content)
