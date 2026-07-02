from ninja import Router, Schema

from ..ai import llm_model

router = Router()


class StatusOut(Schema):
    stub_mode: bool


@router.get("/status", response=StatusOut)
def get_status(request):
    return {"stub_mode": llm_model.MODEL.is_stub}
