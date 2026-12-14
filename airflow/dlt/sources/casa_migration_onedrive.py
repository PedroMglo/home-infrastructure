"""Read the collector's existing archive with a dedicated read-only OAuth app.

No collector, scheduler, refresh-token implementation or remote write operations.
The approved runtime supplies rclone and a dedicated private renewable config.
"""

import configparser
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile

from casa_migration.contracts.eredes import MAX_FILE_BYTES, admit_original

MONTH = re.compile(r'20[0-9]{2}/(?:0[1-9]|1[0-2])')
MANIFEST = re.compile(r'[0-9a-f]{64}\.json')
BLOB = re.compile(r'(?:readings|load_profile|metadata)/20[0-9]{2}/(?:0[1-9]|1[0-2])/[0-9a-f]{64}\.(?:xlsx|json)')
INGESTION_CLIENT_ID = 'f9bd87e8-2a3c-4a46-8657-99bef2ad872b'
AUTHORITY = 'https://login.microsoftonline.com/consumers'
READ_SCOPES = {'Files.Read', 'offline_access'}


class ArchiveReadError(ValueError):
    """Fixed codes only: upstream output may contain tokens or private identifiers."""


def _json(content):
    def pairs(items):
        value = dict(items)
        if len(value) != len(items):
            raise ValueError('duplicate_json_fields')
        return value
    def constant(_value):
        raise ValueError('nonfinite_json')
    return json.loads(content, object_pairs_hook=pairs, parse_constant=constant)


def validate_config(path, expected_client):
    path = Path(path)
    if (path.is_symlink() or not path.is_file() or path.stat().st_uid != os.getuid()
            or stat.S_IMODE(path.stat().st_mode) & 0o077 or path.stat().st_size > 65536
            or path.parent.is_symlink() or path.parent.stat().st_uid != os.getuid()
            or stat.S_IMODE(path.parent.stat().st_mode) & 0o077):
        raise ArchiveReadError('onedrive_private_config_required')
    try:
        cfg = configparser.RawConfigParser()
        cfg.read(path)
        allowed = {'type', 'client_id', 'client_secret', 'drive_type', 'tenant', 'root_folder_id',
                   'drive_id', 'access_scopes', 'token', 'region', 'auth_url', 'token_url'}
        if cfg.sections() != ['eredes_app'] or cfg.defaults() or set(cfg['eredes_app']) - allowed:
            raise ValueError()
        remote = cfg['eredes_app']
        if (expected_client != INGESTION_CLIENT_ID or remote['type'] != 'onedrive'
                or remote['client_id'] != expected_client
                or remote['drive_type'] != 'personal' or remote['tenant'] != 'consumers'
                or not remote['drive_id'] or not remote['root_folder_id'] or remote.get('client_secret')
                or remote.get('region', 'global') != 'global'
                or remote['auth_url'] != AUTHORITY + '/oauth2/v2.0/authorize'
                or remote['token_url'] != AUTHORITY + '/oauth2/v2.0/token'
                or len(remote['access_scopes'].split()) != 2
                or set(remote['access_scopes'].split()) != READ_SCOPES):
            raise ValueError()
        token = json.loads(remote['token'])
        if not token.get('access_token') or not token.get('refresh_token'):
            raise ValueError()
    except (ValueError, KeyError, TypeError, configparser.Error):
        raise ArchiveReadError('onedrive_dedicated_read_scope_required') from None


