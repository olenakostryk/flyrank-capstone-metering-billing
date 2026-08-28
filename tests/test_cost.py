from app.services.cost import CostService


def test_ai_token_cost_with_cached_input():
    """
    800 fresh input tokens
    200 cached input tokens
    500 output tokens
    """

    result = CostService.calculate_ai_token_cost(
        input_tokens=1_000,
        cached_input_tokens=200,
        output_tokens=500,
        reasoning_tokens=0,
    )

    expected = (
        800 * 300
        + 200 * 30
        + 500 * 2_500
    )

    assert result == expected


def test_reasoning_tokens_use_output_price():
    """
    Reasoning tokens are billed at the output-token price.
    """

    result = CostService.calculate_ai_token_cost(
        input_tokens=0,
        cached_input_tokens=0,
        output_tokens=500,
        reasoning_tokens=100,
    )

    expected = (
        600 * 2_500
    )

    assert result == expected


def test_cached_tokens_cannot_exceed_input_tokens():
    """
    Cached input is part of total input and therefore
    cannot be greater than total input.
    """

    try:
        CostService.calculate_ai_token_cost(
            input_tokens=100,
            cached_input_tokens=101,
            output_tokens=0,
            reasoning_tokens=0,
        )
    except ValueError as error:
        assert str(error) == (
            "cached_input_tokens cannot exceed input_tokens"
        )
    else:
        raise AssertionError("Expected ValueError")