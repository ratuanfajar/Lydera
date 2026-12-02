
import app.utils.paths as paths
paths.setup()

from contextlib import asynccontextmanager
import re

from fastapi import APIRouter, FastAPI, Request
import logging
import sys
from pathlib import Path
from app.core.config import settings
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError

from fastapi.middleware.cors import CORSMiddleware
import app.core.model_registry
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.core.exceptions import AppException
from app.core.response import Response
from app.domains.cities.router import router as router_city
from app.domains.schools.router import router as router_school
from app.domains.quizzer.routers import router_teacher_quizz, router_student_quizz, router_teacher_quizz_v2
from app.domains.otp.router import router_otp
from app.core.redis import close_redis_client, get_redis_client
from app.domains.clarifier.routers.student import router_clarifier
from app.domains.evaluaizer.router import router_evaluaizer_student, router_evaluaizer_teacher
from app.domains.users.routers import router_student, router_teacher, router_user
from app.domains.classrooms.routers import router_classrooms, router_classrooms_types
from app.domains.contents.routers import (
    router_blocks,
    router_chapters,
    router_cps,
    router_fases,
    router_modules,
    router_student_contents,
    router_student_contents_v2,
    router_teacher_contents,
)
from app.domains.quizzer.routers import router_student_quizz, router_teacher_quizz
from app.domains.otp.router import router_otp
from app.core.redis import close_redis_client, get_redis_client
from app.domains.clarifier.routers.student import router_clarifier

api_router = APIRouter(prefix="/api")
api_router.include_router(router_city)
api_router.include_router(router_school)
api_router.include_router(router_user)
api_router.include_router(router_student)
api_router.include_router(router_student_contents_v2)
api_router.include_router(router_teacher)
api_router.include_router(router_student_contents)
api_router.include_router(router_teacher_contents)
api_router.include_router(router_teacher_quizz)
api_router.include_router(router_teacher_quizz_v2)
api_router.include_router(router_student_quizz)
api_router.include_router(router_classrooms_types)
api_router.include_router(router_classrooms)
api_router.include_router(router_blocks)
api_router.include_router(router_modules)
api_router.include_router(router_chapters)
api_router.include_router(router_fases)
api_router.include_router(router_cps)
api_router.include_router(router_clarifier)
api_router.include_router(router_evaluaizer_student)
api_router.include_router(router_evaluaizer_teacher)
# api_router.include_router(router_reset_password)
api_router.include_router(router_otp)



@asynccontextmanager
async def lifespan(app: FastAPI):
    get_redis_client()
    yield
    await close_redis_client()

app = FastAPI(lifespan=lifespan)

app.include_router(api_router)

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))



app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static/annotations", StaticFiles(directory=settings.OUTPUT_DIR), name="annotations")

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "errors": None,
        },
    )

@app.exception_handler(AppException)
async def app_exception_handler(
    request: Request,
    exc: AppException,
):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "errors": exc.errors,
        },
    )

@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Validation failed",
            "errors": jsonable_encoder(exc.errors()),
        },
    )

logger = logging.getLogger(__name__)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception occurred")
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "errors": None,
        },
    )

@app.exception_handler(IntegrityError)
async def sqlalchemy_integrity_exception_handler(request: Request, exc: IntegrityError):
    logger.error(f"Database Integrity Error: {exc.orig}")
    error_msg = str(exc.orig)
    if "duplicate key" in error_msg.lower():
        match = re.search(r"Key \((.+?)\)=", error_msg)
        
        if match:
            field_name = match.group(1)
            detail_message = f"{field_name} sudah ada. Silahkan ganti {field_name}."
        else:
            detail_message = "Data sudah ada. Silahkan ganti."

        return JSONResponse(
            status_code=409,
            content={
                "detail": detail_message,
                "errors": None,
            },
        )
    return JSONResponse(
        status_code=400,
        content={
            "detail": "Error silahkan check kembali data input.",
            "errors": None,
        },
    )

@app.get("/api/health",response_model=Response[bool])
def health():
    return {
        "message": "Sehat",
        "data": True
        }





