"""Top-level API router aggregator."""

from fastapi import APIRouter

from app.api import admin, ai, auth, blockchain, dashboard, images, patients, records


api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(patients.router)
api_router.include_router(images.router)
api_router.include_router(ai.router)
api_router.include_router(records.router)
api_router.include_router(blockchain.router)
api_router.include_router(dashboard.router)
api_router.include_router(admin.router)
