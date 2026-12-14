"""Bounded read-only history for the existing Tapo models; no orchestration state.

Domain semantics migrated from the retired adapter (see docs/source-migration.md).
The maintained tapo client owns the device protocol. Airflow owns retries/timeouts;
dlt owns durable loading. Network isolation must be supplied by the approved runtime.
"""

import asyncio
import hashlib
import importlib.metadata
import ipaddress
import json
import math
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

VERSION = "0.13.0"
METRICS = {
    "T310": {"temperature", "humidity"}, "T315": {"temperature", "humidity"},
    "T300": {"trigger_event"}, "P110": {"energy_wh_hourly", "power_w_5min"},
    "P410M": {"energy_import", "energy_export"},
}
REQUEST = {"start", "end", "metrics", "max_records", "max_bytes", "timeout_seconds", "page_size", "max_pages"}


class HistoryError(ValueError):
    """Fixed domain error codes only; never interpolate SDK errors or credentials."""


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def instant(value):
    try:
        value = datetime.fromisoformat(value) if isinstance(value, str) else value
        if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
            raise ValueError()
        return value.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError):
        raise HistoryError("tapo_absolute_timestamp_required") from None


def stamp(value):
    return instant(value).isoformat().replace("+00:00", "Z")


def check_options(cfg):
    try:
        required = {"device_key", "model", "address", "device_id", "firmware",
                    "metrics", "timezone", "library_version"}
        child = cfg["model"] in ("T310", "T315", "T300")
        if set(cfg) != required | ({"hub_id", "hub_firmware"} if child else set()):
            raise ValueError()
        if any(not isinstance(cfg[k], str) or not cfg[k] for k in required - {"metrics"}):
            raise ValueError()
        if (not isinstance(cfg["metrics"], list) or not cfg["metrics"]
                or len(set(cfg["metrics"])) != len(cfg["metrics"])):
            raise ValueError()
        address = ipaddress.ip_address(cfg["address"])
        networks = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7")
        if not any(address in ipaddress.ip_network(n) for n in networks):
            raise ValueError()
        if cfg["library_version"] != VERSION or not set(cfg["metrics"]) <= METRICS[cfg["model"]]:
            raise ValueError()
        if cfg["timezone"] != "Europe/Lisbon":
            raise ValueError()
        if child != (bool(cfg.get("hub_id")) and bool(cfg.get("hub_firmware"))):
            raise ValueError()
        if not child and ("hub_id" in cfg or "hub_firmware" in cfg):
            raise ValueError()
    except (ValueError, KeyError, TypeError):
        raise HistoryError("tapo_connection_policy_invalid") from None


def check_request(options, cfg, *, now=None):
    if not isinstance(options, dict) or set(options) != REQUEST:
        raise HistoryError("tapo_window_policy_required")
    start, end = instant(options["start"]), instant(options["end"])
    if start >= end or end > (now or datetime.now(timezone.utc)):
        raise HistoryError("tapo_closed_window_required")
    if (
        not isinstance(options["metrics"], list)
        or not options["metrics"]
        or len(set(options["metrics"])) != len(options["metrics"])
        or not set(options["metrics"]) <= set(cfg["metrics"])
        or any(type(options[k]) is not int or options[k] < 1 for k in REQUEST - {"start", "end", "metrics"})
    ):
        raise HistoryError("tapo_window_policy_invalid")
    return start, end


def json_value(value):
    """Convert library values without interpolating private exception messages."""
    if isinstance(value, datetime):
        return stamp(value)
    if isinstance(value, list):
        return [json_value(v) for v in value]
    if isinstance(value, dict):
        return {k: json_value(v) for k, v in value.items()}
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return value
    raise HistoryError("tapo_history_response_invalid")


