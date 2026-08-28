from fastapi import FastAPI

from app.api.routes.usage import router as usage_router
from app.api.routes.usage_summary import router as usage_summary_router
from app.api.routes.checkout import router as checkout_router
from app.api.routes.webhooks import router as webhooks_router

app = FastAPI(
    title="FlyRank Usage Metering & Billing Engine",
    version="0.1.0",
)


@app.get("/health")
def health_check():
    return {"status": "ok"}


app.include_router(usage_router)
app.include_router(usage_summary_router)
app.include_router(checkout_router)
app.include_router(webhooks_router)