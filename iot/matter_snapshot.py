"""Read a narrow snapshot from the installed Matter client inside HA Core."""

import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import aiohttp
from matter_server.client import MatterClient
from matter_server.client.models.node import ALL_ATTRIBUTES, ALL_CLUSTERS
from matter_server.common.helpers.util import parse_attribute_path
from matter_server.common.models import APICommand, CommandMessage


IDENTITY = {
    "VendorName", "VendorID", "ProductName", "ProductID", "NodeLabel",
    "HardwareVersion", "HardwareVersionString", "SoftwareVersion",
    "SoftwareVersionString", "SerialNumber", "Reachable",
}
ALLOWED = {
    "BasicInformation": IDENTITY,
    "BridgedDeviceBasicInformation": IDENTITY,
    "TemperatureMeasurement": {"MeasuredValue", "MinMeasuredValue", "MaxMeasuredValue", "Tolerance"},
    "RelativeHumidityMeasurement": {"MeasuredValue", "MinMeasuredValue", "MaxMeasuredValue", "Tolerance"},
    "BooleanState": {"StateValue"},
    "OnOff": {"OnOff", "StartUpOnOff", "OnTime", "OffWaitTime"},
    "ElectricalPowerMeasurement": {"ActivePower", "RMSVoltage", "RMSCurrent", "PowerMode", "Accuracy"},
    "ElectricalEnergyMeasurement": {
        "CumulativeEnergyImported", "CumulativeEnergyExported",
        "PeriodicEnergyImported", "PeriodicEnergyExported", "Accuracy",
    },
    "GeneralDiagnostics": {"UpTime", "RebootCount", "BootReason"},
    "PowerSource": {"BatPercentRemaining", "BatVoltage", "BatChargeLevel"},
    "WiFiNetworkDiagnostics": {"Rssi"},
    "OtaSoftwareUpdateRequestor": {"UpdateState", "UpdatePossible", "UpdateStateProgress"},
    "Identify": {"IdentifyTime", "IdentifyType"},
}


async def snapshot(registry_only=False):
    storage = Path("/config/.storage")
    entries = json.loads((storage / "core.config_entries").read_text())["data"]["entries"]
    records = json.loads((storage / "core.entity_registry").read_text())["data"]["entities"]
    if registry_only:
        return {"registry": [{"entity": row["entity_id"], "unique_id": row["unique_id"]}
                             for row in records if row.get("disabled_by") is None and row.get("device_id")]}
    url = next(entry["data"]["url"] for entry in entries if entry["domain"] == "matter")
    registry = []
    for row in records:
        if row.get("platform") != "matter" or row.get("disabled_by") is not None:
            continue
        parts = row["unique_id"].split("-")
        if len(parts) != 7 or not parts[3].isdigit():
            continue
        fabric, native_node, _, endpoint = parts[:4]
        try:
            node_id = int(native_node, 16)
        except ValueError:
            continue
        registry.append(
            {"entity": row["entity_id"], "device": row.get("device_id"), "unique_id": row["unique_id"],
             "fabric": fabric, "node": node_id, "endpoint": int(endpoint)}
        )
    fabrics = {(row["node"], row["fabric"]) for row in registry}
    if len(fabrics) != len({row[0] for row in fabrics}):
        raise ValueError("ambiguous Matter fabric identity")

    async with aiohttp.ClientSession() as session:
        client = MatterClient(url, session)
        await client.connect()
        try:
            await client.connection.send_message(CommandMessage(message_id="iot-read", command=APICommand.GET_NODES))
            response = await client.connection.receive_message_or_raise()
        finally:
            await client.disconnect()

    nodes = []
    dictionary = {}
    for data in response.result:
        node = data["node_id"]
        if node not in dict(fabrics):
            continue
        values = {}
        for path, value in data["attributes"].items():
            _, cluster_id, attribute_id = parse_attribute_path(path)
            cluster = getattr(ALL_CLUSTERS.get(cluster_id), "__name__", "")
            field = getattr(ALL_ATTRIBUTES.get(cluster_id, {}).get(attribute_id), "__name__", "")
            if field in ALLOWED.get(cluster, ()):
                values[path] = value
                dictionary[path] = f"{cluster}.{field}"
        nodes.append({
            "node": node, "fabric": dict(fabrics)[node], "available": data.get("available"),
            "is_bridge": data.get("is_bridge"), "date_commissioned": data.get("date_commissioned"),
            "last_interview": data.get("last_interview"), "matter_version": data.get("matter_version"),
            "endpoint_parents": data.get("endpoint_parents"), "attributes": values,
        })
    if not nodes:
        raise ValueError("no Matter nodes matched the approved identity format")
    return {"captured_at": datetime.now(timezone.utc).isoformat(),
            "registry": registry, "nodes": nodes, "attribute_names": dictionary}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(asyncio.wait_for(snapshot("--registry-only" in sys.argv), timeout=12)), default=str))
