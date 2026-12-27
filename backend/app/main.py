from fastapi import FastAPI

from app.api.router import router

app = FastAPI(title="tilaajavastuu-demo")
app.include_router(router)
