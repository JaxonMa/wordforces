# AI 辅助生成，见根目录 README.md
"""FastAPI 入口。"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from .config import STATIC_DIR, settings
from .database import Base, engine
from .errors import AppError, error_body
from .routers import ai, auth, health, placement, practice, profile, ranked, shadow_duel, words
from .services.word_bank import get_word_bank

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(engine)
    get_word_bank()
    yield


app = FastAPI(title="Wordforces", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"]
)


@app.exception_handler(AppError)
async def handle_app_error(_request: Request, error: AppError):
    return JSONResponse(error_body(error.code, error.message, error.details), error.status_code)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(_request: Request, error: RequestValidationError):
    details = [{"field": ".".join(str(p) for p in e["loc"][1:]), "message": e["msg"]} for e in error.errors()]
    return JSONResponse(error_body("VALIDATION_ERROR", "参数不合法", details), 400)


@app.exception_handler(HTTPException)
async def handle_http_error(_request: Request, error: HTTPException):
    code = "NOT_FOUND" if error.status_code == 404 else "VALIDATION_ERROR"
    return JSONResponse(error_body(code, str(error.detail)), error.status_code)


@app.exception_handler(Exception)
async def handle_unexpected_error(_request: Request, error: Exception):
    logger.error("unhandled error", exc_info=error)
    return JSONResponse(error_body("INTERNAL_ERROR", "服务器内部错误"), 500)


for module in (health, auth, words, placement, ranked, practice, profile, shadow_duel, ai):
    app.include_router(module.router, prefix="/api/v1")

STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
