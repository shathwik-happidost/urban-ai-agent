import json
import logging
from datetime import datetime
from typing import Dict

from fastapi import WebSocket, WebSocketDisconnect

from app.agent.urban_agent import UrbanBotAgent
from app.services.customer_profile_manager import CustomerProfileManager

logger = logging.getLogger(__name__)


class WebSocketConnectionManager:
    def __init__(self):
        self._active_connections: Dict[str, WebSocket] = {}

    async def establish_connection(self, websocket: WebSocket, user_identifier: str) -> None:
        await websocket.accept()
        self._active_connections[user_identifier] = websocket
        logger.info(f"User connected: {user_identifier}")

    def terminate_connection(self, user_identifier: str) -> None:
        if user_identifier in self._active_connections:
            del self._active_connections[user_identifier]
        logger.info(f"User disconnected: {user_identifier}")

    async def send_message_to_user(self, message_content: str, user_identifier: str) -> None:
        if user_identifier in self._active_connections:
            try:
                await self._active_connections[user_identifier].send_text(message_content)
            except Exception as error:
                logger.error(f"Failed to send message to {user_identifier}: {error}")
                self.terminate_connection(user_identifier)


class WebSocketHandler:
    def __init__(self, agent: UrbanBotAgent, connection_manager: WebSocketConnectionManager):
        self._agent = agent
        self._connection_manager = connection_manager
        self._profile_manager = CustomerProfileManager()
        self._user_states = {}

    async def handle_websocket_communication(self, websocket: WebSocket, user_identifier: str) -> None:
        # user_identifier is the WebSocket client ID - this is what we use throughout
        await self._connection_manager.establish_connection(websocket, user_identifier)

        await self._send_welcome_message(user_identifier)

        try:
            while True:
                received_data = await websocket.receive_text()
                message_payload = json.loads(received_data)
                user_message = message_payload.get("message", "").strip()

                if not user_message:
                    continue

                logger.info(f"User {user_identifier}: {user_message}")

                await self._process_and_respond(user_message, user_identifier)

        except WebSocketDisconnect:
            self._connection_manager.terminate_connection(user_identifier)
        except Exception as error:
            logger.error(f"WebSocket communication error: {error}")
            self._connection_manager.terminate_connection(user_identifier)

    async def _send_welcome_message(self, user_identifier: str) -> None:
        welcome_payload = json.dumps({"type": "system",
            "message": f"Welcome to UrbanBot! Your session ID is: {user_identifier}\nI'm your AI assistant for booking home services. How can I help you today?",
            "timestamp": datetime.now().isoformat()})
        await self._connection_manager.send_message_to_user(welcome_payload, user_identifier)

    async def _process_and_respond(self, user_message: str, user_identifier: str) -> None:
        customer_profile = self._profile_manager.get_profile(user_identifier)

        previous_state = self._user_states.get(user_identifier, {})

        # Pass user_identifier as user_id to the agent
        result = await self._agent.process_message(user_message, user_identifier,  # ← This is the WebSocket client ID
            customer_profile, previous_state)

        self._user_states[user_identifier] = result.get("state", {})

        logger.info(f"Agent response: {result['response'][:100]}...")
        logger.info(f"Current state: {self._user_states[user_identifier]}")

        response_payload = json.dumps(
            {"type": "assistant", "message": result["response"], "timestamp": datetime.now().isoformat()})

        await self._connection_manager.send_message_to_user(response_payload, user_identifier)
