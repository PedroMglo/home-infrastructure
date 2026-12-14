"""Require dlt's official simplejson setting before any migration load.

This guards configuration mistakes, including direct library/CLI invocations.
It neither removes the required orjson distribution nor grants a security
exception. Runtime dependency auditing and platform admission remain mandatory.
"""

import os
import sys


def require_simplejson():
    if os.environ.get('DLT_USE_JSON') != 'simplejson':
        raise RuntimeError('dlt_simplejson_configuration_required')
    if 'orjson' in sys.modules:
        raise RuntimeError('dlt_json_process_already_uses_orjson')
