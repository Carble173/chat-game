import asyncio
import websockets

clients = set()

async def handler(websocket):
    clients.add(websocket)
    print("Player connected")

    try:
        async for message in websocket:
            print("Message:", message)

            # Send message to all connected players
            for client in clients:
                await client.send(message)

    except websockets.exceptions.ConnectionClosed:
        pass

    finally:
        clients.remove(websocket)
        print("Player disconnected")


async def main():
    server = await websockets.serve(
        handler,
        "0.0.0.0",
        8000
    )

    print("WebSocket server running on port 8000")

    await server.wait_closed()


asyncio.run(main())