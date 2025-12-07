#!/usr/bin/env python3
"""Main application entry point"""

import sys
from pathlib import Path

# Add app directory to Python path
app_dir = Path(__file__).parent.parent
sys.path.insert(0, str(app_dir))

from app.gui.main_window import main

if __name__ == "__main__":
    sys.exit(main())
