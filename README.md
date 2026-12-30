# TechStore

An Arabic electronics storefront and admin dashboard built with FastAPI, PostgreSQL and vanilla JavaScript. The demo covers a purchase from product search through delivery. All prices are in Egyptian pounds (EGP). Payments are simulated locally.

| Area | What you can try |
| --- | --- |
| Storefront | Search the catalog, filter by category, sort by price and save favorites in the browser. |
| Customer account | Register, sign in, change cart quantities, check out and track orders. |
| Order handling | Simulate a declined or successful payment, review the receipt or cancel an unpaid order. |
| Administration | Edit products, upload photos, check stock levels, manage customer access and record shipment and delivery. |

## How checkout works

The client sends a cart snapshot and a request ID. In one PostgreSQL transaction, the server locks the relevant rows, checks prices and quantities, records each item's name and unit price, deducts stock and clears the cart. Repeating the same checkout request returns the existing receipt. Cancelling a pending order restores the reserved units.

The API checks account roles before allowing admin actions. Passwords use Argon2 and sign-in returns a time-limited bearer token. The web client keeps the token in memory, so refreshing the page requires signing in again.

## Run locally on Windows

Use Python 3.15, PostgreSQL 18 and PowerShell. Run the commands from the repository root.

1. Create a virtual environment and install the dependencies.

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   ```

2. Create a dedicated PostgreSQL role and an empty local database. Skip this part if you already have both.

   ```powershell
   & "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -h 127.0.0.1 -W
   ```

   Run these commands at the `psql` prompt. The password prompt keeps the role password out of command history.

   ```sql
   CREATE ROLE techstore_user LOGIN;
   \password techstore_user
   CREATE DATABASE techstore_db OWNER techstore_user;
   \q
   ```

3. Initialize the database from PowerShell.

   ```powershell
   .\.venv\Scripts\python.exe -m backend.setup_store
   ```

   On first run, enter the role and database above. The setup checks the connection, generates a signing secret and writes `backend/.env`. Existing configuration is preserved. Six sample products are inserted only if both catalog tables are empty. For custom database settings, use `backend/.env.example` as a guide and supply a unique random signing secret.

4. Create a separate admin account with a password of 15 to 128 characters. Then start the server.

   ```powershell
   .\.venv\Scripts\python.exe -m backend.create_admin --email admin@example.com
   .\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```

| Local page | Address |
| --- | --- |
| Shop | [Open the storefront](http://127.0.0.1:8000/shop) |
| Admin | [Open the dashboard](http://127.0.0.1:8000/admin) |
| API reference | [Explore the API](http://127.0.0.1:8000/docs) |

## Try the demo

1. Register a customer account in the shop. Use a different email from the admin account.
2. Add two Gaming Mouse units. In a fresh catalog the total is 1,500 EGP.
3. Confirm the order and try a declined payment. The order stays pending.
4. Approve the simulated payment for the same order. Check the receipt under your orders.
5. In a separate tab, sign into the dashboard as the admin and mark the order shipped, then delivered. Reopen the customer's order to see the status history.

## Repository notes

- `backend/` contains the API, database initialization scripts and admin interface.
- `frontend/store/` contains the responsive storefront and product illustrations. You can replace drawings with your own photos in the dashboard.
- Local photos, uploads, virtual environments, backup files, passwords and database contents are excluded from version control. Keep local secrets private.
- This is a development demo. It does not collect card details or process real payments.
