import json
import logging
import os
from datetime import datetime
from typing import Dict, Optional

from config import FilePathConfig

logger = logging.getLogger(__name__)


class BookingManager:
    @staticmethod
    def save_booking(booking_data: Dict) -> Optional[str]:
        try:
            booking_identifier = f"BK{datetime.now().strftime('%Y%m%d%H%M%S')}"

            booking_record = {"booking_id": booking_identifier, "timestamp": datetime.now().isoformat(),
                "status": "confirmed", "extraction_method": "context_aware_ai", **booking_data}

            existing_bookings = BookingManager._load_existing_bookings()
            existing_bookings.append(booking_record)
            BookingManager._persist_bookings(existing_bookings)

            logger.info(f"Booking saved successfully: {booking_identifier}")
            return booking_identifier

        except Exception as error:
            logger.error(f"Failed to save booking: {error}")
            return None

    @staticmethod
    def _load_existing_bookings() -> list:
        bookings_file_path = FilePathConfig.BOOKINGS_FILE

        if os.path.exists(bookings_file_path):
            try:
                with open(bookings_file_path, "r") as file_handle:
                    return json.load(file_handle)
            except json.JSONDecodeError:
                logger.warning("Bookings file corrupted, starting fresh")
                return []
        return []

    @staticmethod
    def _persist_bookings(bookings: list) -> None:
        bookings_file_path = FilePathConfig.BOOKINGS_FILE
        os.makedirs(os.path.dirname(bookings_file_path), exist_ok=True)

        with open(bookings_file_path, "w") as file_handle:
            json.dump(bookings, file_handle, indent=2)
