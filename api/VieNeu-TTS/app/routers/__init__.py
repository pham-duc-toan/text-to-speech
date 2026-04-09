from .engine import router as engine_router
from .voices import router as voices_router
from .synthesis import router as synthesis_router
from .streaming import router as streaming_router
from .lora import router as lora_router
from .utilities import router as utilities_router

all_routers = [
    engine_router,
    voices_router,
    synthesis_router,
    streaming_router,
    lora_router,
    utilities_router,
]
