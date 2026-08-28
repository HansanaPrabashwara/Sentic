from fastapi import APIRouter, Request, Response, UploadFile, File,Form, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse, FileResponse
from fastapi.templating import Jinja2Templates
from pypdf import PdfWriter, PdfReader
import io
import logging
import os
from pdf2docx import Converter
import tempfile
import fitz
from pptx import Presentation

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/pdf", tags=["PDF Tools"])

templates = Jinja2Templates(directory="templates")


ROUTER_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(ROUTER_DIR)


@router.get("/merge-pdf", response_class=HTMLResponse)
async def serve_merge(request: Request):
    return templates.TemplateResponse(request=request, name="pdf/merge.html")

@router.get("/remove-pages", response_class=HTMLResponse)
async def serve_remove_pages(request: Request):
    return templates.TemplateResponse(request=request, name="pdf/remove-pages.html")

@router.get("/pdf-edit", response_class=HTMLResponse)
async def serve_pdf_edit(request: Request):
    return templates.TemplateResponse(request=request, name="pdf/pdf-edit.html")

@router.get("/pdf-rotate", response_class=HTMLResponse)
async def serve_pdf_rotate(request: Request):
    return templates.TemplateResponse(request=request, name="pdf/pdf-rotate.html")

@router.get("/pdf-encrypt", response_class=HTMLResponse)
async def serve_pdf_encrypt(request: Request):
    return templates.TemplateResponse(request=request, name="pdf/encrypt.html")

@router.get("/pdf-unlock", response_class=HTMLResponse)
async def serve_pdf_unlock(request: Request):
    return templates.TemplateResponse(request=request, name="pdf/unlock.html")

@router.get("/pdf-to-word", response_class=HTMLResponse)
async def serve_pdf_to_word(request: Request):
    return templates.TemplateResponse(request=request, name="pdf/pdf-to-word.html")

@router.get("/pdf-compress", response_class=HTMLResponse)
async def serve_pdf_compress(request: Request):
    return templates.TemplateResponse(request=request, name="pdf/pdf-compress.html")

@router.get("/pdf-to-ppt", response_class=HTMLResponse)
async def serve_pdf_to_ppt(request: Request):
    return templates.TemplateResponse(request=request, name="pdf/pdf-to-ppt.html")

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


# Assuming you have a router initialized, e.g., router = APIRouter(prefix="/pdf")

@router.post("/encrypt")
async def encrypt_pdf(file: UploadFile = File(...), password: str = Form(...)):
    # 1. Validate file type
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf files are accepted.")

    try:
        # 2. Read the uploaded file into RAM
        file_bytes = await file.read()
        input_stream = io.BytesIO(file_bytes)

        # 3. Initialize PyPDF Reader and Writer
        reader = PdfReader(input_stream)
        writer = PdfWriter()

        # 4. Copy all pages from the original PDF to the new writer object
        for page in reader.pages:
            writer.add_page(page)

        # 5. Apply banking-grade AES-256 encryption
        writer.encrypt(user_password=password, algorithm="AES-256")

        # 6. Save the encrypted file to a new memory buffer
        output_stream = io.BytesIO()
        writer.write(output_stream)
        encrypted_bytes = output_stream.getvalue()

        # 7. Close the streams (optional but good practice)
        input_stream.close()
        output_stream.close()

        # 8. Return the encrypted bytes directly to the browser
        # We prefix the original filename with "protected_"
        safe_filename = file.filename.replace('"', '') # Prevent header injection
        return Response(
            content=encrypted_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="protected_{safe_filename}"'
            }
        )

    except Exception as e:
        print(f"Encryption error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process and encrypt the PDF.")
    

