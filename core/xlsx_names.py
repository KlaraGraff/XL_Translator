"""Spreadsheet XML namespaces and relationship types.

Kept apart from ``core.xlsx_patcher`` so that code which only needs these names
(``core.file_scanner``) does not load the spreadsheet writer and openpyxl when
the engine starts (work package 1.9).
"""

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
NS_CONTENT_TYPES = "http://schemas.openxmlformats.org/package/2006/content-types"
NS_XDR = "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

REL_TYPE_OFFICE_DOCUMENT = f"{NS_REL}/officeDocument"
REL_TYPE_WORKSHEET = f"{NS_REL}/worksheet"
REL_TYPE_DRAWING = f"{NS_REL}/drawing"
REL_TYPE_VML_DRAWING = f"{NS_REL}/vmlDrawing"
REL_TYPE_COMMENTS = f"{NS_REL}/comments"
REL_TYPE_TABLE = f"{NS_REL}/table"
REL_TYPE_CALC_CHAIN = f"{NS_REL}/calcChain"
REL_TYPE_THREADED_COMMENT = (
    "http://schemas.microsoft.com/office/2017/10/relationships/threadedComment"
)
