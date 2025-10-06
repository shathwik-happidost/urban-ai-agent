import json
import logging
from typing import List, Dict, Optional

from langchain_core.documents import Document

from config import FilePathConfig

logger = logging.getLogger(__name__)


class ServiceCatalog:
    def __init__(self):
        self._services: List[Dict] = []
        self._load_services()

    def _load_services(self) -> None:
        try:
            with open(FilePathConfig.SERVICE_DATA_FILE, "r") as file_handle:
                self._services = json.load(file_handle)
            logger.info(f"Loaded {len(self._services)} services from catalog")
        except FileNotFoundError:
            logger.error(f"Service data file not found: {FilePathConfig.SERVICE_DATA_FILE}")
            raise
        except json.JSONDecodeError as error:
            logger.error(f"Invalid JSON in service data file: {error}")
            raise

    def get_service_by_id(self, service_identifier: str) -> Optional[Dict]:
        for service in self._services:
            if service["service_id"] == service_identifier:
                return service
        return None

    def get_all_services(self) -> List[Dict]:
        return self._services

    def get_services_by_category(self, category_name: str) -> List[Dict]:
        matching_services = []
        category_lower = category_name.lower()

        for service in self._services:
            service_category = service['category']['name'].lower()
            if category_lower in service_category or service_category in category_lower:
                matching_services.append(service)

        return matching_services

    def search_services(self, query: str) -> List[Dict]:
        query_lower = query.lower()
        matching_services = []

        for service in self._services:
            if (query_lower in service['name'].lower() or query_lower in service['category'][
                'name'].lower() or query_lower in service['description'].lower()):
                matching_services.append(service)

        return matching_services

    def create_vector_documents(self) -> List[Document]:
        documents = []

        for service in self._services:
            service_content = self._build_service_content(service)
            service_metadata = self._build_service_metadata(service)

            document = Document(page_content=service_content, metadata=service_metadata)
            documents.append(document)

        return documents

    def _build_service_content(self, service: Dict) -> str:
        pricing_rules = [f"{rule['rule_type']}: Rs.{rule['value']} - {rule['notes']}" for rule in
            service['pricing']['rules'] if rule['value']]

        policies = [f"{policy['policy_type']}: {policy['details']}" for policy in service['policies']]

        available_cities = ', '.join([city['city_name'] for city in service['availability']])

        available_time_slots = ', '.join([slot for city in service['availability'] for slot in city['time_slots']])

        tools_required = ', '.join(service['requirements']['tools'])
        materials_required = ', '.join(service['requirements']['materials'])

        content_lines = [f"Service: {service['name']} (ID: {service['service_id']})",
            f"Category: {service['category']['name']} - {service['subcategory']['name']}",
            f"Description: {service['description']}",
            f"Base Price: Rs.{service['pricing']['base_price']} for {service['pricing']['base_duration_minutes']} minutes",
            "", f"Available Cities: {available_cities}", f"Time Slots Available: {available_time_slots}", "",
            f"Tools Required: {tools_required}", f"Materials: {materials_required}", "", "Pricing Options:",
            *pricing_rules, "", "Service Policies:", *policies, "",
            f"Keywords: {service['name'].lower()}, {service['category']['name'].lower()}, {service['subcategory']['name'].lower()}"]

        return "\n".join(content_lines)

    def _build_service_metadata(self, service: Dict) -> Dict:
        cities = ', '.join([city['city_name'] for city in service['availability']])
        time_slots = ', '.join([slot for city in service['availability'] for slot in city['time_slots']])

        return {"service_id": str(service["service_id"]), "name": str(service["name"]),
            "category": str(service["category"]["name"]), "subcategory": str(service["subcategory"]["name"]),
            "price": float(service["pricing"]["base_price"]),
            "duration": int(service["pricing"]["base_duration_minutes"]), "cities_available": cities,
            "time_slots_available": time_slots}

    def get_service_summary(self) -> str:
        service_lines = [f"- {service['name']} (ID: {service['service_id']}) - {service['category']['name']}" for
            service in self._services]
        return "\n".join(service_lines)
