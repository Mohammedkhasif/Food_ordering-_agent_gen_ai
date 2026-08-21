"""Address tools for listing, retrieving, creating, and selecting saved delivery addresses."""

from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from tools.schemas import success_envelope, error_envelope
from services import address_service


def _get_session_and_db(config: RunnableConfig) -> tuple[str, str | None]:
    configurable = config.get("configurable", {}) if config else {}
    session_id = configurable.get("session_id") or configurable.get("thread_id") or "default_session"
    db_path = configurable.get("db_path")
    return session_id, db_path


@tool
def list_saved_addresses_tool(config: RunnableConfig = None) -> dict:
    """Retrieves all saved delivery addresses for the current user session."""
    session_id, db_path = _get_session_and_db(config)
    try:
        addresses = address_service.list_saved_addresses(
            session_id=session_id, db_path=db_path
        )
        return success_envelope(addresses)
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))


@tool
def get_default_address_tool(config: RunnableConfig = None) -> dict:
    """Retrieves the default delivery address for the current user session."""
    session_id, db_path = _get_session_and_db(config)
    try:
        address = address_service.get_default_address(
            session_id=session_id, db_path=db_path
        )
        if not address:
            return error_envelope("ADDRESS_NOT_FOUND", "No default address saved for this session.")
        return success_envelope(address)
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))


@tool
def save_address_tool(
    recipient_name: str,
    phone_number: str,
    address_line: str,
    city: str,
    state: str,
    pincode: str,
    label: str | None = "Home",
    is_default: bool = False,
    config: RunnableConfig = None,
) -> dict:
    """Saves a new delivery address for the current session with validation."""
    session_id, db_path = _get_session_and_db(config)
    try:
        address = address_service.save_address(
            session_id=session_id,
            recipient_name=recipient_name,
            phone_number=phone_number,
            address_line=address_line,
            city=city,
            state=state,
            pincode=pincode,
            label=label,
            is_default=is_default,
            db_path=db_path,
        )
        return success_envelope(address)
    except ValueError as ve:
        return error_envelope("INVALID_ADDRESS", str(ve))
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))


@tool
def set_default_address_tool(
    address_id: int, config: RunnableConfig = None
) -> dict:
    """Sets a previously saved address as the default delivery address."""
    session_id, db_path = _get_session_and_db(config)
    try:
        address = address_service.set_default_address(
            session_id=session_id, address_id=address_id, db_path=db_path
        )
        return success_envelope(address)
    except LookupError as le:
        return error_envelope("ADDRESS_NOT_FOUND", str(le))
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))
