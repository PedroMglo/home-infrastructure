#!/usr/bin/env python3
"""Compatibility entry point for sysworkspace home lab; use home.py directly."""
import subprocess
from home import main

if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        raise SystemExit(str(error))
