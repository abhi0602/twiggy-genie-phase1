# Twiggy Genie

**Order food from any AI assistant using natural language and MCP.**

Twiggy Genie is an AI-powered food-ordering application. A LangGraph agent uses authenticated MCP tools to search restaurants, retrieve menus, manage carts, preview orders, and handle order operations.

## Live Demo

- **Frontend:** https://twiggy-genie-frontend-iota.vercel.app
- **Backend API:** https://twiggy-genie-phase1.onrender.com
- **Health Check:** https://twiggy-genie-phase1.onrender.com/health
- **MCP Endpoint:** https://twiggy-genie-phase1.onrender.com/mcp/

## Features

- Natural-language food-ordering assistant.
- User signup and login with password hashing.
- Authenticated, user-specific sessions.
- Restaurant search by city, diet, and budget.
- Restaurant menu retrieval.
- Add items to cart and view cart.
- Save delivery location.
- Order preview with total and estimated delivery time.
- Explicit confirmation before placing an order.
- Order tracking and cancellation endpoints.
- Eight authenticated MCP tools.

## MCP Tools

The authenticated MCP server exposes these eight tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js, React, TypeScript |
| Backend | FastAPI, Python |
| AI Agent | LangGraph, Google Gemini |
| Tool Integration | MCP, Streamable HTTP |
| Database | Neon PostgreSQL, SQLAlchemy |
| Backend Hosting | Render |
| Frontend Hosting | Vercel |

## Dataset

- 120 restaurants
- 3,000 dishes
- 40 supported intents

Restaurant and menu descriptions are treated as untrusted input.

## Project Structure

```text
twiggy-genie-phase1/
├── backend/
│   ├── app/
│   │   ├── agent.py
│   │   ├── main.py
│   │   ├── mcp_server.py
│   │   ├── models/
│   │   ├── routers/
│   │   ├── schemas/
│   │   └── services/
│   ├── scripts/
│   ├── tests/
│   ├── .env.example
│   └── requirements.txt
├── data/
│   ├── restaurants.json
│   └── dishes.json
└── frontend/
    ├── src/
    └── package.json
```

## Local Setup

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Configure `backend/.env`:

```env
DATABASE_URL=sqlite:///./twiggy_genie.db
GOOGLE_API_KEY=your_google_api_key
FRONTEND_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

For PostgreSQL, use a suitable `postgresql+psycopg://` connection URL.

Seed an empty database:

```bash
PYTHONPATH=. python -m scripts.seed_database
```

Run tests:

```bash
PYTHONPATH=. pytest -q
```

Start backend:

```bash
uvicorn app.main:app --reload --port 8000
```

### Frontend

Open another terminal:

```bash
cd frontend
npm install
```

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

Start frontend:

```bash
npm run dev
```

Open http://localhost:3000.

## API and MCP

The backend provides endpoints for:

- User signup: `POST /api/auth/signup`
- User login: `POST /api/auth/login`
- Evaluation token creation: `POST /api/eval/token`
- Restaurant search: `POST /api/restaurants/search`
- Menu retrieval: `POST /api/restaurants/menu`
- Cart add/view: `/api/cart/add`, `/api/cart/view`
- Delivery location: `PUT /api/profile/location`
- Order preview: `POST /api/order/preview`
- Order placement: `POST /api/order/place`
- Order tracking: `GET /api/orders/{order_id}/track`
- Order cancellation: `POST /api/orders/{order_id}/cancel`

The MCP server is mounted at `/mcp/` and exposes eight tools backed by the commerce services.

## Security

- Bearer-token authentication.
- Passwords are stored as PBKDF2-HMAC-SHA256 hashes, not plaintext.
- Only authentication token hashes are stored in the database.
- User-specific operations are scoped to the authenticated user.
- Restaurant and menu content is treated as untrusted data.
- Order placement requires explicit confirmation in the current user message.
- Additional confirmation is required for high-value orders.

Never commit `.env`, `.env.local`, API keys, or database passwords.

## Verification

The local backend test suite previously completed with **67 passing tests**.

Production smoke testing verified user signup, login, session creation, delivery-location saving, restaurant search, menu retrieval, cart operations, order preview, and the explicit order-confirmation check.

The production test intentionally stopped before placing an order. No real order was submitted.

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for the system architecture and request flow.

## Feature Status

| Feature | Status |
|---|---|
| User session and authentication | Implemented and tested |
| Restaurant search | Implemented and production-smoke-tested |
| Menu retrieval | Implemented and production-smoke-tested |
| Cart add and view | Implemented and production-smoke-tested |
| Delivery location | Implemented and production-smoke-tested |
| Order preview | Implemented and production-smoke-tested |
| Explicit order confirmation guard | Implemented and production-smoke-tested |
| Actual production order placement | Not tested |
| Order tracking and cancellation | Implemented; production flow not verified |

## Test and Demo Notes

- Local backend test suite: 67 tests passed.
- Production smoke test covered session creation, delivery location, restaurant search, menu retrieval, cart operations, and order preview.
- The production test intentionally did not place a real order.
- No demo login credentials are provided. Users create their own session through the application.

## AI Usage Log

AI tools were used as development assistants for code debugging, implementation guidance, test planning, documentation drafting, and deployment troubleshooting. The project architecture, code integration, testing, and final decisions were reviewed and carried out by the developer. AI-generated suggestions were checked against the actual project and modified where needed.