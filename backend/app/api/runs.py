from typing import Annotated

from fastapi import APIRouter, Depends, Form, UploadFile, status

from app.api.dependencies import get_store
from app.api.uploads import ContractType, read_uploads, refuse_if_not_covered
from app.config import code_version

router = APIRouter(prefix="/runs")


@router.post("", status_code=status.HTTP_201_CREATED)
def create_run(
    contract_type: Annotated[ContractType, Form()],
    below_limit: Annotated[bool, Form()],
    files: list[UploadFile],
    store=Depends(get_store),
):
    refuse_if_not_covered(contract_type, below_limit)
    read_uploads(files)
    run_id = store.create(contract_type, code_version())
    store.add(run_id, "run", {"contractType": contract_type})
    return {"id": run_id}
