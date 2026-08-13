"""
Home repair specialized handling: distinguishes SAFE BASIC SELF-HELP from
PROFESSIONAL SERVICE REQUIRED, per spec section 11.

Self-help steps here are intentionally conservative and non-electrical.
"""

from typing import List, Optional

from app.utils.enums import ServiceCategory

_SELF_HELP_STEPS = {
    ServiceCategory.AC_SERVICE: [
        "Check the remote/thermostat is set to 'Cool' mode.",
        "Check the temperature is set lower than the current room temperature.",
        "Check the outdoor unit isn't blocked by leaves or dust (don't touch internals).",
        "Check doors and windows in the room are closed.",
    ],
    ServiceCategory.PLUMBER: [
        "Check if the tap washer looks visibly worn (only if easily visible, don't force anything).",
        "Check the shut-off valve under the sink isn't loose.",
    ],
    ServiceCategory.RO_SERVICE: [
        "Check the RO is plugged in and the power indicator light is on.",
        "Check the inlet water supply valve is open.",
    ],
    ServiceCategory.APPLIANCE_REPAIR: [
        "Check the wall switch and socket.",
        "Check if other appliances on the same switchboard work (helps isolate the issue).",
        "Check the circuit breaker/MCB hasn't tripped.",
    ],
}

_NEVER_ELECTRICAL_DISCLAIMER = (
    "For safety, never open the appliance body or touch internal wiring "
    "yourself. If you notice sparks, burning smell, or unusual heat, stop "
    "immediately and book a verified professional."
)


def get_self_help(category: Optional[ServiceCategory]) -> List[str]:
    if category is None or category not in _SELF_HELP_STEPS:
        return []
    steps = list(_SELF_HELP_STEPS[category])
    steps.append(_NEVER_ELECTRICAL_DISCLAIMER)
    return steps
