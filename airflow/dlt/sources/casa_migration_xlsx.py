"""Positional OOXML archive values, preserving the existing lexical contract.

Uses only ZIP/XML standard-library readers, with no extraction, formulas,
date/number conversion or external resource resolution. No PIF imports/envelopes.
"""

import io
import json
from pathlib import PurePosixPath
import re
import zipfile
from xml.etree import ElementTree as ET

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
LIMITS = {'xlsx_max_members':1024,'xlsx_max_uncompressed_bytes':67108864,
          'xlsx_max_cells':1000000,'xlsx_max_columns':512,'max_records':200000,
          'max_output_bytes':268435456}


class WorkbookError(ValueError):
    """Fixed archive error codes without cell values or private paths."""


def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)


def xlsx_rows(content, *, sheet_names=None):
    limits = LIMITS
    """Keep row numbers, sheet names, holes and lexical cached cell values.

    Headers are ordinary rows. No date/number/quality conversion, formula
    evaluation, external relationship resolution or ZIP extraction occurs.
    """
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            members = archive.infolist()
            if len(members) > limits["xlsx_max_members"]:
                raise WorkbookError("xlsx_member_limit")
            names = [m.filename for m in members]
            if len(names) != len(set(names)) or any(
                m.flag_bits & 1
                or ".." in PurePosixPath(m.filename).parts
                or m.filename.startswith("/")
                or "\\" in m.filename
                or m.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                for m in members
            ):
                raise WorkbookError("xlsx_container_invalid")
            if sum(m.file_size for m in members) > limits["xlsx_max_uncompressed_bytes"]:
                raise WorkbookError("xlsx_expansion_limit")
            expanded = 0

            def xml(name):
                nonlocal expanded
                with archive.open(name) as stream:
                    data = stream.read(limits["xlsx_max_uncompressed_bytes"] - expanded + 1)
                expanded += len(data)
                if expanded > limits["xlsx_max_uncompressed_bytes"]:
                    raise WorkbookError("xlsx_expansion_limit")
                # OOXML parts are UTF-8. Reject alternative encodings and DTDs
                # before parsing, including UTF-16 declarations with NUL bytes.
                if b"\x00" in data or b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
                    raise WorkbookError("xlsx_xml_unsafe")
                return ET.fromstring(data)

            types = xml("[Content_Types].xml")
            if any("macroEnabled" in x.get("ContentType", "") for x in types):
                raise WorkbookError("xlsx_macros_unsupported")
            workbook = xml("xl/workbook.xml")
            relationships = xml("xl/_rels/workbook.xml.rels")
            paths = {}
            for item in relationships.findall(REL + "Relationship"):
                if item.get("TargetMode") == "External":
                    raise WorkbookError("xlsx_external_relationship")
                target = item.get("Target", "")
                path = target.lstrip("/") if target.startswith("/xl/") else "xl/" + target
                if ".." in PurePosixPath(path).parts or "\\" in path or ":" in path:
                    raise WorkbookError("xlsx_relationship_invalid")
                if item.get("Id") in paths:
                    raise WorkbookError("xlsx_relationship_invalid")
                paths[item.get("Id")] = path
            strings = []
            if "xl/sharedStrings.xml" in names:
                strings = [
                    "".join(t.text or "" for t in item.iter(NS + "t"))
                    for item in xml("xl/sharedStrings.xml").findall(NS + "si")
                ]
            result, cells, seen_sheets, output_bytes = [], 0, set(), 0
            sheets = workbook.find(NS + "sheets")
            if sheets is None:
                raise WorkbookError("xlsx_sheets_missing")
            for sheet in sheets:
                name = sheet.get("name")
                path = paths.get(sheet.get(RID))
                if not name or name in seen_sheets or not path or not path.startswith("xl/worksheets/"):
                    raise WorkbookError("xlsx_sheet_invalid")
                seen_sheets.add(name)
                if sheet_names is not None:
                    sheet_names.append(name)
                previous = 0
                worksheet = xml(path)
                if worksheet.tag != NS + 'worksheet' or worksheet.find(NS + 'sheetData') is None:
                    raise WorkbookError('xlsx_sheet_invalid')
                for row in worksheet.iter(NS + "row"):
                    number = int(row.attrib["r"])
                    if number <= previous:
                        raise WorkbookError("xlsx_row_order_invalid")
                    previous, last = number, 0
                    values: list[str | None] = []
                    for cell in row.findall(NS + "c"):
                        cells += 1
                        if cells > limits["xlsx_max_cells"]:
                            raise WorkbookError("xlsx_cell_limit")
                        match = re.fullmatch(r"([A-Z]+)([1-9][0-9]*)", cell.get("r", ""))
                        if not match or int(match[2]) != number:
                            raise WorkbookError("xlsx_cell_position_invalid")
                        column = 0
                        for char in match[1]:
                            column = column * 26 + ord(char) - 64
                            if column > limits["xlsx_max_columns"]:
                                raise WorkbookError("xlsx_column_limit")
                        if column <= last:
                            raise WorkbookError("xlsx_cell_position_invalid")
                        values.extend([None] * (column - len(values)))
                        kind, value = cell.get("t", "n"), cell.findtext(NS + "v")
                        if kind == "s":
                            if value is None or not value.isdecimal() or int(value) >= len(strings):
                                raise WorkbookError("xlsx_shared_string_invalid")
                            value = strings[int(value)]
                        elif kind == "inlineStr":
                            value = "".join(t.text or "" for t in cell.iter(NS + "t"))
                        elif kind not in ("n", "b", "str", "e", "d"):
                            raise WorkbookError("xlsx_cell_type_unsupported")
                        values[column - 1], last = value, column
                    output = {"sheet_name": name, "row_number": number, "raw_values": values}
                    output_bytes += len(canonical(output).encode())
                    if output_bytes > limits["max_output_bytes"]:
                        raise WorkbookError("original_output_limit")
                    result.append(output)
                    if len(result) > limits["max_records"]:
                        raise WorkbookError("original_row_limit")
            return result
    except WorkbookError:
        raise
    except (zipfile.BadZipFile, KeyError, ValueError, ET.ParseError, OSError, RuntimeError, OverflowError):
        raise WorkbookError("xlsx_container_invalid") from None
