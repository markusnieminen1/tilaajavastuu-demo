from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/search")


@router.post("/semantic")
def search_semantic():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED)


@router.post("/keyword")
def search_keyword():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED)
