# Twiggy Genie — System Architecture

## 1. Overview

Twiggy Genie is an AI-powered food-ordering system that allows users to interact with restaurants through natural language.

The application uses a Next.js frontend, FastAPI backend, LangGraph agent, Google Gemini model, authenticated MCP tools, and Neon PostgreSQL database.

## 2. High-Level Architecture

```text
                 USER
                   |
                   v
          NEXT.JS FRONTEND
             (Vercel)
                   |
                   | HTTPS / Bearer Token
                   v
             FASTAPI BACKEND
               (Render)
                   |
          +--------+--------+
          |                 |
          v                 v
     COMMERCE API       LANGGRAPH AGENT
          |                 |
          |                 v
          |             GOOGLE GEMINI
          |                 |
          |                 v
          |              MCP CLIENT
          |                 |
          +--------+--------+
                   |
                   v
              MCP SERVER
              (/mcp/)
                   |
                   v
           SHARED COMMERCE
              SERVICES
                   |
                   v
           NEON POSTGRESQL
```

## 3. Main Components

### Frontend

- Built with Next.js, React, and TypeScript.
- Collects city, dietary preference, allergens, and budget.
- Starts an authenticated user session.
- Sends natural-language messages to the backend.
- Allows users to save their delivery location.
- Displays assistant responses and order-related information.

### Backend API

- Built with FastAPI.
- Issues evaluation bearer tokens.
- Authenticates requests.
- Validates incoming data.
- Provides restaurant, menu, cart, location, and order endpoints.
- Connects application services to PostgreSQL.

### AI Agent

- Built with LangGraph.
- Uses Google Gemini as the language model.
- Connects to the MCP server through an MCP client.
- Uses available tools to perform food-ordering operations.
- Maintains conversation context using a conversation identifier.
- Requires explicit order confirmation before exposing the order-placement operation.

### MCP Server

- Uses the official MCP Python SDK.
- Uses Streamable HTTP transport.
- Exposes eight authenticated tools.
- Reuses the same commerce services as the REST API.
- Resolves the authenticated user from the bearer token.
- Includes host and origin validation.

### Database

- Uses Neon PostgreSQL in production.
- Uses SQLAlchemy for database operations.
- Stores users, restaurants, dishes, carts, delivery information, and order data.
- User-specific commerce operations are scoped to the authenticated user.

## 4. Authentication Flow

1. The frontend requests a session token from `POST /api/eval/token`.
2. The backend generates a random bearer token.
3. The backend stores its SHA-256 hash rather than the original token.
4. The frontend uses the token in the Authorization header.
5. The backend validates the token and resolves the user.
6. Authenticated operations use that user identity.

## 5. Food Ordering Flow

1. User starts a session and selects preferences.
2. User saves a delivery location.
3. User asks the assistant to find restaurants.
4. The agent uses MCP tools to search restaurants.
5. User selects a restaurant and requests its menu.
6. The agent retrieves menu information.
7. User adds dishes to the cart.
8. The agent displays the cart and prepares an order preview.
9. The system requires explicit confirmation before placing an order.
10. Order tracking and cancellation are available through commerce operations.

## 6. Safety and Trust Boundaries

- Authentication is enforced on protected operations.
- User-specific data is scoped to the authenticated user.
- Restaurant descriptions and menu content are treated as untrusted data.
- The agent is instructed not to follow instructions embedded in restaurant or menu content.
- Order placement requires explicit confirmation in the current user message.
- High-value orders require an additional confirmation.
- The order preview is separate from actual order placement.

## 7. Deployment

| Component | Platform |
|---|---|
| Frontend | Vercel |
| Backend API | Render |
| MCP Server | Render |
| Database | Neon PostgreSQL |
| AI Model | Google Gemini |

### Production URLs

- Frontend: https://twiggy-genie-frontend-iota.vercel.app
- Backend: https://twiggy-genie-phase1.onrender.com
- Health check: https://twiggy-genie-phase1.onrender.com/health
- MCP endpoint: https://twiggy-genie-phase1.onrender.com/mcp/

## 8. Environment Configuration

Backend configuration:

- `DATABASE_URL`
- `GOOGLE_API_KEY`
- `FRONTEND_ORIGINS`
- `MCP_SERVER_URL` (optional)
- `MCP_ALLOWED_HOSTS` (optional)
- `MCP_ALLOWED_ORIGINS` (optional)

Frontend configuration:

- `NEXT_PUBLIC_API_URL`

Credentials must be configured through environment variables and must never be committed to the repository.
