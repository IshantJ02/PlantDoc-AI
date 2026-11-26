"""PlantDoc AI — FastAPI Application Entry Point

Configures the application, middleware, exception handlers, and lifespan.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.exceptions import PlantDocError
from app.core.logging import logger, generate_request_id, request_id_var
from app.api.v1.router import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"Model provider: {settings.model_provider}")
    logger.info(f"Database: {settings.database_url.split('@')[-1] if '@' in settings.database_url else 'configured'}")

    # Ensure upload directory exists
    settings.upload_path.mkdir(parents=True, exist_ok=True)

    # Initialize and preload model in memory if using neural network provider
    if settings.model_provider in ["mobilenet", "production"]:
        try:
            from app.services.vision.model_loader import get_vision_model_loader
            loader = get_vision_model_loader()
            loaded = loader.load_model(settings.resolved_model_path)
            if loaded:
                logger.info("MobileNetV2 Vision Engine initialized and resident in memory.")
            else:
                logger.warning(f"MobileNetV2 Vision Engine load deferred or fell back: {loader.load_error}")
        except Exception as e:
            logger.error(f"Error initializing Vision Engine on startup: {e}")
    else:
        logger.info("OpenCV Computer Vision Engine initialized (DevelopmentProvider active).")

    yield

    logger.info("Shutting down PlantDoc AI")


app = FastAPI(
    title=settings.app_name,
    description="Intelligent Computer Vision-Based Plant Disease Diagnosis and Decision Support System",
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# CORS
cors_origins = settings.cors_origin_list
allow_credentials = True
if "*" in cors_origins:
    allow_credentials = False

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins if "*" not in cors_origins else ["*"],
    allow_origin_regex=r"https:\/\/.*\.vercel\.app",
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request ID middleware
@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    rid = generate_request_id()
    request_id_var.set(rid)
    response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    return response


# Exception handlers
@app.exception_handler(PlantDocError)
async def plantdoc_error_handler(request: Request, exc: PlantDocError):
    logger.warning(f"[{exc.code}] {exc.message}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            }
        },
    )


@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred. Please try again.",
                "details": {},
            }
        },
    )


# Include API routes
app.include_router(api_router)


# Health check
@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": settings.app_version,
        "model_provider": settings.model_provider,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.backend_host, port=settings.effective_port, reload=settings.debug)
