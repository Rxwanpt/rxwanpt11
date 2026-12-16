import io
import re
import zipfile
from typing import Any, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape as _xml_escape

from app.kpi_csv import KPI_CRITERIA

_INVALID_XML_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _xesc(text: Any) -> str:
    s = _INVALID_XML_RE.sub("", str(text if text is not None else ""))
    return _xml_escape(s, {'"': "&quot;", "'": "&apos;"})


def _col_letter(idx_zero: int) -> str:
    res = ""
    n = idx_zero + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


def _safe_sheet_name(name: str) -> str:
    clean = re.sub(r"[\\/*?:\[\]]+", "_", str(name or "Sheet")).strip()
    return (clean or "Sheet")[:31]


def _num_or_int(val: Any) -> Any:
    try:
        f = float(val)
        return int(f) if f.is_integer() else round(f, 2)
    except (TypeError, ValueError):
        return 0


# Style IDs matching _build_styles_xml()
STYLE_DEFAULT = 0
STYLE_TITLE = 1            # Navy banner, 15pt bold white, centered
STYLE_SUBTITLE = 2         # Light slate bar, 11pt italic slate, left
STYLE_HEADER = 3           # Indigo header, 11.5pt bold white, centered, wrap
STYLE_BRANCH = 4           # Slate-900 branch header, 11.5pt bold white, centered
STYLE_EMP_HEADER = 5       # Soft indigo header, 11.5pt bold dark, centered, wrap
STYLE_GROUP_LEFT = 6       # Soft indigo group row, 11.5pt bold indigo, left
STYLE_GROUP_CENTER = 7     # Soft indigo group row, 11.5pt bold indigo, center
STYLE_DATA_LEFT = 8        # White row, 11.5pt dark, left, wrap
STYLE_DATA_CENTER = 9      # White row, 11.5pt dark, center
STYLE_DATA_BOLD_LEFT = 10  # White row, 11.5pt bold dark, left, wrap
STYLE_ALT_LEFT = 11        # Zebra #F8FAFC, 11.5pt dark, left, wrap
STYLE_ALT_CENTER = 12      # Zebra #F8FAFC, 11.5pt dark, center
STYLE_ALT_BOLD_LEFT = 13   # Zebra #F8FAFC, 11.5pt bold dark, left, wrap
STYLE_TOTAL_LEFT = 14      # Total row #EEF2FF, 12pt bold dark, left
STYLE_TOTAL_CENTER = 15    # Total row #EEF2FF, 12pt bold indigo, center
STYLE_GRADE_A = 16         # Green badge cell
STYLE_GRADE_B = 17         # Blue/Indigo badge cell
STYLE_GRADE_C = 18         # Amber badge cell
STYLE_GRADE_D = 19         # Red badge cell
STYLE_UNRANKED = 20        # Muted italic center
STYLE_MUTED_LEFT = 21      # 11pt slate secondary, left, wrap
STYLE_SIGN = 22            # 12pt bold centered, no border
STYLE_BR_INDIGO = 23       # Soft Indigo pastel branch header
STYLE_BR_EMERALD = 24      # Soft Emerald pastel branch header
STYLE_BR_AMBER = 25        # Soft Amber pastel branch header
STYLE_BR_SKY = 26          # Soft Sky pastel branch header
STYLE_BR_ROSE = 27         # Soft Rose pastel branch header
_BRANCH_STYLES = (STYLE_BR_INDIGO, STYLE_BR_EMERALD, STYLE_BR_AMBER, STYLE_BR_SKY, STYLE_BR_ROSE)


def _grade_style(grade: str, unranked: bool = False) -> int:
    if unranked:
        return STYLE_UNRANKED
    g = str(grade or "").strip().upper()
    if g == "A":
        return STYLE_GRADE_A
    if g == "B":
        return STYLE_GRADE_B
    if g == "C":
        return STYLE_GRADE_C
    return STYLE_GRADE_D


