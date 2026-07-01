"""Pytest configuration and fixtures."""

import pytest
from pathlib import Path


@pytest.fixture
def tmp_pdf_file(tmp_path: Path) -> Path:
    """Create a minimal valid PDF file for testing.

    Returns:
        Path to the temporary PDF file.
    """
    pdf_path = tmp_path / "test.pdf"
    # Minimal valid PDF content
    pdf_content = b"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>
endobj
xref
0 4
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
trailer
<< /Root 1 0 R /Size 4 >>
startxref
196
%%EOF"""
    pdf_path.write_bytes(pdf_content)
    return pdf_path


@pytest.fixture
def tmp_text_file(tmp_path: Path) -> Path:
    """Create a text file for testing non-PDF rejection.

    Returns:
        Path to the temporary text file.
    """
    txt_path = tmp_path / "test.txt"
    txt_path.write_text("This is not a PDF file")
    return txt_path


@pytest.fixture
def sample_pdf_content() -> bytes:
    """Get sample PDF content as bytes.

    Returns:
        Minimal valid PDF content.
    """
    return b"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>
endobj
xref
0 4
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
trailer
<< /Root 1 0 R /Size 4 >>
startxref
196
%%EOF"""
