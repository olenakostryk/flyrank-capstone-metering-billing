from datetime import datetime, timezone


def write_billing_audit(
    tenant_id: int,
    usage_event_id: int,
    cost_nano_usd: int,
) -> None:
    """
    Write a simple audit record for a completed billing event.

    This intentionally runs outside the main request path.
    """

    with open("billing_audit.log", "a", encoding="utf-8") as file:
        timestamp = datetime.now(timezone.utc).isoformat()

        file.write(
            f"{timestamp} "
            f"tenant_id={tenant_id} "
            f"usage_event_id={usage_event_id} "
            f"cost_nano_usd={cost_nano_usd}\n"
        )