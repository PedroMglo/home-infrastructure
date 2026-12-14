"""Raw lexical XLSX archive parity; no office engine or energy interpretation."""

import io
from pathlib import Path
import sys
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'dlt/sources'))
from casa_migration_xlsx import xlsx_rows, WorkbookError  # noqa: E402


def workbook(*, cells=None, target='worksheets/sheet1.xml', mode='', sheet_xml=None):
    out = io.BytesIO()
    ns = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    rel = 'http://schemas.openxmlformats.org/package/2006/relationships'
    rid = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    cells = cells or '<c r="A2" t="s"><v>0</v></c><c r="C2"><v>0.123456789012345678901234567890</v></c><c r="D2" t="b"><v>0</v></c><c r="E2"><f>1+1</f><v>2</v></c>'
    with zipfile.ZipFile(out, 'w') as archive:
        archive.writestr('[Content_Types].xml', '<Types/>')
        archive.writestr('xl/workbook.xml', f'<workbook xmlns="{ns}" xmlns:r="{rid}"><sheets><sheet name="Synthetic" r:id="r1"/></sheets></workbook>')
        archive.writestr('xl/_rels/workbook.xml.rels', f'<Relationships xmlns="{rel}"><Relationship Id="r1" Target="{target}" {mode}/></Relationships>')
        archive.writestr('xl/sharedStrings.xml', f'<sst xmlns="{ns}"><si><t>Header</t></si></sst>')
        archive.writestr('xl/worksheets/sheet1.xml', sheet_xml or f'<worksheet xmlns="{ns}"><sheetData><row r="2">{cells}</row></sheetData></worksheet>')
    return out.getvalue()


class WorkbookTests(unittest.TestCase):
    def test_positions_holes_zero_cached_formula_and_precision_remain_strings(self):
        rows = xlsx_rows(workbook())
        self.assertEqual(rows, [{'sheet_name': 'Synthetic', 'row_number': 2,
                                'raw_values': ['Header', None, '0.123456789012345678901234567890', '0', '2']}])

    def test_external_relationship_or_traversal_is_rejected(self):
        for kw in ({'target': 'https://example.invalid/private', 'mode': 'TargetMode="External"'},
                   {'target': '../secret.xml'}):
            with self.assertRaises(WorkbookError):
                xlsx_rows(workbook(**kw))

    def test_dtd_and_invalid_row_values_do_not_escape_error_boundary(self):
        for xml in ('<!DOCTYPE x [<!ENTITY x SYSTEM "file:///private">]><x/>',
                    '<worksheet><row r="private-value"/></worksheet>'):
            with self.assertRaises(WorkbookError) as caught:
                xlsx_rows(workbook(sheet_xml=xml))
            self.assertNotIn('private', str(caught.exception))

    def test_out_of_order_cells_fail_instead_of_reordering(self):
        with self.assertRaisesRegex(WorkbookError, 'xlsx_cell_position_invalid'):
            xlsx_rows(workbook(cells='<c r="B2"><v>1</v></c><c r="A2"><v>2</v></c>'))

    def test_column_budget_prevents_huge_sparse_arrays(self):
        with self.assertRaisesRegex(WorkbookError, 'xlsx_column_limit'):
            xlsx_rows(workbook(cells='<c r="ZZZ2"><v>1</v></c>'))
