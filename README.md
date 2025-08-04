# Catalyst Care - Healthcare Feedback System

A modern healthcare feedback management system built with FastAPI and React, designed to collect and analyze patient feedback for healthcare facilities.

## 🚀 Quick Start

### Prerequisites

- 🐳 [Docker](https://www.docker.com/) and Docker Compose
- 🐍 Python 3.10+
- 📦 Node.js 18+ with npm
- 🔧 [uv](https://docs.astral.sh/uv/) for Python package management (backend)
- 🔧 [fnm](https://github.com/Schniz/fnm) or [nvm](https://github.com/nvm-sh/nvm) for Node version management (frontend)

### 🏃‍♂️ Get Started in 5 Minutes

1. **Clone the repository**

   ```bash
   git clone https://github.com/your-org/catalyst-care-app.git
   cd catalyst-care-app
   ```

2. **Modify environment files**

   ```bash
   vim .env
   ```

3. **Start the application**

   ```bash
   docker compose up -d
   ```

4. **Run database migrations**

   ```bash
   docker compose exec backend alembic upgrade head
   ```

5. **Seed the database** (Important!)

   ```bash
   # Create user types (doctor, patient)
   docker compose exec backend python scripts/add_user_types.py

   # Create question types and default strategy
   docker compose exec backend python scripts/seed_question_types.py
   ```

6. **Access the application**
   - Frontend: http://localhost:80 (or just http://localhost)
   - Backend API: http://localhost:8000/api (through proxy: http://localhost/api)
   - API Documentation: http://localhost:8000/docs (through proxy: http://localhost/docs)
   - Database Adminer: http://localhost:8080
   - Mailcatcher: http://localhost:1080

### 🔑 Default Credentials

- **Email**: `admin@example.com`
- **Password**: `changethis`

⚠️ **Important**: Change these credentials before deploying to production!

## 🏗️ Technology Stack

### Backend

- ⚡ **FastAPI** - Modern Python web framework
- 🗃️ **PostgreSQL** - Primary database
- 🔧 **SQLModel** - SQL database ORM
- 🔐 **JWT** - Authentication
- 📧 **Email** - Password recovery
- 🧪 **Pytest** - Testing framework
- 🔄 **Alembic** - Database migrations

### Frontend

- ⚛️ **React** - UI framework
- 📘 **TypeScript** - Type safety
- 🎨 **Tailwind CSS** - Styling
- 🚦 **TanStack Router** - Routing
- 🔄 **TanStack Query** - Data fetching
- ⚡ **Vite** - Build tool
- 🎭 **Playwright** - E2E testing

## 🔌 Port Configuration

| Service                | Internal Port | External Port | URL                   |
| ---------------------- | ------------- | ------------- | --------------------- |
| Frontend (production)  | 80            | 80            | http://localhost      |
| Frontend (development) | 5173          | 5173          | http://localhost:5173 |
| Backend API            | 8000          | 8000          | http://localhost:8000 |
| PostgreSQL             | 5432          | 5432          | localhost:5432        |
| Adminer                | 8080          | 8080          | http://localhost:8080 |
| Mailcatcher SMTP       | 1025          | 1025          | localhost:1025        |
| Mailcatcher Web        | 1080          | 1080          | http://localhost:1080 |
| Traefik Proxy          | 80            | 80            | http://localhost      |

**Note**: The Traefik proxy routes `/api` and `/docs` to the backend, so you can access them via http://localhost/api and http://localhost/docs respectively.

## 📁 Project Structure

```
catalyst-care-app/
├── backend/
│   ├── app/
│   │   ├── api/          # API endpoints
│   │   ├── core/         # Core configurations
│   │   ├── models.py     # Database models
│   │   └── crud.py       # Database operations
│   ├── scripts/          # Utility scripts
│   │   ├── add_user_types.py      # Seed user types
│   │   └── seed_question_types.py # Seed question types
│   └── alembic/          # Database migrations
├── frontend/
│   ├── src/
│   │   ├── client/       # Generated API client
│   │   ├── components/   # React components
│   │   ├── routes/       # Page components
│   │   └── hooks/        # Custom React hooks
│   └── tests/            # Playwright E2E tests
└── docker-compose.yml    # Docker configuration
```

## 🛠️ Development

### Backend Development

1. **Navigate to backend directory**

   ```bash
   cd backend
   ```

2. **Install dependencies**

   ```bash
   uv sync
   ```

3. **Activate virtual environment**

   ```bash
   source .venv/bin/activate
   ```

4. **Run backend locally** (optional, for debugging)

   ```bash
   docker compose exec backend bash
   fastapi run --reload app/main.py
   ```

5. **Run tests**
   ```bash
   docker compose exec backend pytest
   ```

### Frontend Development

1. **Navigate to frontend directory**

   ```bash
   cd frontend
   ```

2. **Install Node.js version**

   ```bash
   fnm install  # or nvm install
   fnm use      # or nvm use
   ```

3. **Install dependencies**

   ```bash
   npm install
   ```

4. **Start development server**

   ```bash
   npm run dev
   ```

   The frontend will be available at http://localhost:5173

5. **Run tests**
   ```bash
   npx playwright test
   ```

### 🔄 Database Migrations

**Create a new migration** (after modifying models):

```bash
docker compose exec backend alembic revision --autogenerate -m "Description of changes"
```

**Apply migrations**:

```bash
docker compose exec backend alembic upgrade head
```

### 📝 API Client Generation

When backend API changes, regenerate the frontend client:

```bash
# From project root
./scripts/generate-client.sh
```

Or manually:

```bash
cd frontend
npm run generate-client
```

## 🧪 Testing

### Backend Tests

```bash
# Run all tests
docker compose exec backend pytest

# Run with coverage
docker compose exec backend pytest --cov=app --cov-report=html

# Run specific test file
docker compose exec backend pytest app/tests/api/routes/test_hospitals.py
```

### Frontend Tests

```bash
# Run E2E tests
cd frontend
npx playwright test

# Run in UI mode
npx playwright test --ui
```

## 📊 Data Model

The system uses the following key entities:

- **Users**: With roles (doctor, patient, admin)
- **Hospitals**: Healthcare facilities
- **SurveyCampaigns**: Feedback campaigns per hospital
- **Questions**: Survey questions with types (rating, yes/no, free_form)
- **PatientVisits**: Records of patient visits
- **QuestionResponses**: Patient feedback responses

See [patient-feedback-data-model.md](./patient-feedback-data-model.md) for detailed documentation.

## 🔐 Security

### Environment Variables

**Generate secure keys**:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

**Critical variables to change**:

- `SECRET_KEY`
- `FIRST_SUPERUSER_PASSWORD`
- `POSTGRES_PASSWORD`

### API Security

- JWT-based authentication
- Role-based access control (RBAC)
- Secure password hashing (bcrypt)
- CORS configuration

## 📦 Deployment

See [deployment.md](./deployment.md) for detailed deployment instructions.

### Quick Production Setup

1. **Update `.env` for production**
2. **Build and start services**:
   ```bash
   docker compose -f docker-compose.yml up -d
   ```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 for Python code
- Use ESLint and Prettier for JavaScript/TypeScript
- Write tests for new features
- Update documentation as needed

## 📚 Additional Documentation

- [Backend README](./backend/README.md) - Detailed backend documentation
- [Frontend README](./frontend/README.md) - Detailed frontend documentation
- [Architecture Diagrams](./architecture-diagrams.md) - System architecture
- [Scaling Strategy](./scaling-strategy.md) - Guide for scaling the application
- [Development Guide](./development.md) - Advanced development topics

## 🐛 Troubleshooting

### Common Issues

1. **Database connection errors**

   - Ensure PostgreSQL container is running: `docker compose ps`
   - Check database credentials in `.env`

2. **Frontend can't connect to backend**

   - Verify VITE_API_URL in `frontend/.env`
   - Check CORS settings in backend

3. **Missing seed data**
   - Run seed scripts (see Quick Start step 5)
   - Check script output for errors

### Getting Help

- Check existing [GitHub Issues](https://github.com/your-org/catalyst-care/issues)
- Review API documentation at http://localhost/docs
- Contact the development team

## 🙏 Acknowledgments

This project is built on top of the excellent [Full Stack FastAPI Template](https://github.com/fastapi/full-stack-fastapi-template) by [Sebastián Ramírez (tiangolo)](https://github.com/tiangolo). The template provides a solid foundation with FastAPI, React, Docker, and many other modern web development best practices.

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.
