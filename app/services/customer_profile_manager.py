import logging
from datetime import datetime
from typing import Dict

logger = logging.getLogger(__name__)


class CustomerProfileManager:
    def __init__(self):
        self._profiles: Dict[str, Dict] = {}

    def update_profile(self, user_id: str, booking_data: Dict) -> None:
        """Update customer profile from booking data"""
        if user_id not in self._profiles:
            self._profiles[user_id] = {}

        profile = self._profiles[user_id]
        profile.update({"name": booking_data.get("customer_name"), "phone": booking_data.get("phone"),
            "address": booking_data.get("address"), "city": booking_data.get("city"),
            "last_updated": datetime.now().isoformat()})

        logger.info(f"Updated profile for {user_id}")

    def get_profile(self, user_id: str) -> Dict:
        """Get customer profile by user_id"""
        return self._profiles.get(user_id, {})