class AppFolderReader:
    def __init__(self, config, expected_client, *, binary='rclone'):
        validate_config(config, expected_client)
        self.config, self.client, self.binary = str(Path(config).resolve()), expected_client, binary

    def _read(self, operation, path, maximum):
        # Callers cannot select a backend, method, URL, arguments or another remote.
        validate_config(self.config, self.client)
        args = [self.binary, '--config', self.config, '--retries', '1', '--low-level-retries', '1',
                '--contimeout', '15s', '--timeout', '45s', '--log-level', 'ERROR', operation,
                'eredes_app:' + path]
        if operation == 'cat':
            args += ['--count', str(maximum + 1)]
        else:
            args += ['--files-only', '--no-mimetype', '--no-modtime']
        # Native runtime must bound /tmp storage. Never capture private stderr or
        # let an unbounded listing enter memory; rclone/Airflow own transport/retries.
        try:
            with tempfile.TemporaryFile() as output:
                result = subprocess.run(args, stdout=output, stderr=subprocess.DEVNULL,
                                        timeout=60, env={'PATH': os.defpath}, check=False)
                if result.returncode:
                    raise ArchiveReadError('onedrive_read_or_renewal_failed')
                if output.tell() > maximum:
                    raise ArchiveReadError('onedrive_response_budget_exceeded')
                output.seek(0)
                return output.read(maximum + 1)
        except (OSError, subprocess.SubprocessError):
            raise ArchiveReadError('onedrive_read_or_renewal_failed') from None

    def manifests(self, month):
        if not MONTH.fullmatch(month):
            raise ArchiveReadError('onedrive_month_required')
        try:
            entries = _json(self._read('lsjson', 'manifests/' + month, 2 * 1024 * 1024))
            if not isinstance(entries, list) or len(entries) > 512:
                raise ValueError()
            names = []
            for row in entries:
                name = row['Path']
                if (row.get('IsDir') is not False or not MANIFEST.fullmatch(name)
                        or type(row.get('Size')) is not int or not 0 < row['Size'] <= 16384):
                    raise ValueError()
                names.append(name)
            if len(names) != len(set(names)):
                raise ValueError()
            return ['manifests/' + month + '/' + n for n in sorted(names)]
        except ArchiveReadError:
            raise
        except (ValueError, KeyError, TypeError):
            raise ArchiveReadError('onedrive_manifest_listing_invalid') from None

    def original(self, path):
        if not re.fullmatch(r'manifests/20[0-9]{2}/(?:0[1-9]|1[0-2])/[0-9a-f]{64}\.json', path):
            raise ArchiveReadError('onedrive_manifest_path_invalid')
        try:
            manifest = _json(self._read('cat', path, 16384))
            blob = manifest['remote_path']
            if not isinstance(blob, str) or not BLOB.fullmatch(blob):
                raise ValueError()
            content = self._read('cat', blob, MAX_FILE_BYTES)
            reviewed = admit_original(manifest, content)
            if '/'.join(path.split('/')[1:3]) != reviewed.captured_at.strftime('%Y/%m'):
                raise ValueError()
            # Publisher hashes only the original clean export metadata, not its
            # later transport envelope. Verify the same capture filename contract.
            clean = {k: manifest[k] for k in ('source', 'file_type', 'extracted_at', 'reference_period',
                                            'sha256', 'original_name', 'contract_version')}
            if 'reference_period_semantics' in manifest:
                clean['reference_period_semantics'] = manifest['reference_period_semantics']
            encoded = (json.dumps(clean, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()
            if path.rsplit('/', 1)[1] != hashlib.sha256(encoded).hexdigest() + '.json':
                raise ValueError()
            return manifest, content
        except ArchiveReadError:
            raise
        except (ValueError, KeyError, TypeError, AttributeError):
            raise ArchiveReadError('onedrive_original_integrity_failed') from None


def reviewed_originals(reader, months):
    if (not isinstance(months, list) or not 1 <= len(months) <= 24
            or len(set(months)) != len(months) or not all(MONTH.fullmatch(x) for x in months)
            or any(date.fromisoformat(x.replace('/', '-') + '-01') < date(2026, 10, 1) for x in months)):
        raise ArchiveReadError('onedrive_bounded_months_required')
    count, size = 0, 0
    for month in sorted(months):
        for path in reader.manifests(month):
            manifest, content = reader.original(path)
            count += 1
            size += len(content)
            if count > 512 or size > 128 * 1024 * 1024:
                raise ArchiveReadError('onedrive_archive_budget_exceeded')
            yield manifest, content
