from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from database.connection import database
from routers import users, providers, seekers, categories, services, bookings, whisper

# Initialize FastAPI app
app = FastAPI(
    title="Shoosh dev 0.0.1 API",
    description="API for connecting providers and seekers",
    version="0.0.1"
)

# CORS middleware for React Native
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database startup/shutdown
@app.on_event("startup")
async def startup():
    await database.connect()
    print("Connected to shoosh_prototype_001 database")

@app.on_event("shutdown")
async def shutdown():
    await database.disconnect()
    print("Database disconnected")

# Include routers
app.include_router(users.router, prefix="/api/v1/users", tags=["Users"])
app.include_router(providers.router, prefix="/api/v1/providers", tags=["Providers"])
app.include_router(seekers.router, prefix="/api/v1/seekers", tags=["Seekers"])
app.include_router(categories.router, prefix="/api/v1/categories", tags=["Categories"])
app.include_router(services.router, prefix="/api/v1/services", tags=["Services"])
app.include_router(bookings.router, prefix="/api/v1/bookings", tags=["Bookings"])
app.include_router(whisper.router, prefix="/api/v1/whisper", tags=["Whisper"])

@app.get("/")
async def root():
    return {"message": "Shoosh API is running", "version": "0.0.1"}

@app.get("/health")
async def health_check():
    try:
        # Test database connection
        await database.fetch_one("SELECT 1")
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "database": "disconnected", "error": str(e)}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)