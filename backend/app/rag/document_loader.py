
from pathlib import Path
import re

from docx import Document
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl
from docx.text.paragraph import Paragraph
from docx.table import Table


# ==========================================
# PROJECT PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

DOCUMENT_DIR = (
    PROJECT_ROOT / "knowledge_base" / "raw_documents"
)


# ==========================================
# DOCUMENT METADATA
# ==========================================

def extract_document_metadata(
    file_path: Path,
    content: str
) -> dict:
    """
    Extract city and document type dynamically
    from the document title.

    Expected title examples:
        City Overview: Delhi
        Travel Directory: Jaipur
    """

    lines = [
        line.strip().lstrip("#").strip()
        for line in content.splitlines()
        if line.strip()
    ]

    title = lines[0] if lines else file_path.stem

    match = re.match(
        r"^(City Overview|Travel Directory)\s*:\s*(.+)$",
        title,
        re.IGNORECASE
    )

    if match:
        document_type = (
            match.group(1)
            .strip()
            .lower()
            .replace(" ", "_")
        )

        city = match.group(2).strip()

    else:
        # Fallback: attempt to identify the document type
        # and city from its filename.
        filename_match = re.match(
            r"^(City Overview|Travel Directory)[\s_-]+(.+)$",
            file_path.stem.strip(),
            re.IGNORECASE
        )

        if filename_match:
            document_type = (
                filename_match.group(1)
                .strip()
                .lower()
                .replace(" ", "_")
            )
            city = filename_match.group(2).strip()

        else:
            document_type = "general"
            city = None

    return {
        "city": city,
        "document_type": document_type
    }


# ==========================================
# DOCX BLOCK EXTRACTION
# ==========================================

def iter_docx_blocks(document):
    """
    Iterate through paragraphs and tables
    in their original document order.
    """

    for child in document.element.body.iterchildren():

        if isinstance(child, CT_P):
            yield Paragraph(child, document)

        elif isinstance(child, CT_Tbl):
            yield Table(child, document)


def read_docx(file_path: Path) -> str:
    """
    Extract paragraphs and tables from Word
    while preserving their original order.
    """

    document = Document(file_path)

    content = []

    for block in iter_docx_blocks(document):

        # Extract paragraph
        if isinstance(block, Paragraph):

            text = block.text.strip()

            if text:
                content.append(text)

        # Extract table
        elif isinstance(block, Table):

            for row in block.rows:

                values = [
                    cell.text.strip().replace("\n", " ")
                    for cell in row.cells
                ]

                if any(values):
                    content.append(" | ".join(values))

    return "\n\n".join(content)


# ==========================================
# MARKDOWN EXTRACTION
# ==========================================

def read_markdown(file_path: Path) -> str:
    """Read a Markdown document."""

    return file_path.read_text(encoding="utf-8")


# ==========================================
# LOAD DOCUMENTS
# ==========================================

def load_documents():
    """
    Load supported travel documents
    and attach automatically extracted metadata.
    """

    if not DOCUMENT_DIR.exists():
        raise FileNotFoundError(
            f"Knowledge base folder not found: {DOCUMENT_DIR}"
        )

    documents = []

    supported_extensions = {".docx", ".md"}

    for file_path in DOCUMENT_DIR.rglob("*"):

        if not file_path.is_file():
            continue

        if file_path.name.startswith("~$"):
            continue

        extension = file_path.suffix.lower()

        if extension not in supported_extensions:
            continue

        if extension == ".docx":
            text = read_docx(file_path)
        else:
            text = read_markdown(file_path)

        if not text.strip():
            print(f"Skipping empty document: {file_path.name}")
            continue

        metadata = extract_document_metadata(
            file_path=file_path,
            content=text
        )

        document = {
            "document_id": file_path.stem.strip(),
            "file_name": file_path.name,
            "file_path": str(file_path),
            "content": text,
            "file_type": extension,

            # Automatically extracted metadata
            "city": metadata["city"],
            "document_type": metadata["document_type"],

            "metadata": metadata
        }

        documents.append(document)

        print(
            f"Loaded: {file_path.name} "
            f"| City: {metadata['city']} "
            f"| Type: {metadata['document_type']}"
        )

    return documents
