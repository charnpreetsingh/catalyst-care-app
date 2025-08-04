# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview
Catalyst Care App - A full-stack web application using FastAPI (backend) and React (frontend).

## Essential Commands

### Quick Start
```bash
# Start entire development stack with hot reload
docker compose watch

# View logs
docker compose logs [service-name]
```

### Backend Development
```bash
cd backend
uv sync                                    # Install dependencies
source .venv/bin/activate                  # Activate virtual environment
fastapi dev app/main.py                    # Run development server

# Testing & Quality
bash scripts/test.sh                       # Run tests
bash scripts/format.sh                     # Format code
bash scripts/lint.sh                       # Lint code

# Database
alembic revision --autogenerate -m "Description"  # Create migration
alembic upgrade head                              # Apply migrations
```

### Frontend Development
```bash
cd frontend
npm install                                # Install dependencies
npm run dev                                # Start development server
npm run build                              # Build for production
npm run generate-client                    # Generate API client from OpenAPI spec

# Testing
npx playwright test                        # Run E2E tests
npx playwright test --ui                   # Run E2E tests with UI
```

### Testing
```bash
# Full stack integration tests
bash scripts/test.sh

# Backend unit tests
cd backend && bash scripts/test.sh

# Frontend E2E tests
cd frontend && npx playwright test --ui
```

## Architecture Overview

### Backend Structure (FastAPI)
- `backend/app/api/` - API routes organized by domain (users, items, login)
- `backend/app/models.py` - SQLModel database models
- `backend/app/crud.py` - Database operations layer
- `backend/app/core/` - Core utilities (config, security, database)
- Authentication uses JWT tokens with bearer authentication

### Frontend Structure (React + TypeScript)
- `frontend/src/routes/` - Page components using TanStack Router
- `frontend/src/components/` - Reusable UI components
- `frontend/src/client/` - Auto-generated API client (DO NOT EDIT - use npm run generate-client)
- `frontend/src/hooks/` - Custom React hooks for data fetching
- Uses Chakra UI component library and TanStack Query for data management

### Key Architectural Patterns
1. **API-First Design**: Backend defines OpenAPI spec, frontend generates typed client
2. **Repository Pattern**: CRUD operations abstracted in `crud.py`
3. **Dependency Injection**: FastAPI dependencies for auth, database sessions
4. **Component-Based UI**: React components with TypeScript for type safety
5. **Container-Based Development**: Docker Compose for consistent environments

## Development URLs
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs
- Database Admin: http://localhost:8080

## Important Notes
- Environment variables are defined in `.env` file
- Database migrations must be created when modifying models
- Frontend API client is auto-generated - never edit `frontend/src/client/` manually
- Pre-commit hooks enforce code quality - run `bash scripts/format.sh` before committing
- Tests must pass before merging - run `bash scripts/test.sh`