class History:
    def __init__(self, cfg, options):
        self.cfg, self.options = cfg, options
        self.start, self.end = check_request(options, cfg)
        self.rows: list[dict] = []
        self.ids: dict[str, str] = {}
        self.bytes = 0

    def add(self, row):
        row = {"device_key": self.cfg["device_key"], "model": self.cfg["model"], **row}
        identity = {k: row[k] for k in ("device_key", "metric", "kind")}
        if row["kind"] == "coverage":
            identity["evidence"] = row
        else:
            identity.update({k: row[k] for k in ("observed_at", "end_at", "source_event_id")})
        row["id"] = digest(identity)
        fingerprint = digest(row)
        if row["id"] in self.ids:
            if self.ids[row["id"]] != fingerprint:
                raise HistoryError("tapo_history_identity_collision")
            return
        self.bytes += len(canonical(row).encode())
        if len(self.rows) >= self.options["max_records"] or self.bytes > self.options["max_bytes"]:
            raise HistoryError("tapo_history_budget_exceeded")
        self.ids[row["id"]] = fingerprint
        self.rows.append(row)

    def observation(self, metric, at, seconds, value, unit, payload, event_id=None):
        at = instant(at)
        end = at + timedelta(seconds=seconds)
        # A retained aggregate cannot be clipped or resampled to fit a gap.
        if at < self.start or at >= self.end or end > self.end:
            return
        self.add(
            {
                "kind": "interval" if seconds else "event",
                "metric": metric,
                "observed_at": stamp(at),
                "end_at": stamp(end) if seconds else None,
                "resolution_seconds": seconds,
                "value": value,
                "unit": unit,
                "source_event_id": event_id,
                "source_payload": json_value(payload),
            }
        )

    def coverage(self, metric, state, *, detail=None):
        self.add(
            {
                "kind": "coverage",
                "metric": metric,
                "window_start": stamp(self.start),
                "window_end": stamp(self.end),
                "status": state,
                "detail": detail or {},
            }
        )

    def interval_coverage(self, metric, seconds, *, retention_start=None, empty=False):
        rows = [r for r in self.rows if r["metric"] == metric and r["kind"] == "interval"]
        available = [r for r in rows if r["value"] is not None]
        cursor = self.start
        complete = True
        for row in sorted(available, key=lambda r: r["observed_at"]):
            if instant(row["observed_at"]) != cursor:
                complete = False
            cursor = instant(row["end_at"])
        complete = complete and cursor == self.end
        if complete:
            state = "complete"
        elif retention_start and self.end <= retention_start:
            state = "out_of_retention"
        elif empty:
            state = "empty"
        else:
            state = "partial"
        self.coverage(
            metric,
            state,
            detail={
                "resolution_seconds": seconds,
                "records": len(rows),
                "available": len(available),
                "retention_start": stamp(retention_start) if retention_start else None,
                "requested_before_retention": bool(retention_start and self.start < retention_start),
            },
        )

    def temperatures(self, response):
        payload = json_value(response.to_dict())
        records = payload["records"]
        retrieved = instant(payload["retrieved_at"])
        for item in records:
            # The last 15 minute bin can still be open on the hub.
            if instant(item["recorded_at"]) + timedelta(minutes=15) > retrieved:
                continue
            for metric in self.options["metrics"]:
                unit = payload["temperature_unit"] if metric == "temperature" else "%"
                self.observation(metric, item["recorded_at"], 900, item[metric], unit, item)
        for metric in self.options["metrics"]:
            self.interval_coverage(
                metric, 900, retention_start=retrieved - timedelta(hours=24), empty=not records
            )

    async def triggers(self, device):
        cursor, seen = 0, set()
        earliest = None
        exhausted = False
        for _ in range(self.options["max_pages"]):
            page = json_value((await device.get_trigger_logs(self.options["page_size"], cursor)).to_dict())
            logs = page["logs"]
            if not logs:
                exhausted = True
                break
            for item in logs:
                if type(item["id"]) is not int or item["id"] < 0:
                    raise HistoryError("tapo_history_response_invalid")
                earliest = min(earliest or instant(item["triggered_at"]), instant(item["triggered_at"]))
                self.observation(
                    "trigger_event", item["triggered_at"], 0, item["event"], None, item, str(item["id"])
                )
            next_cursor = min(item["id"] for item in logs)
            if next_cursor in seen or (cursor and next_cursor >= cursor):
                raise HistoryError("tapo_history_pagination_invalid")
            seen.add(next_cursor)
            if earliest <= self.start or next_cursor <= 1:
                exhausted = True
                break
            cursor = next_cursor - 1
        if not exhausted:
            raise HistoryError("tapo_history_page_budget_exceeded")
        count = sum(r["kind"] == "event" for r in self.rows)
        # Logs cannot prove that a quiet period had no lost events or how long
        # the hub retains logs. Never turn exhaustion into complete coverage.
        self.coverage(
            "trigger_event",
            "empty" if count == 0 else "unknown",
            detail={
                "records": count,
                "oldest_returned_at": stamp(earliest) if earliest else None,
                "retention_verified": False,
            },
        )

    async def power(self, device):
        from tapo.requests import PowerDataInterval

        cursor, stop = self.complete_bounds(300)
        if cursor >= stop:
            self.no_complete_interval("power_w_5min", 300)
            return
        received = 0
        for _ in range(self.options["max_pages"]):
            if cursor >= stop:
                break
            end = min(stop, cursor + timedelta(hours=12))
            response = json_value(
                (await device.get_power_data(PowerDataInterval.Every5Minutes, cursor, end)).to_dict()
            )
            received += len(response["entries"])
            for item in response["entries"]:
                self.observation("power_w_5min", item["start_date_time"], 300, item["power"], "W", item)
            cursor = end
        if cursor < stop:
            raise HistoryError("tapo_history_page_budget_exceeded")
        self.interval_coverage("power_w_5min", 300, empty=received == 0)

    def complete_bounds(self, seconds):
        """UTC grid shared by Lisbon's civil 5-minute/hourly source bins."""
        origin = datetime(1970, 1, 1, tzinfo=timezone.utc)
        step = timedelta(seconds=seconds)
        start = origin + ((self.start - origin) // step) * step
        if start < self.start:
            start += step
        return start, origin + ((self.end - origin) // step) * step

    def no_complete_interval(self, metric, seconds):
        self.coverage(
            metric,
            "partial",
            detail={
                "reason": "window_has_no_complete_source_interval",
                "resolution_seconds": seconds,
                "records": 0,
                "available": 0,
            },
        )

    async def energy(self, device):
        from tapo.requests import EnergyDataInterval

        begin, stop = self.complete_bounds(3600)
        if begin >= stop:
            self.no_complete_interval("energy_wh_hourly", 3600)
            return
        zone = ZoneInfo(self.cfg["timezone"])
        day = self.start.astimezone(zone).date()
        last = (self.end - timedelta(microseconds=1)).astimezone(zone).date()
        ambiguous = []
        received = 0
        for _ in range(self.options["max_pages"]):
            if day > last:
                break
            begin = datetime.combine(day, datetime.min.time(), zone)
            following = begin + timedelta(days=1)
            # Tapo has 24 civil bins even on a 23/25 hour day. Preserve those
            # source bins as evidence, without inventing hourly UTC samples.
            response = json_value(
                (await device.get_energy_data(EnergyDataInterval.Hourly, day, day, zone)).to_dict()
            )
            received += len(response["entries"])
            if begin.utcoffset() != following.utcoffset():
                ambiguous.append({"local_day": str(day), "source_payload": response})
            else:
                for item in response["entries"]:
                    self.observation(
                        "energy_wh_hourly", item["start_date_time"], 3600, item["energy"], "Wh", item
                    )
            day += timedelta(days=1)
        if day <= last:
            raise HistoryError("tapo_history_page_budget_exceeded")
        if ambiguous:
            self.coverage("energy_wh_hourly", "ambiguous_time", detail={"civil_bins": ambiguous})
        else:
            self.interval_coverage("energy_wh_hourly", 3600, empty=received == 0)


async def collect(history, credential):
    from tapo import ApiClient

    cfg, options = history.cfg, history.options
    client = ApiClient(credential["username"], credential["password"], timeout_s=options["timeout_seconds"])
    if cfg["model"] in ("T310", "T315", "T300"):
        hub = await client.h110(cfg["address"])
        info = (await hub.get_device_info()).to_dict()
        if (
            info.get("device_id") != cfg["hub_id"]
            or info.get("fw_ver") != cfg["hub_firmware"]
            or info.get("model") != "H110"
        ):
            raise HistoryError("tapo_device_identity_changed")
        device = await (
            hub.t300(device_id=cfg["device_id"])
            if cfg["model"] == "T300"
            else hub.t31x(device_id=cfg["device_id"])
        )
    else:
        device = await client.p110(cfg["address"])
    info = (await device.get_device_info()).to_dict()
    if (
        info.get("device_id") != cfg["device_id"]
        or info.get("model") != cfg["model"]
        or info.get("fw_ver") != cfg["firmware"]
    ):
        raise HistoryError("tapo_device_identity_changed")
    if cfg["model"] in ("T310", "T315"):
        history.temperatures(await device.get_temperature_humidity_records())
    elif cfg["model"] == "T300":
        await history.triggers(device)
    else:
        zone = await device.get_timezone()
        if str(zone.timezone) != cfg["timezone"]:
            raise HistoryError("tapo_device_timezone_changed")
        if "power_w_5min" in options["metrics"]:
            await history.power(device)
        if "energy_wh_hourly" in options["metrics"]:
            await history.energy(device)


def read_history(cfg, options, credential):
    """One bounded read. No discovery, cloud calls, controls, retry loop or proxy."""
    check_options(cfg)
    history = History(cfg, options)
    if cfg["model"] == "P410M":
        # Preserve the existing unsupported capability; do not develop a new API.
        for metric in options["metrics"]:
            history.coverage(metric, "unsupported", detail={"reason": "firmware_protocol_not_verified"})
    else:
        if any(os.environ.get(k) for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
                                          "http_proxy", "https_proxy", "all_proxy")):
            raise HistoryError("tapo_proxy_environment_forbidden")
        try:
            if importlib.metadata.version("tapo") != VERSION:
                raise HistoryError("tapo_library_version_mismatch")
            if (not isinstance(credential, dict) or set(credential) != {"username", "password"}
                    or not all(isinstance(v, str) and v for v in credential.values())):
                raise HistoryError("tapo_service_credential_invalid")
            async def bounded():
                await asyncio.wait_for(collect(history, credential), timeout=options["timeout_seconds"])
            asyncio.run(bounded())
        except HistoryError:
            raise
        except importlib.metadata.PackageNotFoundError:
            raise HistoryError("tapo_library_unavailable") from None
        except Exception:
            raise HistoryError("tapo_history_read_failed") from None
    return [{"id": row["id"], "revision": digest(row), "record": row} for row in history.rows]
