# FlyRank Usage Metering & Billing Engine

A small FastAPI + PostgreSQL service that demonstrates usage metering,
monthly quota enforcement, AI token cost calculation, Stripe test-mode
subscriptions, webhook synchronization, and idempotency.

## Architecture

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
  |
  +--> GET /usage
  |
  +--> POST /checkout
          |
          +--> Stripe Checkout
                  |
                  +--> signed webhook
                          |
                          +--> /webhooks/stripe
                                  |
                                  +--> signature verification
                                  +--> duplicate-event protection
                                  +--> subscription synchronization

PostgreSQL stores tenants, plans, subscriptions,
usage events, and processed Stripe webhook events.

## Requirements

- Python 3.12+
- Docker
- Docker Compose
- Stripe CLI

## Setup

Create the virtual environment:

```bash
python -m venv venv
source venv/bin/activate