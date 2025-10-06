import json
import logging
import os
from typing import List, Dict, Optional

from langchain_core.tools import tool

from config import FilePathConfig

logger = logging.getLogger(__name__)


class ServiceDataManager:
    _services: Optional[List[Dict]] = None

    @classmethod
    def load_services(cls) -> List[Dict]:
        if cls._services is None:
            try:
                with open(FilePathConfig.SERVICE_DATA_FILE, 'r') as f:
                    cls._services = json.load(f)
                logger.info(f"Loaded {len(cls._services)} services")
            except Exception as error:
                logger.error(f"Failed to load services: {error}")
                cls._services = []
        return cls._services


@tool
def search_services(query: str) -> str:
    """
    Search for services based on user query. This tool searches through all available
    services and returns matching results. Use this when user asks about services,
    needs something specific, or wants to browse options.

    Args:
        query: User's search query describing what they need

    Returns:
        Formatted list of matching services with details including add-ons
    """
    services = ServiceDataManager.load_services()
    query_lower = query.lower()

    matching_services = []
    for service in services:
        service_text = f"{service['name']} {service['description']} {service['category']['name']} {service['subcategory']['name']}".lower()
        if any(word in service_text for word in query_lower.split()):
            matching_services.append(service)

    if not matching_services:
        return "No services found matching your query. Please try a different search term."

    result_lines = [f"Found {len(matching_services)} service(s):\n"]
    for idx, service in enumerate(matching_services[:5], 1):
        cities = ', '.join([city['city_name'] for city in service['availability']])

        # Display pricing rules (add-ons)
        pricing_info = f"Rs.{service['pricing']['base_price']}"
        rules = service['pricing'].get('rules', [])

        # Check if there are add-ons/extra charges
        has_addons = any(rule['rule_type'] in ['HOURLY', 'PARTS', 'ADDON', 'EXTRA'] for rule in rules)

        result_lines.append(f"{idx}. {service['name']}\n"
                            f"   ID: {service['service_id']}\n"
                            f"   Category: {service['category']['name']}\n"
                            f"   Base Price: {pricing_info} for {service['pricing']['base_duration_minutes']} min\n")

        # Show add-ons if available
        if has_addons:
            result_lines.append("   📦 Available Add-ons/Extra Charges:")
            for rule in rules:
                if rule['rule_type'] in ['HOURLY', 'PARTS', 'ADDON', 'EXTRA']:
                    if rule.get('value'):
                        result_lines.append(f"      • {rule['notes']}: Rs.{rule['value']}")
                    else:
                        result_lines.append(f"      • {rule['notes']}: As per requirement")

        result_lines.append(f"   Available in: {cities}\n   Description: {service['description']}\n")

    return "\n".join(result_lines)


