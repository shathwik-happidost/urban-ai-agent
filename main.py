import logging
import os

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from app.agent.urban_agent import UrbanBotAgent
from app.api.websocket_handler import WebSocketConnectionManager, WebSocketHandler
from config import initialize_environment, ServerConfig, LoggingConfig, FilePathConfig

logging.basicConfig(level=LoggingConfig.LEVEL, format=LoggingConfig.FORMAT)
logger = logging.getLogger(__name__)

initialize_environment()

application = FastAPI(title=ServerConfig.TITLE, version=ServerConfig.VERSION)

application.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"],
    allow_headers=["*"])

try:
    agent = UrbanBotAgent()
    connection_manager = WebSocketConnectionManager()
    websocket_handler = WebSocketHandler(agent, connection_manager)
    logger.info("Application initialized successfully")
except Exception as error:
    logger.error(f"Application initialization failed: {error}")
    agent = None
    websocket_handler = None


@application.get("/")
async def serve_homepage():
    try:
        with open("index.html", "r") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(content="<h1>UrbanBot AI Agent</h1><p>WebSocket: ws://localhost:8000/ws/user</p>",
            status_code=200)


@application.get("/health")
async def health_check():
    return {"status": "healthy", "agent_ready": agent is not None, "version": ServerConfig.VERSION}


@application.websocket("/ws/{user_identifier}")
async def websocket_endpoint(websocket: WebSocket, user_identifier: str):
    if websocket_handler:
        await websocket_handler.handle_websocket_communication(websocket, user_identifier)


if __name__ == "__main__":
    import uvicorn

    os.makedirs(os.path.dirname(FilePathConfig.SERVICE_DATA_FILE), exist_ok=True)

    if not os.path.exists(FilePathConfig.SERVICE_DATA_FILE):
        logger.warning(f"Service data file not found: {FilePathConfig.SERVICE_DATA_FILE}")

    logger.info(f"Starting AI Agent server at http://localhost:{ServerConfig.PORT}")
    logger.info(f"WebSocket endpoint: ws://localhost:{ServerConfig.PORT}/ws/user")

    uvicorn.run("main:application", host=ServerConfig.HOST, port=ServerConfig.PORT, reload=False, log_level="info")
