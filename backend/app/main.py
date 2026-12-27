import uvicorn
from fastapi import FastAPI

from app.api.router import router

app = FastAPI(title="tilaajavastuu-demo")
app.include_router(router)


if __name__ == "__main__":
    uvicorn.run("app.main:app", reload=True)
