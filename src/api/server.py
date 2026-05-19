from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from src.api.schemas import UserRequest
from src.core.agent_brain import AgentBrain
import json
import asyncio

app = FastAPI()

# In-memory store for active sessions (simplified)
sessions = {}

@app.post("/start")
async def start_agent(request: UserRequest):
    # Initialize agent components and start background task
    # (Implementation omitted for brevity, returns session_id)
    return {"session_id": "123", "status": "started"}

@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    await websocket.accept()
    try:
        while True:
            # Send status updates from the agent loop
            # This would be linked to the AgentBrain stream_callback
            await websocket.send_json({
                "type": "state_update",
                "content": {"status": "RUNNING", "thought": "Analyzing requirements..."}
            })
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        print(f"Client disconnected from session {session_id}")
