# Store Automation Backend

A Django REST API for managing a retail store's users, inventory, point of sale, customer debt, and manager alerts. The repository contains the backend only; a separate client can use the API.

## Backend stack

- **Python 3.12+** and **Django** provide the application and ORM.
- **Django REST Framework** exposes JSON APIs.
- **PostgreSQL** stores users, products, stock, sales, debts, and notifications.
- **Simple JWT** handles access and refresh tokens.
- **Celery** runs background checks, with **Redis** configured as its broker and result backend.
- **drf-spectacular** provides the OpenAPI schema and Swagger UI.
- **uv** manages dependencies from `pyproject.toml` and `uv.lock`.

## What the API can do

### Accounts and roles

Users sign in with a phone number. Registration, JWT login, token refresh, logout (refresh-token blacklist), and the current-user endpoint are provided. The code defines `manager`, `cashier`, and `user` roles, with manager and cashier permissions applied to store operations.

### Inventory and warehouses

Managers can manage product categories, warehouses, and products. Products have barcodes, cost and sale prices, minimum stock levels, and an optional expiry-date setting. Cashiers can look up active products by name or barcode and see sale prices and stock, but not cost prices.

Stock is tracked per warehouse. Managers can record stock receipts, sales or other stock removals, transfers, and write-offs through stock movements. Movement records are read-only after creation. Expiring products are taken from the earliest-expiring batch first (FEFO). The manager dashboard reports low-stock items and expired or soon-to-expire batches.

### Point of sale

Cashiers and managers can create sales with multiple items and cash, card, or debt payment types. The API calculates line and order totals from current product sale prices, checks stock, and records stock movements. Managers can view all sales; cashiers see their own. Sales can be filtered by warehouse or payment type.

### Customer debt

Debt purchases require a customer and check the customer's debt limit and blocked status. The API tracks the balance and transaction history. Managers can list debtors, search and filter them, and update limits or blocked status. Cashiers can accept partial or full debt payments. A customer endpoint returns their debt profile and recent history.

### Notifications and background checks

Managers can list unread alerts, filter them by severity, and mark them as read. A Celery task checks for low stock, expired or soon-to-expire batches, and customers at their debt limit; it records alerts and blocks customers at their limit. The task is implemented, but this repository does not configure a periodic schedule for it, so it must be invoked or scheduled separately.

## API route overview

All API routes are under `/api/`:

| Area | Base path | Examples |
| --- | --- | --- |
| Authentication | `/api/auth/` | `register/`, `login/`, `token/refresh/`, `logout/`, `me/`, `users/` |
| Inventory | `/api/warehouse/` | `products/`, `categories/`, `warehouses/`, `stocks/`, `batches/`, `movements/`, `dashboard/` |
| Sales | `/api/sales/` | `orders/` |
| Debts | `/api/debtors/` | `manager/list/`, `manager/update/<user_id>/`, `cashier/pay/`, `client/my-debt/` |
| Notifications | `/api/notifications/` | `alerts/`, `alerts/<id>/read/` |

Most routes require an authenticated bearer token. The code applies role-based restrictions to manager and cashier operations; consult the endpoint views and serializers for request fields and validation rules.

## Run locally

1. Install [uv](https://docs.astral.sh/uv/) and Python 3.12 or newer.
2. Install the locked dependencies:

   ```bash
   uv sync
   ```

3. Create a `.env` file in the project root with a Django secret key:

   ```env
   SECRET_KEY=replace-with-a-long-random-secret
   ```

4. Start PostgreSQL and configure the database connection in `config/settings.py` to match your local database. The current settings use a local PostgreSQL database and do not load its connection values from environment variables.
5. Apply migrations and create a manager account:

   ```bash
   uv run python manage.py migrate
   uv run python manage.py createsuperuser
   ```

6. Start the API:

   ```bash
   uv run python manage.py runserver
   ```

The root URL redirects to Swagger UI at `/api/docs/`. The OpenAPI schema is available at `/api/schema/`, and Django admin is at `/admin/`.

To run the background task worker, start Redis and run:

```bash
uv run celery -A config worker --loglevel=info
```

The task is named `notifications.tasks.check_warehouse_and_debts_task`. No periodic task schedule is configured in this repository.

## Project layout

```text
config/         Django settings, URL routing, ASGI/WSGI, and Celery setup
accounts/       Custom phone-number user model, JWT endpoints, and role permissions
warehouse/      Products, categories, warehouses, stock, batches, and movements
sales/          POS orders and order items
debtors/        Customer balances, limits, payments, and debt history
notifications/  Manager alerts and the warehouse/debt check task
```

## Configuration note

Before deploying, move database credentials into environment-based configuration, rotate any credentials that have been committed, and set production values for `SECRET_KEY`, `DEBUG`, and `ALLOWED_HOSTS`. The current settings file has development-oriented values and hard-coded database connection details.
