from ninja import Router, Schema

from ..ai.llm_model import MODEL

router = Router()


class StatusOut(Schema):
    stub_mode: bool


@router.get("/status", response=StatusOut)
def get_status(request):
    return {"stub_mode": MODEL.is_stub}