@tool
def get_service_details(service_id: str) -> str:
    """
    Get complete details for a specific service by its ID. Use this when you need
    full information about a service including pricing, add-ons, availability, and policies.
    This will show ALL available options and extra charges for the service.

    Args:
        service_id: The service ID (e.g., 'srv_1001')

    Returns:
        Complete service information with all add-ons and pricing rules
    """
    services = ServiceDataManager.load_services()

    service = next((s for s in services if s['service_id'] == service_id), None)

    if not service:
        return f"Service with ID {service_id} not found."

    cities = ', '.join([city['city_name'] for city in service['availability']])
    time_slots = ', '.join(service['availability'][0]['time_slots'] if service['availability'] else [])

    # Enhanced pricing section with clear categorization
    details = [f"🔧 Service: {service['name']}", f"🆔 ID: {service['service_id']}",
        f"📂 Category: {service['category']['name']} > {service['subcategory']['name']}",
        f"📝 Description: {service['description']}", f"\n💰 PRICING DETAILS:",
        f"  Base Price: Rs.{service['pricing']['base_price']} (for {service['pricing']['base_duration_minutes']} minutes)"]

    # Separate pricing rules by type
    rules = service['pricing'].get('rules', [])

    # Base/Fixed charges
    fixed_rules = [r for r in rules if r['rule_type'] == 'FIXED']
    if fixed_rules:
        details.append("\n  ✓ Fixed Charges:")
        for rule in fixed_rules:
            if rule.get('value'):
                details.append(f"    • Rs.{rule['value']} - {rule['notes']}")

    # Hourly charges
    hourly_rules = [r for r in rules if r['rule_type'] == 'HOURLY']
    if hourly_rules:
        details.append("\n  ⏰ Hourly Charges:")
        for rule in hourly_rules:
            if rule.get('value'):
                details.append(f"    • Rs.{rule['value']}/hour - {rule['notes']}")

    # Parts and materials
    parts_rules = [r for r in rules if r['rule_type'] == 'PARTS']
    if parts_rules:
        details.append("\n  🔩 Parts & Materials:")
        for rule in parts_rules:
            if rule.get('value'):
                details.append(f"    • Rs.{rule['value']} - {rule['notes']}")
            else:
                details.append(f"    • {rule['notes']} (charged as per actual)")

    # Add-ons and extras
    addon_rules = [r for r in rules if r['rule_type'] in ['ADDON', 'EXTRA', 'ADDITIONAL']]
    if addon_rules:
        details.append("\n  📦 Available Add-ons:")
        for rule in addon_rules:
            if rule.get('value'):
                details.append(f"    • Rs.{rule['value']} - {rule['notes']}")
            else:
                details.append(f"    • {rule['notes']}")

    # Requirements section
    if service.get('requirements'):
        req = service['requirements']
        if req.get('tools') or req.get('materials'):
            details.append("\n🛠️ REQUIREMENTS:")
            if req.get('tools'):
                details.append(f"  Tools: {', '.join(req['tools'])}")
            if req.get('materials'):
                details.append(f"  Materials: {', '.join(req['materials'])}")

    # Availability
    details.extend([f"\n📍 AVAILABILITY:", f"  Cities: {cities}", f"  Time Slots: {time_slots}"])

    # Policies
    if service.get('policies'):
        details.append("\n📋 POLICIES:")
        for policy in service['policies']:
            details.append(f"  • {policy['policy_type']}: {policy['details']}")

    return "\n".join(details)


@tool
def list_all_services() -> str:
    """
    Get a complete list of all available services with basic information.
    Use this when user wants to browse all options or see what's available.

    Returns:
        List of all services grouped by category
    """
    services = ServiceDataManager.load_services()

    categories = {}
    for service in services:
        cat_name = service['category']['name']
        if cat_name not in categories:
            categories[cat_name] = []
        categories[cat_name].append(service)

    result_lines = ["Available Services by Category:\n"]
    for category, cat_services in categories.items():
        result_lines.append(f"\n{category}:")
        for service in cat_services:
            # Check for add-ons
            has_addons = any(rule['rule_type'] in ['HOURLY', 'PARTS', 'ADDON', 'EXTRA'] for rule in
                             service['pricing'].get('rules', []))
            addon_indicator = " 📦" if has_addons else ""

            result_lines.append(
                f"  - {service['name']} (ID: {service['service_id']}) - Rs.{service['pricing']['base_price']}{addon_indicator}")

    result_lines.append("\n📦 = Service has add-ons/extra charges available")
    return "\n".join(result_lines)


