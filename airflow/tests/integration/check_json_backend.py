"""Fresh project-runtime JSON/backend acceptance; no network or data access."""

import json as standard_json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'dlt/pipelines'))
from casa_migration_json import require_simplejson  # noqa: E402

require_simplejson()
from dlt.common import json  # noqa: E402
import importlib.metadata  # noqa: E402

value={'zero':0,'flag':False,'unicode':'fixture-á','large_integer':2**80+13}
assert json.loads(json.dumps(value))==value
require_simplejson()
assert 'orjson' not in sys.modules
print(standard_json.dumps({'status':'PASS','dlt_version':importlib.metadata.version('dlt'),
                           'configured_backend':os.environ['DLT_USE_JSON'],
                           'orjson_imported':False,'large_integer_preserved':True,
                           'scope':'synthetic JSON roundtrip only; no runtime audit exemption'}))
