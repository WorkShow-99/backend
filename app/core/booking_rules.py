# # # app/core/booking_rules.py  (replaces my earlier version)
# # # Single source of truth for what an admin may do to a booking.
# # # Used by the API schema (so the UI gets `allowed_transitions`) AND by the
# # # PATCH endpoint (so the server enforces the same rules).
# # #
# # #   status      scheduled time   admin can move it to
# # #   ---------   --------------   --------------------
# # #   pending     future           confirmed | rejected
# # #   rejected    future           pending   | confirmed
# # #   confirmed   future           cancelled
# # #   confirmed   started/passed   done
# # #   anything else (cancelled, expired, over, done), or a pending/rejected
# # #   booking whose time has passed  -> locked

# # from datetime import datetime, timezone

# # TERMINAL_STATUSES = {"cancelled", "expired", "over", "done"}


# # def _aware(value: datetime) -> datetime:
# #     return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


# # def allowed_transitions_for(
# #     status: str,
# #     requested_start_at: datetime,
# #     now: datetime | None = None,
# # ) -> list[str]:
# #     now = now or datetime.now(timezone.utc)
# #     started = _aware(requested_start_at) <= now

# #     if status == "pending":
# #         return [] if started else ["confirmed", "rejected"]
# #     if status == "rejected":
# #         return [] if started else ["pending", "confirmed"]
# #     if status == "confirmed":
# #         return ["done"] if started else ["cancelled"]
# #     return []


# # def edit_lock_reason(
# #     status: str,
# #     requested_start_at: datetime,
# #     now: datetime | None = None,
# # ) -> str | None:
# #     """Human-readable reason a booking can't be edited (None if it can)."""
# #     if allowed_transitions_for(status, requested_start_at, now):
# #         return None
# #     if status in TERMINAL_STATUSES:
# #         return f"{status.capitalize()} bookings can no longer be edited."
# #     return "The scheduled time has passed, so this booking can no longer be edited."

# # app/core/booking_rules.py  (replaces the previous version; adds can_edit_details)
# #
# #   status      scheduled time   status can move to      details editable?
# #   ---------   --------------   --------------------    -----------------
# #   pending     future           confirmed | rejected    yes
# #   rejected    future           pending   | confirmed   yes
# #   confirmed   future           cancelled               yes
# #   confirmed   started/passed   done                    no (status only)
# #   cancelled / expired / over / done                    locked
# #   pending / rejected whose time has passed             locked

# from datetime import datetime, timezone

# from sqlalchemy.orm import Session

# # Truly final: nothing can bring these back.
# TERMINAL_STATUSES = {"expired", "over", "done"}
# DETAIL_EDITABLE_STATUSES = {"pending", "rejected", "confirmed", "cancelled"}


# def _aware(value: datetime) -> datetime:
#     return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


# def allowed_transitions_for(
#     status: str,
#     requested_start_at: datetime,
#     now: datetime | None = None,
# ) -> list[str]:
#     now = now or datetime.now(timezone.utc)
#     started = _aware(requested_start_at) <= now

#     if status == "pending":
#         return [] if started else ["confirmed", "rejected"]
#     if status == "rejected":
#         return [] if started else ["pending", "confirmed"]
#     if status == "cancelled":  # revive, but only while the time is still in the future
#         return [] if started else ["pending", "confirmed"]
#     if status == "confirmed":
#         return ["done", "cancelled"] if started else ["rejected", "cancelled"]
#     return []


# def can_edit_details(status: str, requested_start_at: datetime, now: datetime | None = None) -> bool:
#     now = now or datetime.now(timezone.utc)
#     return status in DETAIL_EDITABLE_STATUSES and _aware(requested_start_at) > now


# def edit_lock_reason(status: str, requested_start_at: datetime, now: datetime | None = None) -> str | None:
#     if allowed_transitions_for(status, requested_start_at, now):
#         return None
#     if status in TERMINAL_STATUSES:
#         return f"{status.capitalize()} bookings can no longer be edited."
#     return "The scheduled time has passed, so this booking can no longer be edited."


from datetime import datetime, timezone

# Truly final: nothing can bring these back.
TERMINAL_STATUSES = {"expired", "over", "done"}
DETAIL_EDITABLE_STATUSES = {"pending", "rejected", "confirmed", "cancelled"}


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def allowed_transitions_for(
    status: str,
    requested_start_at: datetime,
    now: datetime | None = None,
) -> list[str]:
    now = now or datetime.now(timezone.utc)
    started = _aware(requested_start_at) <= now

    if status == "pending":
        return [] if started else ["confirmed", "rejected"]
    if status == "rejected":
        return [] if started else ["pending", "confirmed"]
    if status == "cancelled":  # revive, but only while the time is still in the future
        return [] if started else ["pending", "confirmed"]
    if status == "confirmed":
        return ["done", "cancelled"] if started else ["rejected", "cancelled"]
    return []


def can_edit_details(status: str, requested_start_at: datetime, now: datetime | None = None) -> bool:
    now = now or datetime.now(timezone.utc)
    return status in DETAIL_EDITABLE_STATUSES and _aware(requested_start_at) > now


def edit_lock_reason(status: str, requested_start_at: datetime, now: datetime | None = None) -> str | None:
    if allowed_transitions_for(status, requested_start_at, now):
        return None
    if status in TERMINAL_STATUSES:
        return f"{status.capitalize()} bookings can no longer be edited."
    return "The scheduled time has passed, so this booking can no longer be edited."