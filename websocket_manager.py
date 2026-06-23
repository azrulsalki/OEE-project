from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        self.active_connections = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)
        print("WS CONNECTED ✔", len(self.active_connections))

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)
        print("WS DISCONNECTED ✔", len(self.active_connections))

    async def broadcast(self, message: dict):

        if not self.active_connections:
            print("⚠ No active clients")
            return

        dead = set()

        for conn in self.active_connections:
            try:
                await conn.send_json(message)
            except Exception as e:
                print("Broadcast error:", e)
                dead.add(conn)

        for conn in dead:
            self.active_connections.discard(conn)