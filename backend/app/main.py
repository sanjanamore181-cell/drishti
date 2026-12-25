from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.db import init_db
from app.api.v1 import (
    traces, failures, analytics, health, evaluations, auth,
    import_records, rules, improvements, interactions, seed_demo, alerts, costs, accuracy,
)
from app.services.auth import seed_demo_user

app = FastAPI(title="DRISHTI", version="0.3.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    init_db()
    seed_demo_user()

app.include_router(health.router, prefix="/v1")
app.include_router(auth.router, prefix="/v1")
app.include_router(traces.router, prefix="/v1")
app.include_router(failures.router, prefix="/v1")
app.include_router(analytics.router, prefix="/v1")
app.include_router(evaluations.router, prefix="/v1")
app.include_router(import_records.router, prefix="/v1")
app.include_router(rules.router, prefix="/v1")
app.include_router(improvements.router, prefix="/v1")
app.include_router(interactions.router, prefix="/v1")
app.include_router(seed_demo.router, prefix="/v1")
app.include_router(alerts.router, prefix="/v1")
app.include_router(costs.router, prefix="/v1")
app.include_router(accuracy.router, prefix="/v1")