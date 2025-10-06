import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

from app.core.conversation_memory import ConversationMemoryManager
from app.core.embeddings_manager import EmbeddingsManager
from app.core.vectorstore_manager import VectorStoreManager

from app.services.booking_extractor import BookingDetailsExtractor
from app.services.customer_profile_manager import CustomerProfileManager
from app.services.date_extractor import DateExtractor
from app.services.intent_analyzer import IntentAnalyzer
from app.services.llm_service import LLMService
from app.services.response_generator import ResponseGenerator
from app.services.service_catalog import ServiceCatalog
from app.services.service_matcher import ServiceMatcher

logger = logging.getLogger(__name__)


class BotOrchestrator:
    def __init__(self):
        self._initialize_components()
        logger.info("Bot orchestrator initialized successfully")

    def _initialize_components(self) -> None:
        self._embeddings_manager = EmbeddingsManager()
        self._service_catalog = ServiceCatalog()

        vector_documents = self._service_catalog.create_vector_documents()
        self._vectorstore_manager = VectorStoreManager(self._embeddings_manager.embeddings, vector_documents)

        self._llm_service = LLMService()
        self._memory_manager = ConversationMemoryManager()
        self._profile_manager = CustomerProfileManager()

        self._intent_analyzer = IntentAnalyzer(self._llm_service.llm)
        self._service_matcher = ServiceMatcher(self._llm_service.llm, self._service_catalog)
        self._date_extractor = DateExtractor(self._llm_service.llm)
        self._booking_extractor = BookingDetailsExtractor(self._llm_service.llm)

    async def process_user_message(self, user_message: str, user_identifier: str) -> Dict[str, Any]:
        try:
            logger.info(f"Processing message from {user_identifier}: {user_message}")

            user_memory = self._memory_manager.get_or_create_memory(user_identifier)
            user_context = self._memory_manager.get_user_context(user_identifier)
            customer_profile = self._profile_manager.get_profile(user_identifier)

            user_memory.chat_memory.add_user_message(user_message)

            conversation_history = self._memory_manager.build_conversation_history(user_memory)

            intent_result = await self._intent_analyzer.analyze_intent(user_message, conversation_history, user_context,
                customer_profile)

            logger.info(f"Intent analysis result: {intent_result}")

            detected_intent = intent_result.get("intent", "general_chat")
            can_reuse_profile = intent_result.get("can_reuse_customer_profile", False)

            selected_service = await self._determine_service(detected_intent, user_message, conversation_history,
                user_context)

            logger.info(f"Selected service: {selected_service['name'] if selected_service else 'None'}")

            booking_data = await self._process_booking_request(detected_intent, user_message, conversation_history,
                selected_service, can_reuse_profile, customer_profile, user_identifier, user_context)

            bot_response = ResponseGenerator.generate_response(detected_intent, selected_service, customer_profile,
                booking_data)

            logger.info(f"Bot response generated: {bot_response[:100]}...")

            user_memory.chat_memory.add_ai_message(bot_response)

            return {"response": bot_response, "action_type": detected_intent, "booking_data": booking_data,
                "selected_service": selected_service["name"] if selected_service else None,
                "customer_profile": customer_profile, "reused_profile": can_reuse_profile}

        except Exception as error:
            logger.error(f"Message processing failed: {error}", exc_info=True)
            return {"response": "Technical difficulties encountered. Please try again.", "action_type": "error",
                "booking_data": None}

    async def _determine_service(self, intent: str, user_message: str, conversation_history: str, user_context: Dict) -> \
    Optional[Dict]:
        selected_service = None

        if intent in ["request_service", "book_additional_service"]:
            selected_service = await self._service_matcher.match_service(user_message, conversation_history)

            if selected_service:
                user_context["pending_service"] = selected_service

        if not selected_service and user_context.get("pending_service"):
            selected_service = user_context["pending_service"]

        return selected_service

    async def _process_booking_request(self, intent: str, user_message: str, conversation_history: str,
            selected_service: Optional[Dict], can_reuse_profile: bool, customer_profile: Dict, user_identifier: str,
            user_context: Dict) -> Optional[Dict]:
        booking_data = None

        if intent == "book_additional_service" and selected_service and can_reuse_profile and customer_profile:
            booking_data = await self._create_repeat_booking(user_message, selected_service, customer_profile)
        elif intent == "provide_booking_details":
            booking_data = await self._create_new_booking(user_message, conversation_history, selected_service)

        if booking_data:
            self._profile_manager.update_profile(user_identifier, booking_data)
            user_context["last_booking"] = booking_data.copy()
            user_context["conversation_state"] = "browsing"

        return booking_data

    async def _create_repeat_booking(self, user_message: str, selected_service: Dict, customer_profile: Dict) -> Dict:
        booking_details = {"customer_name": customer_profile.get("name"), "phone": customer_profile.get("phone"),
            "address": customer_profile.get("address"), "city": customer_profile.get("city", "Bangalore")}

        extracted_date = await self._date_extractor.extract_date(user_message)
        booking_details["preferred_date"] = extracted_date or (datetime.now() + timedelta(days=1)).strftime("%d-%m-%Y")

        booking_details["preferred_time_slot"] = self._get_default_time_slot(selected_service)

        return {"service_id": selected_service["service_id"], "service_name": selected_service["name"],
            **booking_details}

    async def _create_new_booking(self, user_message: str, conversation_history: str,
            selected_service: Optional[Dict]) -> Optional[Dict]:
        if not selected_service:
            return None

        booking_details = await self._booking_extractor.extract_booking_details(user_message, conversation_history)

        required_fields = ["customer_name", "phone", "address"]
        if not all(field in booking_details for field in required_fields):
            return None

        booking_details.setdefault("city", "Bangalore")
        booking_details.setdefault("preferred_date", (datetime.now() + timedelta(days=1)).strftime("%d-%m-%Y"))
        booking_details.setdefault("preferred_time_slot", self._get_default_time_slot(selected_service))

        return {"service_id": selected_service["service_id"], "service_name": selected_service["name"],
            **booking_details}

    def _get_default_time_slot(self, service: Dict) -> str:
        if service["availability"]:
            available_slots = service["availability"][0]["time_slots"]
            return available_slots[0] if available_slots else "09:00-11:00"
        return "09:00-11:00"