def _build_styles_xml() -> str:
    # Font definitions (OOXML requires <b/>/<i/> before <sz>, <color>, <name>)
    fonts = [
        # 0: Default 12pt Arial dark
        '<font><sz val="12"/><color rgb="FF0F172A"/><name val="Arial"/></font>',
        # 1: Title 15pt Bold White
        '<font><b/><sz val="15"/><color rgb="FFFFFFFF"/><name val="Arial"/></font>',
        # 2: Subtitle 11pt Italic Slate
        '<font><i/><sz val="11"/><color rgb="FF475569"/><name val="Arial"/></font>',
        # 3: Header 12pt Bold White
        '<font><b/><sz val="12"/><color rgb="FFFFFFFF"/><name val="Arial"/></font>',
        # 4: Bold Dark 12pt
        '<font><b/><sz val="12"/><color rgb="FF0F172A"/><name val="Arial"/></font>',
        # 5: Bold Indigo 12pt
        '<font><b/><sz val="12"/><color rgb="FF312E81"/><name val="Arial"/></font>',
        # 6: Total Bold Dark 12pt
        '<font><b/><sz val="12"/><color rgb="FF0F172A"/><name val="Arial"/></font>',
        # 7: Total Bold Indigo 12pt
        '<font><b/><sz val="12"/><color rgb="FF3730A3"/><name val="Arial"/></font>',
        # 8: Grade A Bold Green 12pt
        '<font><b/><sz val="12"/><color rgb="FF166534"/><name val="Arial"/></font>',
        # 9: Grade B Bold Indigo 12pt
        '<font><b/><sz val="12"/><color rgb="FF3730A3"/><name val="Arial"/></font>',
        # 10: Grade C Bold Amber 12pt
        '<font><b/><sz val="12"/><color rgb="FF92400E"/><name val="Arial"/></font>',
        # 11: Grade D Bold Red 12pt
        '<font><b/><sz val="12"/><color rgb="FF991B1B"/><name val="Arial"/></font>',
        # 12: Muted Italic 11pt
        '<font><i/><sz val="11"/><color rgb="FF64748B"/><name val="Arial"/></font>',
        # 13: Secondary Slate 11pt
        '<font><sz val="11"/><color rgb="FF475569"/><name val="Arial"/></font>',
    ]

    # Fills (0=none, 1=gray125 are mandatory in OOXML!)
    fills = [
        '<fill><patternFill patternType="none"/></fill>',
        '<fill><patternFill patternType="gray125"/></fill>',
        # 2: Navy #1E293B
        '<fill><patternFill patternType="solid"><fgColor rgb="FF1E293B"/><bgColor indexed="64"/></patternFill></fill>',
        # 3: Indigo #4338CA
        '<fill><patternFill patternType="solid"><fgColor rgb="FF4338CA"/><bgColor indexed="64"/></patternFill></fill>',
        # 4: Soft Indigo #EEF2FF
        '<fill><patternFill patternType="solid"><fgColor rgb="FFEEF2FF"/><bgColor indexed="64"/></patternFill></fill>',
        # 5: Subtle Slate #F8FAFC (Zebra)
        '<fill><patternFill patternType="solid"><fgColor rgb="FFF8FAFC"/><bgColor indexed="64"/></patternFill></fill>',
        # 6: White #FFFFFF
        '<fill><patternFill patternType="solid"><fgColor rgb="FFFFFFFF"/><bgColor indexed="64"/></patternFill></fill>',
        # 7: Subtitle #F1F5F9
        '<fill><patternFill patternType="solid"><fgColor rgb="FFF1F5F9"/><bgColor indexed="64"/></patternFill></fill>',
        # 8: Soft Green #DCFCE7 (Grade A)
        '<fill><patternFill patternType="solid"><fgColor rgb="FFDCFCE7"/><bgColor indexed="64"/></patternFill></fill>',
        # 9: Soft Blue #E0E7FF (Grade B)
        '<fill><patternFill patternType="solid"><fgColor rgb="FFE0E7FF"/><bgColor indexed="64"/></patternFill></fill>',
        # 10: Soft Amber #FEF3C7 (Grade C)
        '<fill><patternFill patternType="solid"><fgColor rgb="FFFEF3C7"/><bgColor indexed="64"/></patternFill></fill>',
        # 11: Soft Red #FEE2E2 (Grade D)
        '<fill><patternFill patternType="solid"><fgColor rgb="FFFEE2E2"/><bgColor indexed="64"/></patternFill></fill>',
        # 12: Emp Header #E2E8F0
        '<fill><patternFill patternType="solid"><fgColor rgb="FFE2E8F0"/><bgColor indexed="64"/></patternFill></fill>',
        # 13: Soft Emerald #ECFDF5
        '<fill><patternFill patternType="solid"><fgColor rgb="FFECFDF5"/><bgColor indexed="64"/></patternFill></fill>',
        # 14: Soft Amber #FFFBEB
        '<fill><patternFill patternType="solid"><fgColor rgb="FFFFFBEB"/><bgColor indexed="64"/></patternFill></fill>',
        # 15: Soft Sky #F0F9FF
        '<fill><patternFill patternType="solid"><fgColor rgb="FFF0F9FF"/><bgColor indexed="64"/></patternFill></fill>',
        # 16: Soft Rose #FFF1F2
        '<fill><patternFill patternType="solid"><fgColor rgb="FFFFF1F2"/><bgColor indexed="64"/></patternFill></fill>',
    ]

    # Borders (0=none is mandatory)
    thin = 'style="thin"><color rgb="FFCBD5E1"/>'
    med_hdr = 'style="medium"><color rgb="FF312E81"/>'
    borders = [
        # 0: none
        '<border><left/><right/><top/><bottom/><diagonal/></border>',
        # 1: thin box
        f'<border><left {thin}</left><right {thin}</right><top {thin}</top><bottom {thin}</bottom><diagonal/></border>',
        # 2: header box with medium bottom
        f'<border><left {thin}</left><right {thin}</right><top {thin}</top><bottom {med_hdr}</bottom><diagonal/></border>',
    ]

    def _xf(font_id: int, fill_id: int, border_id: int, h_align: str = "left", wrap: bool = True) -> str:
        wrap_attr = ' wrapText="1"' if wrap else ""
        return (
            f'<xf numFmtId="0" fontId="{font_id}" fillId="{fill_id}" borderId="{border_id}" xfId="0" '
            f'applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
            f'<alignment horizontal="{h_align}" vertical="center"{wrap_attr}/>'
            f'</xf>'
        )

    cell_xfs = [
        _xf(0, 0, 0, "left", True),     # 0 STYLE_DEFAULT
        _xf(1, 2, 0, "center", True),   # 1 STYLE_TITLE
        _xf(2, 7, 1, "left", True),     # 2 STYLE_SUBTITLE
        _xf(3, 3, 2, "center", True),   # 3 STYLE_HEADER
        _xf(3, 2, 1, "center", True),   # 4 STYLE_BRANCH
        _xf(4, 12, 2, "center", True),  # 5 STYLE_EMP_HEADER
        _xf(5, 4, 1, "left", True),     # 6 STYLE_GROUP_LEFT
        _xf(5, 4, 1, "center", True),   # 7 STYLE_GROUP_CENTER
        _xf(0, 6, 1, "left", True),     # 8 STYLE_DATA_LEFT
        _xf(0, 6, 1, "center", False),  # 9 STYLE_DATA_CENTER
        _xf(4, 6, 1, "left", True),     # 10 STYLE_DATA_BOLD_LEFT
        _xf(0, 5, 1, "left", True),     # 11 STYLE_ALT_LEFT
        _xf(0, 5, 1, "center", False),  # 12 STYLE_ALT_CENTER
        _xf(4, 5, 1, "left", True),     # 13 STYLE_ALT_BOLD_LEFT
        _xf(6, 4, 2, "left", True),     # 14 STYLE_TOTAL_LEFT
        _xf(7, 4, 2, "center", False),  # 15 STYLE_TOTAL_CENTER
        _xf(8, 8, 1, "center", False),  # 16 STYLE_GRADE_A
        _xf(9, 9, 1, "center", False),  # 17 STYLE_GRADE_B
        _xf(10, 10, 1, "center", False),  # 18 STYLE_GRADE_C
        _xf(11, 11, 1, "center", False),  # 19 STYLE_GRADE_D
        _xf(12, 5, 1, "center", True),  # 20 STYLE_UNRANKED
        _xf(13, 6, 1, "left", True),    # 21 STYLE_MUTED_LEFT
        _xf(4, 0, 0, "center", True),   # 22 STYLE_SIGN
        _xf(5, 4, 1, "center", True),   # 23 STYLE_BR_INDIGO (#EEF2FF + #312E81)
        _xf(8, 13, 1, "center", True),  # 24 STYLE_BR_EMERALD (#ECFDF5 + #166534)
        _xf(10, 14, 1, "center", True), # 25 STYLE_BR_AMBER (#FFFBEB + #92400E)
        _xf(9, 15, 1, "center", True),  # 26 STYLE_BR_SKY (#F0F9FF + #3730A3)
        _xf(11, 16, 1, "center", True), # 27 STYLE_BR_ROSE (#FFF1F2 + #991B1B)
    ]

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<fonts count="{len(fonts)}">{"".join(fonts)}</fonts>'
        f'<fills count="{len(fills)}">{"".join(fills)}</fills>'
        f'<borders count="{len(borders)}">{"".join(borders)}</borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        f'<cellXfs count="{len(cell_xfs)}">{"".join(cell_xfs)}</cellXfs>'
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
        '</styleSheet>'
    )


