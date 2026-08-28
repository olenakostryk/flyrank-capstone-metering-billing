# FlyRank Usage Metering & Billing Engine

A small FastAPI + PostgreSQL service demonstrating usage metering,
monthly quota enforcement, AI-token cost calculation, Stripe test-mode
subscriptions, webhook synchronization, idempotency, and a background
billing-audit task.

## Architecture

```text
Client
  |
  +--> POST /generate
  |       |
  |       +--> BillingService
  |              |
  |              +--> idempotency check
  |              +--> quota check
  |              +--> usage event
  |              +--> cost calculation
  |              +--> background audit task
  |
  +--> GET /usage
  |
  +--> POST /checkout
          |
          +--> Stripe Checkout
                  |
                  +--> signed webhook
                          |
                          +--> POST /webhooks/stripe
                                  |
                                  +--> verify signature
                                  +--> deduplicate event
                                  +--> synchronize subscription