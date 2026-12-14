"""Fail closed before importing dlt or accessing a source/destination."""

import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

PIPELINES=Path(__file__).resolve().parents[2]/'dlt/pipelines'
sys.path.insert(0,str(PIPELINES))
from casa_migration_json import require_simplejson  # noqa: E402
from catalog import load_catalog  # noqa: E402
from eredes_originals import load_reviewed_originals  # noqa: E402
from legacy_iot import load_legacy_iot  # noqa: E402
from matter import load_matter  # noqa: E402
from recorder import load_recorder  # noqa: E402
from tapo_history import load_history  # noqa: E402


class JsonGuardTests(unittest.TestCase):
    def test_missing_setting_rejects_before_library_import(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaisesRegex(RuntimeError,'^dlt_simplejson_configuration_required$'):
                require_simplejson()

    def test_explicit_orjson_is_rejected(self):
        with patch.dict(os.environ,{'DLT_USE_JSON':'orjson'}):
            with self.assertRaises(RuntimeError):
                require_simplejson()

    def test_unknown_backend_is_rejected(self):
        with patch.dict(os.environ,{'DLT_USE_JSON':'unexpected'}):
            with self.assertRaises(RuntimeError):
                require_simplejson()

    def test_already_imported_orjson_is_rejected(self):
        with patch.dict(os.environ,{'DLT_USE_JSON':'simplejson'}),patch.dict(sys.modules,{'orjson':object()}):
            with self.assertRaisesRegex(RuntimeError,'^dlt_json_process_already_uses_orjson$'):
                require_simplejson()

    def test_explicit_native_backend_in_clean_process_is_accepted(self):
        with patch.dict(os.environ,{'DLT_USE_JSON':'simplejson'}),patch.dict(sys.modules):
            sys.modules.pop('orjson',None)
            require_simplejson()

    def test_every_migration_loader_checks_before_dlt_or_io(self):
        cases=[('recorder',load_recorder,[],{'source_credentials':None,'destination_credentials':None,
                 'generation':'fixture_v1','dataset_name':'casa_migration_fixture','state_dir':'/tmp/fixture'}),
               ('catalog',load_catalog,[],{'source_credentials':None,'destination_credentials':None,
                 'source_generation':'fixture_v1','capture_id':'a'*32,'dataset_name':'casa_migration_fixture','state_dir':'/tmp/fixture'}),
               ('matter',load_matter,[{}],{'credentials':None,'generation':'fixture_v1','expected_nodes':{},
                 'dataset_name':'casa_migration_fixture','state_dir':'/tmp/fixture'}),
               ('tapo_history',load_history,[[]],{'credentials':None,'generation':'fixture_v1',
                 'dataset_name':'casa_migration_fixture','state_dir':'/tmp/fixture'}),
               ('eredes_originals',load_reviewed_originals,[[]],{'credentials':None,
                 'dataset_name':'casa_migration_fixture','state_dir':'/tmp/fixture'}),
               ('legacy_iot',load_legacy_iot,[],{'source_credentials':None,'destination_credentials':None,
                 'freeze_id':'fixture_v1','dataset_name':'casa_migration_fixture','state_dir':'/tmp/fixture'})]
        for name,function,args,kwargs in cases:
            with self.subTest(pipeline=name),patch.dict(os.environ,{},clear=True):
                with self.assertRaisesRegex(RuntimeError,'^dlt_simplejson_configuration_required$'):
                    function(*args,**kwargs)


if __name__=='__main__':
    unittest.main()