class _XlsxSheetBuilder:
    def __init__(self, name: str, col_widths: List[float], freeze_row: int = 0, freeze_col: int = 0):
        self.name = _safe_sheet_name(name)
        self.col_widths = col_widths
        self.freeze_row = freeze_row
        self.freeze_col = freeze_col
        self.rows: List[Tuple[float, List[Tuple[Any, int, Optional[str]]]]] = []
        self.merges: List[str] = []

    def add_row(self, cells: List[Tuple[Any, int, Optional[str]]], height: float = 26.0) -> int:
        """Append a row of (value, style_id, optional_formula). Returns 1-based row number."""
        self.rows.append((height, cells))
        return len(self.rows)

    def add_merge(self, r1: int, c1_zero: int, r2: int, c2_zero: int) -> None:
        if r1 == r2 and c1_zero == c2_zero:
            return
        self.merges.append(f"{_col_letter(c1_zero)}{r1}:{_col_letter(c2_zero)}{r2}")


def _build_workbook_bytes(sheets: List[_XlsxSheetBuilder]) -> bytes:
    shared_strings: List[str] = []
    ss_map: Dict[str, int] = {}

    def _intern(s: str) -> int:
        if s not in ss_map:
            ss_map[s] = len(shared_strings)
            shared_strings.append(s)
        return ss_map[s]

    sheet_xmls: List[str] = []
    for s_idx, sb in enumerate(sheets):
        max_cols = max([len(sb.col_widths)] + [len(r[1]) for r in sb.rows] + [1])
        max_rows = max(len(sb.rows), 1)
        dim_ref = f"A1:{_col_letter(max_cols - 1)}{max_rows}"

        parts = [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
            '<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>',
            f'<dimension ref="{dim_ref}"/>',
            '<sheetViews>',
            f'<sheetView tabSelected="{"1" if s_idx == 0 else "0"}" workbookViewId="0">',
        ]
        if sb.freeze_row > 0 or sb.freeze_col > 0:
            tl = f"{_col_letter(sb.freeze_col)}{sb.freeze_row + 1}"
            x_attr = f' xSplit="{sb.freeze_col}"' if sb.freeze_col > 0 else ""
            y_attr = f' ySplit="{sb.freeze_row}"' if sb.freeze_row > 0 else ""
            active_pane = "bottomRight" if (sb.freeze_row > 0 and sb.freeze_col > 0) else ("bottomLeft" if sb.freeze_row > 0 else "topRight")
            parts.append(f'<pane{x_attr}{y_attr} topLeftCell="{tl}" activePane="{active_pane}" state="frozen"/>')
        parts.append('</sheetView></sheetViews>')
        parts.append('<sheetFormatPr defaultRowHeight="24"/>')

        if sb.col_widths:
            parts.append('<cols>')
            for ci, w in enumerate(sb.col_widths, start=1):
                parts.append(f'<col min="{ci}" max="{ci}" width="{w:.1f}" customWidth="1"/>')
            parts.append('</cols>')

        parts.append('<sheetData>')
        for r_idx, (height, cells) in enumerate(sb.rows, start=1):
            parts.append(f'<row r="{r_idx}" ht="{height:.1f}" customHeight="1">')
            for c_idx, cell in enumerate(cells):
                val, style_id, formula = cell
                ref = f"{_col_letter(c_idx)}{r_idx}"
                if formula:
                    num_val = _num_or_int(val)
                    parts.append(f'<c r="{ref}" s="{style_id}"><f>{_xesc(formula)}</f><v>{num_val}</v></c>')
                elif val is None or val == "":
                    parts.append(f'<c r="{ref}" s="{style_id}"/>')
                elif isinstance(val, (int, float)) and not isinstance(val, bool):
                    parts.append(f'<c r="{ref}" s="{style_id}"><v>{val}</v></c>')
                else:
                    si = _intern(str(val))
                    parts.append(f'<c r="{ref}" s="{style_id}" t="s"><v>{si}</v></c>')
            parts.append('</row>')
        parts.append('</sheetData>')

        if sb.merges:
            parts.append(f'<mergeCells count="{len(sb.merges)}">')
            for mref in sb.merges:
                parts.append(f'<mergeCell ref="{mref}"/>')
            parts.append('</mergeCells>')

        parts.append('<pageMargins left="0.4" right="0.4" top="0.5" bottom="0.5" header="0.2" footer="0.2"/>')
        parts.append('<pageSetup orientation="landscape" fitToWidth="1" fitToHeight="0"/>')
        parts.append('</worksheet>')
        sheet_xmls.append("".join(parts))

    ss_items = []
    for s in shared_strings:
        clean_s = _INVALID_XML_RE.sub("", s)
        preserve = ' xml:space="preserve"' if (clean_s != clean_s.strip() or "\n" in clean_s) else ""
        ss_items.append(f'<si><t{preserve}>{_xesc(clean_s)}</t></si>')
    ss_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="{len(shared_strings)}" uniqueCount="{len(shared_strings)}">'
        + "".join(ss_items)
        + '</sst>'
    )

    wb_sheets_xml = "".join(
        f'<sheet name="{_xesc(sb.name)}" sheetId="{i}" r:id="rId{i}"/>'
        for i, sb in enumerate(sheets, start=1)
    )
    wb_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets>{wb_sheets_xml}</sheets></workbook>'
    )

    rel_entries = [
        f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
        for i in range(1, len(sheets) + 1)
    ]
    rel_entries.append(
        f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    )
    rel_entries.append(
        f'<Relationship Id="rId{len(sheets) + 2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/>'
    )
    wb_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(rel_entries)
        + '</Relationships>'
    )

    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )

    ct_overrides = [
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
        '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>',
    ] + [
        f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        for i in range(1, len(sheets) + 1)
    ]
    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        + "".join(ct_overrides)
        + '</Types>'
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", ct_xml)
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("xl/workbook.xml", wb_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml)
        zf.writestr("xl/styles.xml", _build_styles_xml())
        zf.writestr("xl/sharedStrings.xml", ss_xml)
        for i, sxml in enumerate(sheet_xmls, start=1):
            zf.writestr(f"xl/worksheets/sheet{i}.xml", sxml)
    return buf.getvalue()


