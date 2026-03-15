# SaaS Subscription Billing Backend

A complete subscription billing backend system built with Django, Django REST Framework, Celery, Redis, PostgreSQL, and Stripe.

## Features
- **User Authentication**: JWT-based login, Registration, and User Profile.
- **Subscription Plans**: Monthly and Yearly tiers integrated with Stripe API.
- **Billing History**: Store an internal record of user invoices based on Stripe receipts.
- **Stripe Webhooks**: Automatically sync Stripe state (`checkout.session.completed`, `invoice.payment_succeeded`, etc.) with the application database.
- **Background Jobs**: Asynchronous handling of payment failures and cancellation emails via Celery + Redis.
- **Dockerized**: Fully containerized with `docker-compose`.

## Requirements
- Docker & Docker Compose
- Or Python 3.11+, Redis Server, PostgreSQL

## Quick Start (Docker)
1. Add your Stripe API Keys to the `.env` file:
   ```env
   STRIPE_SECRET_KEY=sk_test_...
   STRIPE_WEBHOOK_SECRET=whsec_...
   ```
2. Build and start the containers:
   ```bash
   docker-compose up --build
   ```
3. Run database migrations inside the web container:
   ```bash
   docker-compose exec web python manage.py migrate
   ```
4. Access the API at `http://localhost:8000/`.

## Running Locally (Without Docker)
1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: .\venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Setup a local Postgres database and Redis instance, and update `.env` accordingly.
3. Migrate and Run:
   ```bash
   python manage.py migrate
   python manage.py runserver
   ```
4. Start Celery Worker (In a separate terminal):
   ```bash
   celery -A backend worker -l info
   ```

## Running Tests
Run `pytest` to execute unit tests.
```bash
pytest
```
