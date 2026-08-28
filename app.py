

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
import os
from fastapi.responses import FileResponse, HTMLResponse
from mangum import Mangum
from fastapi.templating import Jinja2Templates

# Import the PDF router from the dedicated pdf_tools module
from routers.pdf_router import router as pdf_router
from routers.img_router import router as img_router
# from routers.ai_router import router as ai_router

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(title="Sentic AI Detector")

templates = Jinja2Templates(directory="templates")

app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

# ── Register Routers ──────────────────────────────────────────────────────────
# All PDF routes are handled by pdf_tools.py and mounted under /pdf
# e.g.  POST /pdf/merge  |  POST /pdf/info
app.include_router(pdf_router)
app.include_router(img_router)

# app.include_router(ai_router)



# ── Page routes ───────────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def serve_home(request: Request):
    """Serves the home / landing page."""
    return templates.TemplateResponse(request=request, name="home.html")



handler = Mangum(app)