def _build_flat_sheet(month: str, records: List[Dict[str, Any]], company_name: str, is_template: bool = False) -> _XlsxSheetBuilder:
    y, m = month.split("-")
    headers = [
        "STT",
        "Họ và tên",
        "Phòng ban / Chi nhánh",
        "Tháng",
        "1. Doanh số\n(Tối đa 30)",
        "2. Chăm sóc KH\n(Tối đa 5)",
        "3. Khai thác TT\n(Tối đa 10)",
        "4. Báo cáo KH nóng\n(Tối đa 5)",
        "5. BC MKT ngày\n(Tối đa 10)",
        "6. MKT hệ thống\n(Tối đa 10)",
        "7. Giao xe\n(Tối đa 10)",
        "8. Đi muộn\n(Tối đa 10)",
        "9. Nghỉ phép\n(Tối đa 5)",
        "10. Tập thể\n(Tối đa 5)",
        "Tổng điểm\n(100)",
        "Xếp loại",
        "Nhận xét",
    ]
    widths = [7, 26, 22, 13, 14, 14, 14, 14, 14, 14, 13, 13, 13, 13, 14, 12, 28]
    sheet_label = f"Danh_Sach_KPI_{month}" if not is_template else f"Mau_KPI_{month}"
    sb = _XlsxSheetBuilder(sheet_label, widths, freeze_row=3, freeze_col=2)

    title = f"BẢNG ĐÁNH GIÁ KPI THÁNG {int(m)}/{y}" + (f" — {company_name.upper()}" if company_name else "")
    sb.add_row([(title, STYLE_TITLE, None)] + [("", STYLE_TITLE, None)] * (len(headers) - 1), height=36)
    sb.add_merge(1, 0, 1, len(headers) - 1)

    note = (
        f"Kỳ đánh giá: Tháng {int(m)}/{y}  •  A (>=85)  |  B (>=75)  |  C (>=60)  |  D (<60)"
        if is_template
        else f"Tổng số nhân sự: {len(records)}  •  A (>=85)  |  B (>=75)  |  C (>=60)  |  D (<60)"
    )
    sb.add_row([(note, STYLE_SUBTITLE, None)] + [("", STYLE_SUBTITLE, None)] * (len(headers) - 1), height=24)
    sb.add_merge(2, 0, 2, len(headers) - 1)

    sb.add_row([(h, STYLE_HEADER, None) for h in headers], height=38)

    criteria_keys = [c["key"] for c in KPI_CRITERIA]
    for idx, rec in enumerate(records, start=1):
        alt = (idx % 2 == 0)
        st_left = STYLE_ALT_LEFT if alt else STYLE_DATA_LEFT
        st_bold = STYLE_ALT_BOLD_LEFT if alt else STYLE_DATA_BOLD_LEFT
        st_ctr = STYLE_ALT_CENTER if alt else STYLE_DATA_CENTER
        unranked = bool(rec.get("unranked"))
        row_num = len(sb.rows) + 1

        row_cells: List[Tuple[Any, int, Optional[str]]] = [
            (idx, st_ctr, None),
            (rec.get("employee_name") or "", st_bold, None),
            (rec.get("department") or "Phòng Kinh doanh", st_left, None),
            (rec.get("month") or month, st_ctr, None),
        ]
        for k in criteria_keys:
            if unranked:
                row_cells.append(("Chưa XL", STYLE_UNRANKED, None))
            else:
                row_cells.append((_num_or_int(rec.get(k, 0)), st_ctr, None))

        total_val = 0 if unranked else _num_or_int(rec.get("total_score", 0))
        if unranked:
            row_cells.append((0, STYLE_UNRANKED, None))
        else:
            row_cells.append((total_val, STYLE_TOTAL_CENTER, f"SUM(E{row_num}:N{row_num})"))

        grade_str = "Chưa XL" if unranked else str(rec.get("grade") or "D")
        row_cells.append((grade_str, _grade_style(grade_str, unranked), None))
        row_cells.append((rec.get("comment") or "", st_left, None))
        sb.add_row(row_cells, height=28)

    return sb