@tool
def save_booking(service_id: str, customer_name: str, phone: str, address: str, city: str, preferred_date: str,
        preferred_time_slot: str, user_id: str) -> str:
    """
    Save a booking for a service. Use this only after confirming all required details
    with the customer. All parameters are mandatory.

    Args:
        service_id: Service ID (e.g., 'srv_1001')
        customer_name: Customer's full name
        phone: 10-digit phone number
        address: Complete address
        city: City name
        preferred_date: Date in DD-MM-YYYY format
        preferred_time_slot: Time slot (e.g., '10:00-12:00')
        user_id: User identifier (WebSocket client ID)

    Returns:
        Booking confirmation with booking ID
    """
    from datetime import datetime

    services = ServiceDataManager.load_services()
    service = next((s for s in services if s['service_id'] == service_id), None)

    if not service:
        return f"Error: Service {service_id} not found"

    booking_id = f"BK{datetime.now().strftime('%Y%m%d%H%M%S')}"

    booking_record = {"booking_id": booking_id, "user_id": user_id, "service_id": service_id,
        "service_name": service['name'], "customer_name": customer_name, "phone": phone, "address": address,
        "city": city, "preferred_date": preferred_date, "preferred_time_slot": preferred_time_slot,
        "timestamp": datetime.now().isoformat(), "status": "confirmed"}

    try:
        bookings_file = FilePathConfig.BOOKINGS_FILE
        os.makedirs(os.path.dirname(bookings_file), exist_ok=True)

        if os.path.exists(bookings_file):
            with open(bookings_file, 'r') as f:
                bookings = json.load(f)
        else:
            bookings = []

        bookings.append(booking_record)

        with open(bookings_file, 'w') as f:
            json.dump(bookings, f, indent=2)

        logger.info(f"Booking saved: {booking_id} for user {user_id}")

        # Check if service has add-ons to mention in confirmation
        rules = service['pricing'].get('rules', [])
        has_extra_charges = any(rule['rule_type'] in ['HOURLY', 'PARTS', 'ADDON', 'EXTRA'] for rule in rules)

        response = f"""✅ BOOKING CONFIRMED!

📋 Booking Details:
   • Booking ID: {booking_id}
   • Service: {service['name']}
   • Date: {preferred_date}
   • Time: {preferred_time_slot}
   • Location: {address}, {city}
   • Contact: {phone}
   • Base Price: Rs.{service['pricing']['base_price']}"""

        if has_extra_charges:
            response += "\n\n⚠️ Note: Additional charges may apply for extra time, parts, or add-ons as discussed."

        response += "\n\nYour booking is confirmed and will be processed shortly.\nThank you for choosing UrbanBot! 🎉"

        return response

    except Exception as error:
        logger.error(f"Booking save failed: {error}")
        return f"Error saving booking: {str(error)}"


@tool
def get_user_bookings(user_id: str) -> str:
    """
    Get all bookings for a specific user. Use this when user asks to see their bookings,
    booking history, or wants to check their orders. ALWAYS use the user_id from state.
    NEVER ask the user for their booking ID or user ID.

    Args:
        user_id: The user's identifier (WebSocket client ID)

    Returns:
        Formatted list of user's bookings or appropriate message
    """
    try:
        bookings_file = FilePathConfig.BOOKINGS_FILE

        if not os.path.exists(bookings_file):
            return "📭 You don't have any bookings yet. Would you like to book a service?"

        with open(bookings_file, 'r') as f:
            all_bookings = json.load(f)

        user_bookings = [booking for booking in all_bookings if booking.get("user_id") == user_id]

        if not user_bookings:
            return "📭 You don't have any bookings yet. Would you like to book a service?"

        user_bookings.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

        result_lines = [f"📚 Your Booking History ({len(user_bookings)} booking{'s' if len(user_bookings) > 1 else ''})",
            "=" * 50, ""]

        for idx, booking in enumerate(user_bookings, 1):
            status_emoji = {"confirmed": "✅", "pending": "⏳", "completed": "✔️", "cancelled": "❌"}.get(
                booking.get("status", "confirmed"), "•")

            timestamp = booking.get("timestamp", "")[:10]

            result_lines.extend([f"{idx}. {status_emoji} {booking.get('service_name', 'Unknown Service')}",
                f"   🆔 Booking ID: {booking.get('booking_id', 'N/A')}",
                f"   📅 Scheduled: {booking.get('preferred_date', 'N/A')} at {booking.get('preferred_time_slot', 'N/A')}",
                f"   📍 Location: {booking.get('address', 'N/A')}, {booking.get('city', 'N/A')}",
                f"   📞 Contact: {booking.get('phone', 'N/A')}",
                f"   📊 Status: {booking.get('status', 'confirmed').upper()}", f"   🕐 Booked on: {timestamp}", ""])

        result_lines.append("💡 Need help with any booking? Just let me know!")

        return "\n".join(result_lines)

    except json.JSONDecodeError as error:
        logger.error(f"Invalid JSON in bookings file: {error}")
        return "⚠️ There was an issue reading your bookings. Please contact support."
    except Exception as error:
        logger.error(f"Failed to retrieve bookings: {error}")
        return "⚠️ Unable to retrieve bookings at the moment. Please try again later."


URBAN_BOT_TOOLS = [search_services, get_service_details, list_all_services, save_booking, get_user_bookings]
