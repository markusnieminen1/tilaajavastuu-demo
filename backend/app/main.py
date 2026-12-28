from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from app.api.router import router
from app.api.uploads import FilesRefused, answer_files_refused
from app.config import load_env


@asynccontextmanager
async def lifespan(app: FastAPI):
    # At server start, so that importing the app in tests reads no .env.
    load_env()
    yield


app = FastAPI(title="tilaajavastuu-demo", lifespan=lifespan)
app.include_router(router)
app.add_exception_handler(FilesRefused, answer_files_refused)


if __name__ == "__main__":
    uvicorn.run("app.main:app", reload=True)
