"""
FastAPI application for S3 file upload with presigned URLs.
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import uvicorn

from config import settings
from routes import router
from models import ErrorResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for startup and shutdown events.
    """
    # Startup
    print(f"🚀 Starting {settings.app_name}")
    print(f"📁 S3 Bucket: {settings.aws_s3_bucket_name}")
    print(f"🌍 AWS Region: {settings.aws_region}")
    print(f"🔧 Debug Mode: {settings.debug}")
    
    yield
    
    # Shutdown
    print("🛑 Shutting down application...")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    description="A FastAPI application for S3 file uploads using presigned URLs",
    version="1.0.0",
    debug=settings.debug,
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Include routes
app.include_router(router, prefix="/api/v1", tags=["S3 Operations"])


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    """
    Custom HTTP exception handler.
    """
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            detail=exc.detail,
            error_code=f"HTTP_{exc.status_code}"
        ).dict()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    """
    General exception handler for unexpected errors.
    """
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            detail="Internal server error occurred",
            error_code="INTERNAL_ERROR"
        ).dict()
    )


@app.get("/")
async def root():
    """
    Root endpoint with API information.
    """
    return {
        "message": f"Welcome to {settings.app_name}",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health",
        "endpoints": {
            "upload_presigned_url": "/api/v1/upload/presigned-url",
            "download_presigned_url": "/api/v1/download/presigned-url",
            "file_info": "/api/v1/file/{file_key}",
            "delete_file": "/api/v1/file/{file_key}",
            "config": "/api/v1/config",
            "list_deleted_files": "/api/v1/files/deleted",
            "restore_file": "/api/v1/files/{file_key}/restore",
            "permanent_delete": "/api/v1/files/{file_key}/permanent",
            "file_versions": "/api/v1/files/{file_key}/versions"
        }
    }


@app.get("/docs")
async def get_docs():
    """
    Redirect to interactive API documentation.
    """
    return {"message": "Visit /docs for interactive API documentation"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info" if not settings.debug else "debug"
    )
