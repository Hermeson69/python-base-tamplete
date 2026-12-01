import asyncio

import uvicorn
from .core.config import env
from .db import init_db



def run() -> None:
    asyncio.run(init_db())
    uvicorn.run("src.api:app", host="0.0.0.0", port=env.PORT, log_level="info")


