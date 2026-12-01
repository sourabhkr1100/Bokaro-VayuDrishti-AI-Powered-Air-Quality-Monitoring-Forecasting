"""Bokaro VayuDrishti FastAPI entrypoint."""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes.intelligence import router as intelligence_router
from backend.api.routes.monitoring import router as monitoring_router
from backend.config import CORS_ORIGINS

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

app = FastAPI(
    title="Bokaro VayuDrishti API",
    description=(
        "Real-Time AI Air Quality, Indian CPCB NAQI Computation, Industrial Emission Intelligence, "
        "and Recursive ML Forecasting Platform for Bokaro District, Jharkhand."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(monitoring_router)
app.include_router(intelligence_router)
