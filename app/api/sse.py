import asyncio
import json
from typing import AsyncGenerator
from fastapi import Request
from app.logging_config import logger

class SSEManager:
    def __init__(self):
        self.clients: list[asyncio.Queue] = []

    async def connect(self, request: Request) -> AsyncGenerator[str, None]:
        queue = asyncio.Queue()
        self.clients.append(queue)
        logger.info(f"SSE Client connected. Total: {len(self.clients)}")
        try:
            while True:
                if await request.is_disconnected():
                    break
                data = await queue.get()
                yield data
        finally:
            self.clients.remove(queue)
            logger.info(f"SSE Client disconnected. Total: {len(self.clients)}")

    async def broadcast(self, event: str, data: dict):
        message = f"event: {event}\ndata: {json.dumps(data)}\n\n"
        for queue in self.clients:
            await queue.put(message)

sse_manager = SSEManager()
