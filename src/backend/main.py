# coding: utf-8
import base64
from datetime import datetime
import os
import shutil
import subprocess
import sys
import tempfile
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.backend.config import BASE_DIR, EXPORTS_DIR
from src.backend.schemas.models import RenderRequest, FormatTextRequest
from src.backend.core.parser import parse_document, format_chinese_text
from src.backend.core.font_mgr import list_fonts, save_custom_font
from src.backend.core.paper import list_papers, save_custom_paper
from src.backend.core.engine import render_preview
from src.backend.core.exporter import export_as_pdf, export_as_zip, export_as_docx

app = FastAPI(title="Handright Web Studio", version="1.0.0")

# 跨域设置，允许本地前端调试与远程 VPS 访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "message": "Handright service running"}


@app.get("/api/fonts")
def get_fonts():
    return list_fonts()


@app.post("/api/fonts/upload")
async def upload_font(file: UploadFile = File(...)):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="上传文件为空")
    return save_custom_font(content, file.filename)


@app.get("/api/papers")
def get_papers():
    return list_papers()


@app.post("/api/papers/upload")
async def upload_paper(file: UploadFile = File(...)):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="上传文件为空")
    ext = os.path.splitext(file.filename)[1].lower()
    return save_custom_paper(content, ext if ext in [".png", ".jpg", ".jpeg", ".webp"] else ".png")


@app.post("/api/document/parse")
async def parse_doc(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename)[1].lower()
    content = await file.read()

    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        raw_text = parse_document(tmp_path)
        formatted = format_chinese_text(raw_text, auto_indent=True)
        return {
            "filename": file.filename,
            "text": formatted,
            "char_count": len(formatted),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"解析文件失败: {str(e)}")
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@app.post("/api/document/format")
def format_doc(req: FormatTextRequest):
    result = format_chinese_text(
        req.text,
        auto_indent=req.auto_indent,
        remove_extra_blank_lines=req.remove_extra_blank_lines,
        clean_spaces=req.clean_spaces,
    )
    return {"text": result, "char_count": len(result)}


@app.post("/api/render/preview")
def preview(req: RenderRequest):
    try:
        return render_preview(req)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"渲染预览失败: {str(e)}")


def _save_export_bytes(content: bytes, prefix: str, ext: str) -> str:
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{prefix}_{ts}.{ext}"
    out_path = os.path.join(EXPORTS_DIR, filename)
    with open(out_path, "wb") as f:
        f.write(content)
    return out_path


class SaveImageRequest(BaseModel):
    data_url: str
    page: int = 1


@app.post("/api/export/pdf")
def export_pdf(req: RenderRequest):
    try:
        pdf_bytes = export_as_pdf(req)
        _save_export_bytes(pdf_bytes, "handright_export", "pdf")
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="handright_export.pdf"'}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成 PDF 失败: {str(e)}")


@app.post("/api/export/zip")
def export_zip(req: RenderRequest):
    try:
        zip_bytes = export_as_zip(req)
        _save_export_bytes(zip_bytes, "handright_images", "zip")
        return Response(
            content=zip_bytes,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="handright_images.zip"'}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成 ZIP 压缩包失败: {str(e)}")


@app.post("/api/export/docx")
def export_docx(req: RenderRequest):
    try:
        docx_bytes = export_as_docx(req)
        _save_export_bytes(docx_bytes, "handright_export", "docx")
        return Response(
            content=docx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": 'attachment; filename="handright_export.docx"'}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成 Word (DOCX) 失败: {str(e)}")


@app.post("/api/export/save-image")
def save_single_image(req: SaveImageRequest):
    try:
        header, b64_data = req.data_url.split(",", 1) if "," in req.data_url else ("", req.data_url)
        ext = "png" if "image/png" in header else "webp"
        img_bytes = base64.b64decode(b64_data)
        saved_path = _save_export_bytes(img_bytes, f"handright_page_{req.page}", ext)
        return {"status": "ok", "path": saved_path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存图片失败: {str(e)}")


@app.post("/api/exports/open")
def open_exports_folder():
    try:
        os.makedirs(EXPORTS_DIR, exist_ok=True)
        if sys.platform == "darwin":
            subprocess.Popen(["open", EXPORTS_DIR])
        elif sys.platform == "win32":
            os.startfile(EXPORTS_DIR)
        else:
            subprocess.Popen(["xdg-open", EXPORTS_DIR])
        return {"status": "ok", "path": EXPORTS_DIR}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"打开导出文件夹失败: {str(e)}")


# 挂载前端静态资源（如果已构建）
frontend_dist = os.path.join(BASE_DIR, "src", "frontend", "dist")
if os.path.exists(frontend_dist):
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="static")
