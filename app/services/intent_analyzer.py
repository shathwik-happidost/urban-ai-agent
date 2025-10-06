import json
import logging
from typing import Dict

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

logger = logging.getLogger(__name__)


class IntentAnalyzer:
    def __init__(self, llm: ChatOpenAI):
        self._llm = llm

    async def analyze_intent(self, user_message: str, conversation_history: str, user_context: Dict,
                             customer_profile: Dict) -> Dict:
        try:
            context_summary = self._build_context_summary(user_context, customer_profile)

            intent_prompt = self._create_intent_prompt()
            chain = intent_prompt | self._llm | StrOutputParser()

            llm_response = chain.invoke(
                {"context_summary": context_summary, "conversation_history": conversation_history,
                 "message": user_message})

            print(f"LLM RESPONSE: {llm_response}")

            return self._parse_json_response(llm_response, self._get_default_intent())

        except Exception as error:
            logger.error(f"Intent analysis failed: {error}")
            return self._get_default_intent()

    def _build_context_summary(self, user_context: Dict, customer_profile: Dict) -> str:
        profile_json = json.dumps(customer_profile, indent=2) if customer_profile else "No previous information"
        last_booking_json = json.dumps(user_context.get("last_booking"), indent=2) if user_context.get(
            "last_booking") else "None"

        return f"""
CUSTOMER PROFILE: {profile_json}
CONVERSATION STATE: {user_context.get("conversation_state", "browsing")}
LAST BOOKING: {last_booking_json}
"""

    def _create_intent_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_template("""
You are a conversation analyst.

CUSTOMER CONTEXT:
{context_summary}

CONVERSATION HISTORY:
{conversation_history}

CURRENT MESSAGE:
{message}

TASK: Analyze user intent.

INTENT CATEGORIES:
1. browse_services - User wants to see available services
2. request_service - User wants to book a specific service
3. provide_booking_details - User is providing personal details
4. book_additional_service - Existing customer books another service
5. confirm_booking - User confirming booking
6. general_chat - General conversation
7. request_info - User wants service information

RULES:
- If customer has previous bookings and wants another service -> book_additional_service
- If user provides full details -> provide_booking_details
- If user mentions service without details -> request_service
- If user asks about services -> browse_services

RESPONSE FORMAT (JSON only):
{{
    "intent": "intent_category",
    "service_mentioned": "service name or null",
    "can_reuse_customer_profile": true/false,
    "wants_different_date": true/false,
    "confidence": "high/medium/low"
}}
""")

    def _parse_json_response(self, response: str, default_value: Dict) -> Dict:
        try:
            cleaned_response = response.strip()
            if cleaned_response.startswith('```json'):
                cleaned_response = cleaned_response[len('```json'):].strip()
            if cleaned_response.endswith('```'):
                cleaned_response = cleaned_response[:-3].strip()
            return json.loads(cleaned_response)
        except json.JSONDecodeError as error:
            logger.error(f"JSON parsing failed: {error}")
            return default_value

    def _get_default_intent(self) -> Dict:
        return {"intent": "general_chat", "confidence": "low", "can_reuse_customer_profile": False,
                "wants_different_date": False}
