import asyncio
import websockets


async def test_websocket():
    uri = "ws://127.0.0.1:8010/ws/events"

    async with websockets.connect(uri) as websocket:
        print("WebSocket connected successfully!")
        print("Waiting for Redis events...")

        message = await websocket.recv()
        print("Received event:", message)


asyncio.run(test_websocket())