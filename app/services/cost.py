from app.core.pricing import (
    CACHED_INPUT_TOKEN_PRICE_NANO_USD_PER_TOKEN,
    INPUT_TOKEN_PRICE_NANO_USD_PER_TOKEN,
    OUTPUT_TOKEN_PRICE_NANO_USD_PER_TOKEN,
)


class CostService:
    """Calculate the cost of billable AI usage."""

    @staticmethod
    def calculate_ai_token_cost(
        *,
        input_tokens: int,
        cached_input_tokens: int,
        output_tokens: int,
        reasoning_tokens: int,
    ) -> int:
        """
        Return the cost in integer nano-USD.

        Cached input tokens are a subset of total input tokens,
        so only non-cached input is charged at the normal input rate.

        Reasoning tokens are charged at the output-token rate.
        """

        # Basic validation.
        if input_tokens < 0:
            raise ValueError("input_tokens cannot be negative")

        if cached_input_tokens < 0:
            raise ValueError(
                "cached_input_tokens cannot be negative"
            )

        if output_tokens < 0:
            raise ValueError("output_tokens cannot be negative")

        if reasoning_tokens < 0:
            raise ValueError(
                "reasoning_tokens cannot be negative"
            )

        if cached_input_tokens > input_tokens:
            raise ValueError(
                "cached_input_tokens cannot exceed input_tokens"
            )

        # Cached tokens are already included in total input.
        fresh_input_tokens = input_tokens - cached_input_tokens

        # Thinking/reasoning tokens are billed as output tokens.
        billable_output_tokens = output_tokens + reasoning_tokens

        input_cost = (
            fresh_input_tokens
            * INPUT_TOKEN_PRICE_NANO_USD_PER_TOKEN
        )

        cached_input_cost = (
            cached_input_tokens
            * CACHED_INPUT_TOKEN_PRICE_NANO_USD_PER_TOKEN
        )

        output_cost = (
            billable_output_tokens
            * OUTPUT_TOKEN_PRICE_NANO_USD_PER_TOKEN
        )

        return (
            input_cost
            + cached_input_cost
            + output_cost
        )