@router.post("/unlock")
async def unlock_pdf(
    file: UploadFile = File(...), 
    password: str = Form(default="")  # 1. Default to blank so it's optional
):
    if file.filename is not None and not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf files are accepted.")

    try:
        file_bytes = await file.read()
        input_stream = io.BytesIO(file_bytes)
        reader = PdfReader(input_stream)

        # 2. Check if the PDF has any locks applied at all
        if reader.is_encrypted:
            
            # First attempt: Try the password the user typed in
            success = reader.decrypt(password)
            
            # Second attempt: If that failed (or if they didn't type one), 
            # try the blank password bypass for Owner/Permissions locks
            if not success and password != "":
                success = reader.decrypt("")
                
            # Third attempt: If the user didn't provide a password, 
            # and the blank bypass failed, they MUST provide one.
            if not success and password == "":
                 success = reader.decrypt("") # This will fail, but we catch it below
                 
            # Final Check: If it still won't open, it's a hard lock.
            if not success:
                raise HTTPException(
                    status_code=401, 
                    detail="Incorrect password. This document is fully locked."
                )

        # 3. Initialize Writer and copy the unlocked pages
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)

        # 4. Save the completely unencrypted file to a new memory buffer
        output_stream = io.BytesIO()
        writer.write(output_stream)
        unlocked_bytes = output_stream.getvalue()

        input_stream.close()
        output_stream.close()

        # 5. Return the clean bytes directly to the browser
        safe_filename = file.filename.replace('"', '') 
        return Response(
            content=unlocked_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="unlocked_{safe_filename}"'
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Decryption error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process and unlock the PDF.")
    

@router.post("/is-pw-required")
async def is_password_required(file: UploadFile = File(...)):
    # 1. Validate file type
    if file.filename is not None and not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf files are accepted.")

    try:
        # 2. Read the uploaded file into RAM
        file_bytes = await file.read()
        input_stream = io.BytesIO(file_bytes)

        # 3. Initialize PyPDF Reader
        reader = PdfReader(input_stream)

        # 4. Check State 1: Is it encrypted at all?
        if not reader.is_encrypted:
            return {
                "is_encrypted": False,
                "password_required": False,
                "lock_type": "none",
                "message": "The PDF is completely unlocked."
            }

        # 5. Check State 2: Can we bypass it with a blank string?
        # If decrypt("") returns True/Success, it's just an Owner (Permissions) lock.
        if reader.decrypt(""):
            return {
                "is_encrypted": True,
                "password_required": False,
                "lock_type": "permissions_only",
                "message": "The PDF has a permissions lock, but does not require a password to view or unlock."
            }

        # 6. Check State 3: The blank string failed, meaning it's fully locked.
        return {
            "is_encrypted": True,
            "password_required": True,
            "lock_type": "fully_locked",
            "message": "A user password is required to open this document."
        }

    except Exception as e:
        print(f"Error reading PDF: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to analyze the PDF file.")
    finally:
        # Clean up the stream if it was created
        if 'input_stream' in locals():
            input_stream.close()



@router.post("/convert-pdf-to-docx")
async def convert_pdf_to_docx(file: UploadFile = File(...)):
    # 1. Validate file type
    if file.filename is not None and not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf files are accepted.")

    temp_pdf_path = None
    temp_docx_path = None

    try:
        # 2. Extract base name to name the output file dynamically
        base_name = os.path.splitext(file.filename)[0] if file.filename else "document"
        output_filename = f"{base_name}.docx"

        # 3. Create temporary files
        # We use NamedTemporaryFile because pdf2docx requires actual file paths to work reliably
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_pdf:
            temp_pdf.write(await file.read())
            temp_pdf_path = temp_pdf.name

        with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as temp_docx:
            temp_docx_path = temp_docx.name

        # 4. Initialize Converter and process the file
        cv = Converter(temp_pdf_path)
        cv.convert(temp_docx_path) # You can pass start=0, end=None here if needed
        cv.close()

        # 5. Read the converted docx into RAM 
        # This allows us to safely delete the temp files immediately in the 'finally' block
        with open(temp_docx_path, "rb") as f:
            docx_bytes = f.read()

        output_stream = io.BytesIO(docx_bytes)

        # 6. Return the file as a downloadable StreamingResponse
        return StreamingResponse(
            output_stream,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f'attachment; filename="{output_filename}"'}
        )

    except Exception as e:
        print(f"Error converting PDF: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to convert the PDF file.")

    finally:
        # 7. Clean up temporary files from the disk
        if temp_pdf_path and os.path.exists(temp_pdf_path):
            os.remove(temp_pdf_path)
        if temp_docx_path and os.path.exists(temp_docx_path):
            os.remove(temp_docx_path)


@router.post("/compress-pdf")
async def compress_pdf(file: UploadFile = File(...)):

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are accepted."
        )

    try:
        # Read uploaded PDF into memory
        pdf_bytes = await file.read()

        # Open PDF
        doc = fitz.open(
            stream=pdf_bytes,
            filetype="pdf"
        )

        output = io.BytesIO()

        # Optimize PDF
        doc.save(
            output,
            garbage=4,          # Remove unused objects
            clean=True,         # Clean PDF structure
            deflate=True,       # Compress streams
            deflate_images=True,
            deflate_fonts=True
        )

        doc.close()

        output.seek(0)

        filename = file.filename.rsplit(".", 1)[0]
        compressed_filename = f"{filename}_compressed.pdf"

        return StreamingResponse(
            output,
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    f'attachment; filename="{compressed_filename}"'
            }
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to compress PDF: {str(e)}"
        )
    

@router.post("/convert-pdf-to-ppt")
async def convert_pdf_to_ppt(file: UploadFile = File(...)):

    # 1. Validate file type
    if file.filename is not None and not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only .pdf files are accepted."
        )

    temp_pdf_path = None
    temp_pptx_path = None

    try:
        # 2. Extract filename
        base_name = os.path.splitext(file.filename)[0] if file.filename else "document"
        output_filename = f"{base_name}.pptx"

        # 3. Create temporary PDF file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_pdf:
            temp_pdf.write(await file.read())
            temp_pdf_path = temp_pdf.name

        # Temporary PPTX output
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pptx") as temp_pptx:
            temp_pptx_path = temp_pptx.name

        # 4. Open PDF and create presentation
        pdf = fitz.open(temp_pdf_path)

        prs = Presentation()

        # Remove default slide content
        blank_layout = prs.slide_layouts[6]

        for page in pdf:

            # Render PDF page as image
            pix = page.get_pixmap(
                matrix=fitz.Matrix(2, 2),
                alpha=False
            )

            image_bytes = pix.tobytes("png")

            image_stream = io.BytesIO(image_bytes)

            # Create slide
            slide = prs.slides.add_slide(blank_layout)

            # Fit image to slide
            slide.shapes.add_picture(
                image_stream,
                0,
                0,
                width=prs.slide_width,
                height=prs.slide_height
            )

        pdf.close()

        # 5. Save PPTX
        prs.save(temp_pptx_path)

        # 6. Read PPTX into memory
        with open(temp_pptx_path, "rb") as f:
            pptx_bytes = f.read()

        output_stream = io.BytesIO(pptx_bytes)

        # 7. Return PPTX
        return StreamingResponse(
            output_stream,
            media_type=(
                "application/vnd.openxmlformats-officedocument."
                "presentationml.presentation"
            ),
            headers={
                "Content-Disposition":
                    f'attachment; filename="{output_filename}"'
            }
        )

    except Exception as e:
        print(f"Error converting PDF to PPTX: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to convert the PDF file."
        )

    finally:
        # 8. Clean temporary files
        if temp_pdf_path and os.path.exists(temp_pdf_path):
            os.remove(temp_pdf_path)

        if temp_pptx_path and os.path.exists(temp_pptx_path):
            os.remove(temp_pptx_path)