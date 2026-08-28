from fastapi import APIRouter, Request, Response, UploadFile, File,Form, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse, FileResponse
from fastapi.templating import Jinja2Templates
import io
import logging
import os
import json
from PIL import Image

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/img", tags=["PDF Tools"])

templates = Jinja2Templates(directory="templates")


ROUTER_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(ROUTER_DIR)


@router.get("/png-to-jpeg", response_class=HTMLResponse)
async def convert_png_to_jpeg_page(request: Request):
    return templates.TemplateResponse(request=request, name="img/png-to-jpeg.html")


@router.get("/jpeg-to-png", response_class=HTMLResponse)
async def convert_jpeg_to_png_page(request: Request):
    return templates.TemplateResponse(request=request, name="img/jpeg-to-png.html")


@router.get("/tiff-to-png", response_class=HTMLResponse)
async def convert_tiff_to_png_page(request: Request):
    return templates.TemplateResponse(request=request, name="img/tiff-to-png.html")


@router.get("/tiff-to-jpeg", response_class=HTMLResponse)
async def convert_tiff_to_jpeg_page(request: Request):
    return templates.TemplateResponse(request=request, name="img/tiff-to-jpeg.html")


@router.get("/jpeg-to-tiff", response_class=HTMLResponse)
async def convert_jpeg_to_tiff_page(request: Request):
    return templates.TemplateResponse(request=request, name="img/jpeg-to-tiff.html")


@router.get("/png-to-tiff", response_class=HTMLResponse)
async def convert_png_to_tiff_page(request: Request):
    return templates.TemplateResponse(request=request, name="img/png-to-tiff.html")



@router.post("/png-to-jpeg")
async def convert_png_to_jpeg(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        
        if image.mode in ("RGBA", "LA", "P"):
            background = Image.new("RGB", image.size, (255, 255, 255))
            
            if image.mode in ("RGBA", "LA"):
                background.paste(image, mask=image.split()[-1])
            else:
                background.paste(image)
                
            image = background
        elif image.mode != "RGB":
            image = image.convert("RGB")
            
        output = io.BytesIO()
        image.save(output, format="JPEG", quality=95)
        output.seek(0)
        
        original_name = file.filename.rsplit(".", 1)[0]
        new_filename = f"{original_name}.jpg"
        
        return Response(
            content=output.getvalue(),
            media_type="image/jpeg",
            headers={"Content-Disposition": f'attachment; filename="{new_filename}"'}
        )
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not convert image: {str(e)}")
    

@router.post("/jpeg-to-png")
async def convert_jpeg_to_png(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        
        output = io.BytesIO()
        image.save(output, format="PNG")
        output.seek(0)
        
        original_name = file.filename.rsplit(".", 1)[0]
        new_filename = f"{original_name}.png"
        
        return Response(
            content=output.getvalue(),
            media_type="image/png",
            headers={"Content-Disposition": f'attachment; filename="{new_filename}"'}
        )
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not convert image: {str(e)}")
    

@router.post("/tiff-to-png")
async def convert_tiff_to_png(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        
        if image.mode not in ("RGB", "RGBA", "L", "LA", "P"):
            image = image.convert("RGBA")
        
        output = io.BytesIO()
        image.save(output, format="PNG")
        output.seek(0)
        
        original_name = file.filename.rsplit(".", 1)[0]
        new_filename = f"{original_name}.png"
        
        return Response(
            content=output.getvalue(),
            media_type="image/png",
            headers={"Content-Disposition": f'attachment; filename="{new_filename}"'}
        )
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not convert image: {str(e)}")
    


@router.post("/tiff-to-jpeg")
async def convert_tiff_to_jpeg(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        
        if image.mode in ("RGBA", "LA", "P"):
            background = Image.new("RGB", image.size, (255, 255, 255))
            if image.mode in ("RGBA", "LA"):
                background.paste(image, mask=image.split()[-1])
            else:
                background.paste(image)
            image = background
        elif image.mode != "RGB":
            image = image.convert("RGB")
        
        output = io.BytesIO()
        image.save(output, format="JPEG", quality=95)
        output.seek(0)
        
        original_name = file.filename.rsplit(".", 1)[0]
        new_filename = f"{original_name}.jpg"
        
        return Response(
            content=output.getvalue(),
            media_type="image/jpeg",
            headers={"Content-Disposition": f'attachment; filename="{new_filename}"'}
        )
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not convert image: {str(e)}")
    

@router.post("/png-to-tiff")
async def convert_png_to_tiff(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        
       
        output = io.BytesIO()
        image.save(output, format="TIFF")
        output.seek(0)
        
     
        original_name = file.filename.rsplit(".", 1)[0]
        new_filename = f"{original_name}.tiff"
        
        return Response(
            content=output.getvalue(),
            media_type="image/tiff",
            headers={"Content-Disposition": f'attachment; filename="{new_filename}"'}
        )
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not convert image: {str(e)}")
    

@router.post("/jpeg-to-tiff")
async def convert_jpeg_to_tiff(file: UploadFile = File(...)):
    try:
        # 1. Read the uploaded image into memory
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        
        # 2. Save as TIFF to a memory buffer
        # JPEGs can be directly saved to TIFF without worrying about transparency since they don't have any.
        output = io.BytesIO()
        image.save(output, format="TIFF")
        output.seek(0)
        
        # 3. Generate a clean filename (e.g., "photo.jpg" -> "photo.tiff")
        original_name = file.filename.rsplit(".", 1)[0]
        new_filename = f"{original_name}.tiff"
        
        # 4. Return the file to the user for download
        return Response(
            content=output.getvalue(),
            media_type="image/tiff",
            headers={"Content-Disposition": f'attachment; filename="{new_filename}"'}
        )
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not convert image: {str(e)}")