from ninja import NinjaAPI

from .attempt import router as attempt_router
from .progress import router as progress_router
from .session import router as session_router
from .status import router as status_router

api = NinjaAPI()
api.add_router("", status_router)
api.add_router("", session_router)
api.add_router("", attempt_router)
api.add_router("", progress_router)
