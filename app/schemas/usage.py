from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    """
    Data required to record one billable action.
    """

    # The type of usage we are recording.
    # For now this will be either API_CALL or AI_TOKENS.
    usage_type: str = Field(
        description="Type of billable usage."
    )

    # Quantity must be greater than zero.
    quantity: int = Field(
        gt=0,
        description="Amount of usage to record."
    )

    # Token fields are optional because API_CALL requests
    # do not need token information.
    input_tokens: int = Field(
        default=0,
        ge=0,
    )

    cached_input_tokens: int = Field(
        default=0,
        ge=0,
    )

    output_tokens: int = Field(
        default=0,
        ge=0,
    )

    reasoning_tokens: int = Field(
        default=0,
        ge=0,
    )


class GenerateResponse(BaseModel):
    """
    Response returned after recording billable usage.
    """

    usage_event_id: int
    status: str
    created: bool
    cost_nano_usd: int

class UsageSummaryResponse(BaseModel):
    """
    Monthly usage summary for one tenant.
    """

    period: str

    api_calls_used: int
    api_calls_limit: int

    ai_tokens_used: int
    ai_tokens_limit: int

    cost_nano_usd: int

class CheckoutResponse(BaseModel):
    """
    Stripe Checkout session information returned to the client.
    """

    checkout_url: str
    session_id: str