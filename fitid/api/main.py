"""
FastAPI application for FitID
RESTful API for all FitID operations
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional, Dict
from contextlib import asynccontextmanager

from fitid.config import get_settings
from fitid.api.routes import profiles, scan, recommendations, products, analytics


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    # Startup
    settings = get_settings()
    print(f"Starting {settings.APP_NAME} v{settings.VERSION}")
    yield
    # Shutdown
    print("Shutting down FitID API")


def create_app() -> FastAPI:
    """Application factory"""
    settings = get_settings()
    
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.VERSION,
        description="AI-powered Universal Fit Identity System",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include routers
    app.include_router(profiles.router, prefix="/profiles", tags=["Profiles"])
    app.include_router(scan.router, prefix="/scan", tags=["Body Scan"])
    app.include_router(recommendations.router, prefix="/recommendations", tags=["Recommendations"])
    app.include_router(products.router, prefix="/products", tags=["Products"])
    app.include_router(analytics.router, prefix="/analytics", tags=["Business Intelligence"])
    
    @app.get("/")
    async def root():
        return {
            "name": settings.APP_NAME,
            "version": settings.VERSION,
            "status": "operational",
            "tagline": "One Step. Infinite Possibilities. Stop Guessing. Start Fitting."
        }
    
    @app.get("/health")
    async def health_check():
        return {"status": "healthy"}
    
    return app


app = create_app()
