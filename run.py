#!/usr/bin/env python3
# SGX Downloader - Root Entry Point

import sys
from pathlib import Path

# Add project root to path
root = Path(__file__).parent
sys.path.insert(0, str(root))

if __name__ == '__main__':
    from src.main import main
    main()
