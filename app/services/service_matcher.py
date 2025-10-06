import json
import logging
from typing import Optional, Dict

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from app.services.service_catalog import ServiceCatalog

logger = logging.getLogger(__name__)


class ServiceMatcher:
    def __init__(self, llm: ChatOpenAI, service_catalog: ServiceCatalog):
        self._llm = llm
        self._service_catalog = service_catalog

    async def match_service(self, user_message: str, conversation_history: str) -> Optional[Dict]:
        try:
            services_summary = self._service_catalog.get_service_summary()

            matching_prompt = self._create_matching_prompt()
            chain = matching_prompt | self._llm | StrOutputParser()

            llm_response = chain.invoke(
                {"services_text": services_summary, "conversation_history": conversation_history,
                    "message": user_message})

            match_result = self._parse_match_response(llm_response)

            if match_result and match_result.get("service_id") and match_result.get("confidence") != "none":
                service = self._service_catalog.get_service_by_id(match_result["service_id"])
                if service:
                    logger.info(f"Matched service: {service['name']}")
                    return service

            return None

        except Exception as error:
            logger.error(f"Service matching failed: {error}")
            return None

    def _create_matching_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_template("""
You are a service matcher.

AVAILABLE SERVICES:
{services_text}

CONVERSATION:
{conversation_history}

CURRENT MESSAGE:
{message}

TASK: Match user request to specific service if clearly mentioned.

RESPONSE FORMAT (JSON only):
{{
    "service_id": "service_id or null",
    "service_name": "service name or null",
    "confidence": "high/medium/low/none"
}}
""")

    def _parse_match_response(self, response: str) -> Optional[Dict]:
        try:
            cleaned_response = response.strip()
            if cleaned_response.startswith('```json'):
                cleaned_response = cleaned_response.replace('``````', '').strip()
            return json.loads(cleaned_response)
        except json.JSONDecodeError:
            return None