def _build_matrix_sheet(month: str, records: List[Dict[str, Any]], company_name: str) -> _XlsxSheetBuilder:
    y, m = month.split("-")
    branch_order = ["CN Mê Linh", "CN Thanh Trì", "CN Chương Mỹ", "CN Nam Định", "BP Hotline"]
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for rec in records:
        dept = rec.get("department") or "Phòng Kinh doanh"
        grouped.setdefault(dept, []).append(rec)

    ordered: List[Dict[str, Any]] = []
    for b in branch_order:
        if b in grouped:
            ordered.extend(grouped.pop(b))
    for b in sorted(grouped.keys()):
        ordered.extend(grouped[b])

    widths = [38, 36, 20, 12] + [18] * len(ordered)
    sb = _XlsxSheetBuilder(f"Bang_Ma_Tran_{month}", widths, freeze_row=3, freeze_col=4)
    total_cols = 4 + len(ordered)

    title = f"BẢNG XẾP HẠNG KPI THÁNG {int(m)}/{y}" + (f" - {company_name.upper()}" if company_name else "")
    sb.add_row([(title, STYLE_TITLE, None)] + [("", STYLE_TITLE, None)] * (total_cols - 1), height=36)
    sb.add_merge(1, 0, 1, total_cols - 1)

    # Row 2: Branch headers merged per department with distinct colors
    branch_cells: List[Tuple[Any, int, Optional[str]]] = [("", STYLE_SUBTITLE, None)] * 4
    dept_spans: List[Tuple[int, int]] = []
    cur_dept = None
    span_start = 4
    branch_idx = -1
    for i, emp in enumerate(ordered):
        d = emp.get("department") or "Phòng Kinh doanh"
        col_i = 4 + i
        if d != cur_dept:
            if cur_dept is not None:
                dept_spans.append((span_start, col_i - 1))
            cur_dept = d
            span_start = col_i
            branch_idx += 1
            b_style = _BRANCH_STYLES[branch_idx % len(_BRANCH_STYLES)]
            branch_cells.append((d, b_style, None))
        else:
            b_style = _BRANCH_STYLES[branch_idx % len(_BRANCH_STYLES)]
            branch_cells.append(("", b_style, None))
    if cur_dept is not None:
        dept_spans.append((span_start, 4 + len(ordered) - 1))
    sb.add_row(branch_cells, height=28)
    for s_c, e_c in dept_spans:
        sb.add_merge(2, s_c, 2, e_c)

    # Row 3: Column headers + employee names
    hdr_cells: List[Tuple[Any, int, Optional[str]]] = [
        ("Tiêu chí đánh giá", STYLE_HEADER, None),
        ("Cách thức đánh giá", STYLE_HEADER, None),
        ("Bộ phận Đánh giá", STYLE_HEADER, None),
        ("Điểm tối đa", STYLE_HEADER, None),
    ] + [(e.get("employee_name") or "", STYLE_EMP_HEADER, None) for e in ordered]
    sb.add_row(hdr_cells, height=34)

    def _val_cell(e: Dict[str, Any], key: str, st_ctr: int) -> Tuple[Any, int, Optional[str]]:
        if e.get("unranked"):
            return ("Chưa xếp loại", STYLE_UNRANKED, None)
        return (_num_or_int(e.get(key, 0)), st_ctr, None)

    group_rows: List[int] = []

    def _add_group(group_title: str, group_max: int, score_key: str, crit_slice: List[Dict[str, Any]]):
        grp_r = len(sb.rows) + 1
        group_rows.append(grp_r)
        first_c_r = grp_r + 1
        last_c_r = grp_r + len(crit_slice)
        g_cells: List[Tuple[Any, int, Optional[str]]] = [
            (group_title, STYLE_GROUP_LEFT, None),
            ("", STYLE_GROUP_LEFT, None),
            ("", STYLE_GROUP_LEFT, None),
            (group_max, STYLE_GROUP_CENTER, None),
        ]
        for idx_e, emp in enumerate(ordered):
            col_l = _col_letter(4 + idx_e)
            if emp.get("unranked"):
                g_cells.append((0, STYLE_GROUP_CENTER, None))
            else:
                g_cells.append((_num_or_int(emp.get(score_key, 0)), STYLE_GROUP_CENTER, f"SUM({col_l}{first_c_r}:{col_l}{last_c_r})"))
        sb.add_row(g_cells, height=28)

        for ci, c in enumerate(crit_slice):
            alt = (ci % 2 == 1)
            st_l = STYLE_ALT_LEFT if alt else STYLE_DATA_LEFT
            st_m = STYLE_ALT_LEFT if alt else STYLE_MUTED_LEFT
            st_c = STYLE_ALT_CENTER if alt else STYLE_DATA_CENTER
            row_cells: List[Tuple[Any, int, Optional[str]]] = [
                (c["name"], st_l, None),
                (c["method"], st_m, None),
                (c["evaluator"], st_c, None),
                (c["max_score"], st_c, None),
            ] + [_val_cell(e, c["key"], st_c) for e in ordered]
            sb.add_row(row_cells, height=40)

    _add_group("ĐÁNH GIÁ VỀ CHUYÊN MÔN KINH DOANH", 50, "business_score", KPI_CRITERIA[0:4])
    _add_group("ĐÁNH GIÁ VỀ TUÂN THỦ CHÍNH SÁCH MKT", 30, "mkt_score", KPI_CRITERIA[4:7])
    _add_group("ĐÁNH GIÁ VỀ THỰC HIỆN NỀ NẾP QUY ĐỊNH CỦA CÔNG TY", 20, "discipline_score", KPI_CRITERIA[7:10])

    # Tổng điểm row
    tot_cells: List[Tuple[Any, int, Optional[str]]] = [
        ("Tổng điểm", STYLE_TOTAL_LEFT, None),
        ("", STYLE_TOTAL_LEFT, None),
        ("", STYLE_TOTAL_LEFT, None),
        (100, STYLE_TOTAL_CENTER, None),
    ]
    for idx_e, emp in enumerate(ordered):
        col_l = _col_letter(4 + idx_e)
        if emp.get("unranked"):
            tot_cells.append((0, STYLE_UNRANKED, None))
        else:
            f_sum = "+".join(f"{col_l}{r}" for r in group_rows)
            tot_cells.append((_num_or_int(emp.get("total_score", 0)), STYLE_TOTAL_CENTER, f_sum))
    sb.add_row(tot_cells, height=30)

    # Phân loại row
    grade_cells: List[Tuple[Any, int, Optional[str]]] = [
        ("Phân loại", STYLE_DATA_BOLD_LEFT, None),
        ("", STYLE_DATA_LEFT, None),
        ("", STYLE_DATA_LEFT, None),
        ("A - D", STYLE_DATA_CENTER, None),
    ] + [
        (
            "Chưa XL" if e.get("unranked") else str(e.get("grade") or "D"),
            _grade_style(str(e.get("grade") or "D"), bool(e.get("unranked"))),
            None,
        )
        for e in ordered
    ]
    sb.add_row(grade_cells, height=28)

    # Nhận xét row
    cmt_cells: List[Tuple[Any, int, Optional[str]]] = [
        ("Nhận xét", STYLE_DATA_BOLD_LEFT, None),
        ("", STYLE_DATA_LEFT, None),
        ("", STYLE_DATA_LEFT, None),
        ("", STYLE_DATA_CENTER, None),
    ] + [(e.get("comment") or "", STYLE_DATA_LEFT, None) for e in ordered]
    sb.add_row(cmt_cells, height=30)

    return sb


def build_kpi_template_xlsx(
    month: str,
    sample_records: List[Dict[str, Any]],
    company_name: str = "",
    mode: str = "flat",
) -> bytes:
    """Build a cleanly formatted, print-ready Excel (.xlsx) KPI template."""
    if mode == "matrix":
        sheet = _build_matrix_sheet(month, sample_records, company_name=company_name)
    else:
        sheet = _build_flat_sheet(month, sample_records, company_name=company_name, is_template=True)
    return _build_workbook_bytes([sheet])


def build_kpi_export_xlsx(
    month: str,
    records: List[Dict[str, Any]],
    company_name: str = "",
) -> bytes:
    """Build a formatted 2-sheet Excel (.xlsx) KPI report (Flat List + Matrix)."""
    flat_sheet = _build_flat_sheet(month, records, company_name=company_name, is_template=False)
    matrix_sheet = _build_matrix_sheet(month, records, company_name=company_name)
    return _build_workbook_bytes([flat_sheet, matrix_sheet])
