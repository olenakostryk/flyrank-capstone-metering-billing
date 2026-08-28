"""
Pinned pricing configuration for Gemini 2.5 Flash.

Prices are based on the Gemini API Standard paid-tier pricing
documented by Google.

We store prices as integer nano-USD per token so that all
money calculations avoid floating-point arithmetic.
"""

# Gemini 2.5 Flash Standard pricing:
#
# Input:       $0.30 / 1,000,000 tokens
# Cached input: $0.03 / 1,000,000 tokens
# Output:      $2.50 / 1,000,000 tokens
#
# 1 USD = 1,000,000,000 nano-USD.

INPUT_TOKEN_PRICE_NANO_USD_PER_TOKEN = 300
CACHED_INPUT_TOKEN_PRICE_NANO_USD_PER_TOKEN = 30
OUTPUT_TOKEN_PRICE_NANO_USD_PER_TOKEN = 2_500