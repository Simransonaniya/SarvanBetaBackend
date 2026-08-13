"""
Small, reusable validation helpers. Pydantic handles most shape/type
validation automatically via schemas; this file is for the extra business
rules that don't fit neatly into a field type (e.g. message length caps).
"""

from fastapi import HTTPException, status

from app.core.config import get_settings


def validate_message_length(message: str) -> None:
    settings = get_settings()
    if len(message) > settings.MAX_MESSAGE_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Message too long ({len(message)} chars). "
                f"Maximum allowed is {settings.MAX_MESSAGE_LENGTH}."
            ),
        )
    if not message or not message.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message cannot be empty.",
        )


def validate_lat_lng(latitude: float, longitude: float) -> None:
    if not (-90.0 <= latitude <= 90.0):
        raise HTTPException(status_code=422, detail="latitude must be between -90 and 90")
    if not (-180.0 <= longitude <= 180.0):
        raise HTTPException(status_code=422, detail="longitude must be between -180 and 180")
