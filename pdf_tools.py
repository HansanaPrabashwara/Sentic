from fastapi import APIRouter, UploadFile, File,Form, HTTPException
from fastapi.responses import StreamingResponse
from pypdf import PdfWriter, PdfReader
import io
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/pdf", tags=["PDF Tools"])


# ── Merge ─────────────────────────────────────────────────────────────────────

@router.post("/merge")
async def merge_pdfs(files: list[UploadFile] = File(...)):
    """
    Accepts 2+ PDF files and returns a single merged PDF.
    Files are merged in the order they are received.
    """
    if len(files) < 2:
        raise HTTPException(status_code=400, detail="Please upload at least 2 PDF files to merge.")

    writer = PdfWriter()
    total_pages = 0

    for upload in files:
        if not upload.filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail=f"'{upload.filename}' is not a PDF file. Only .pdf files are accepted.",
            )
        try:
            content = await upload.read()
            reader = PdfReader(io.BytesIO(content))

            if len(reader.pages) == 0:
                raise HTTPException(
                    status_code=400,
                    detail=f"'{upload.filename}' appears to be empty (0 pages).",
                )

            for page in reader.pages:
                writer.add_page(page)
                total_pages += 1

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error reading {upload.filename}: {e}")
            raise HTTPException(
                status_code=400,
                detail=f"Could not read '{upload.filename}'. Make sure it is a valid, non-encrypted PDF.",
            )

    output_buffer = io.BytesIO()
    writer.write(output_buffer)
    output_buffer.seek(0)

    logger.info(f"Merged {len(files)} PDFs into {total_pages} pages.")

    return StreamingResponse(
        output_buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="merged.pdf"',
            "X-Total-Pages": str(total_pages),
            "X-File-Count": str(len(files)),
        },
    )


# ── PDF Info ──────────────────────────────────────────────────────────────────

@router.post("/info")
async def pdf_info(file: UploadFile = File(...)):
    """
    Returns metadata and page count for a single PDF without storing it.
    Used by the frontend to show page counts in the file list.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf files are accepted.")

    try:
        content = await file.read()
        reader = PdfReader(io.BytesIO(content))
        meta = reader.metadata or {}

        return {
            "filename": file.filename,
            "page_count": len(reader.pages),
            "title": meta.get("/Title", ""),
            "author": meta.get("/Author", ""),
            "file_size_kb": round(len(content) / 1024, 1),
        }
    except Exception as e:
        logger.error(f"Error reading PDF info: {e}")
        raise HTTPException(status_code=400, detail="Could not read the PDF file.")


# ── Remove Pages ──────────────────────────────────────────────────────────────

@router.post("/remove-pages")
async def remove_pages(
    file: UploadFile = File(...),
    pages_to_remove: str = Form(...),
):
    """
    Removes specified pages from a PDF and returns the result.

    pages_to_remove: comma-separated 1-based page numbers, e.g. "1,3,5-7"
    Supports individual pages and ranges (e.g. "2,4-6,9").
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf files are accepted.")

    if not pages_to_remove.strip():
        raise HTTPException(status_code=400, detail="No pages specified for removal.")

    try:
        content = await file.read()
        reader = PdfReader(io.BytesIO(content))
        total = len(reader.pages)

        if total == 0:
            raise HTTPException(status_code=400, detail="The uploaded PDF has no pages.")

        # Parse page numbers (1-based) from the comma/range string
        indices_to_remove = set()
        for token in pages_to_remove.split(","):
            token = token.strip()
            if not token:
                continue
            if "-" in token:
                parts = token.split("-", 1)
                try:
                    start = int(parts[0].strip())
                    end = int(parts[1].strip())
                    if start < 1 or end > total or start > end:
                        raise HTTPException(
                            status_code=400,
                            detail=f"Range {token} is out of bounds (document has {total} pages).",
                        )
                    indices_to_remove.update(range(start, end + 1))
                except ValueError:
                    raise HTTPException(status_code=400, detail=f"Invalid range: '{token}'.")
            else:
                try:
                    p = int(token)
                    if p < 1 or p > total:
                        raise HTTPException(
                            status_code=400,
                            detail=f"Page {p} is out of bounds (document has {total} pages).",
                        )
                    indices_to_remove.add(p)
                except ValueError:
                    raise HTTPException(status_code=400, detail=f"Invalid page number: '{token}'.")

        remaining = [i for i in range(1, total + 1) if i not in indices_to_remove]

        if len(remaining) == 0:
            raise HTTPException(
                status_code=400,
                detail="You cannot remove all pages from the document.",
            )

        writer = PdfWriter()
        for page_num in remaining:
            writer.add_page(reader.pages[page_num - 1])

        output_buffer = io.BytesIO()
        writer.write(output_buffer)
        output_buffer.seek(0)

        safe_name = file.filename.replace(".pdf", "_edited.pdf")
        removed_count = len(indices_to_remove)
        kept_count = len(remaining)

        logger.info(f"Removed {removed_count} pages from '{file.filename}', {kept_count} pages remain.")

        return StreamingResponse(
            output_buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{safe_name}"',
                "X-Pages-Removed": str(removed_count),
                "X-Pages-Remaining": str(kept_count),
            },
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error removing pages: {e}")
        raise HTTPException(status_code=500, detail="Failed to process the PDF.")