from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.api.routers import market, analysis, auth, rules, journal, learning

app = FastAPI(
    title="NiftySense AI API",
    description="Backend API for NiftySense AI - Multi-Agent Trading System",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for dev
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(market.router, prefix="/api/v1/market", tags=["Market Data"])
app.include_router(analysis.router, prefix="/api/v1/analysis", tags=["Analysis"])
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(rules.router, prefix="/api/v1/rules", tags=["Trading Rules"])
app.include_router(journal.router, prefix="/api/v1/journal", tags=["Trade Journal"])
app.include_router(learning.router, prefix="/api/v1/learning", tags=["Learning"])

@app.get("/")
async def root():
    return {"message": "NiftySense AI API is running", "status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.api.main:app", host="0.0.0.0", port=8000, reload=True)
