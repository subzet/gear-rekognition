# Gear Rekognition API

Production-ready FastAPI application for visual gear recognition and similarity search.

## Features

- 🔐 **Dual Authentication**: JWT tokens + API keys
- 📸 **Image Processing**: DeepFashion2 + CLIP embeddings
- 🔍 **Vector Search**: FAISS-powered similarity search
- 💳 **Billing**: Stripe metered billing integration
- ☁️ **Cloud Storage**: Backblaze B2 for images and indexes
- 🗄️ **Database**: Turso DB (serverless SQLite)
- ⚡ **Cache**: Upstash Redis (serverless)

## Tech Stack

- **Framework**: FastAPI + Uvicorn
- **Database**: SQLAlchemy 2.0 (async) + Turso DB
- **Storage**: Backblaze B2 (S3-compatible)
- **Cache**: Upstash Redis
- **Billing**: Stripe
- **ML Models**: YOLOv8, DeepFashion2, CLIP
- **Vector Search**: FAISS

## Project Structure

```
api/
├── pyproject.toml                 # Project metadata & dependencies
├── requirements.txt               # Legacy format (auto-generated)
├── app/
│   ├── main.py                    # FastAPI entry point
│   ├── config.py                  # Settings (Pydantic)
│   ├── core/                      # ML core (embedder, detector)
│   ├── db/                        # Database (models, session)
│   ├── storage/                   # Backblaze B2 client
│   ├── cache/                     # Redis client
│   └── features/                  # Feature modules
│       ├── auth/                  # Authentication
│       ├── collections/           # Collection management
│       ├── images/                # Image upload & processing
│       ├── search/                # Search functionality
│       ├── billing/               # Stripe integration
│       └── users/                 # User management
├── tests/                         # Test suite
├── alembic/                       # Database migrations
└── scripts/                       # Utility scripts
```

## Environment Management

The API uses `.env` files to manage configuration across different environments. The behavior of the application (storage backend, database type, etc.) is controlled by the `ENVIRONMENT` variable.

### 1. Environment Types

| Environment | `ENVIRONMENT` value | Storage | Database |
| :--- | :--- | :--- | :--- |
| **Local** | `development` | Local Filesystem (`data/`) | Local SQLite (`local.db`) |
| **Staging** | `staging` | Backblaze B2 (S3) | Turso (Serverless SQLite) |
| **Production**| `production` | Backblaze B2 (S3) | Turso (Serverless SQLite) |

### 2. Setting up `.env` files

Create separate files for each environment:

```bash
# For local development
cp .env.example .env.development

# For staging
cp .env.example .env.staging

# For production
cp .env.example .env.production
```

### 3. Running with a specific environment

To run the API or manage migrations using a specific configuration file, use the helper scripts:

**Run API:**
```bash
# Run Local (default)
./scripts/run-api.sh

# Run Local with reload
./scripts/run-api.sh development --reload

# Run Staging
./scripts/run-api.sh staging
```

**Run Migrations:**
```bash
# Migrate Local (default)
./scripts/migrate.sh

# Migrate Staging
./scripts/migrate.sh staging

# Check migration status on Production
./scripts/migrate.sh production history
```

**Generate New Migration:**
```bash
# Generate a new migration file after model changes
./scripts/generate-migration.sh "Add field X to user model"
```

---

## Quick Start

### 1. Installation

```bash
# Navigate to API directory
cd api

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install project in editable mode (recommended for development)
pip install -e ".[dev]"

# Or install production dependencies only
pip install -e .

# Or install with GPU support
pip install -e ".[gpu]"

# Alternative: Use requirements.txt (if you prefer)
# pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your credentials
# For local development, you can use:
# TURSO_DATABASE_URL=file:./data/local.db
# TURSO_AUTH_TOKEN=  # Leave empty for local SQLite
```

### 3. Database Setup

```bash
# Create first migration
alembic revision --autogenerate -m "Initial schema"

# Run migrations
alembic upgrade head
```

### 4. Run Development Server

```bash
# Using uvicorn directly
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Or using Python
python -m app.main
```

### 5. Test API

```bash
# Health check
curl http://localhost:8000/api/v1/health

# API docs
open http://localhost:8000/api/v1/docs
```

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login (returns JWT)
- `POST /api/v1/auth/api-keys` - Create API key

### Collections
- `GET /api/v1/collections` - List collections
- `POST /api/v1/collections` - Create collection
- `GET /api/v1/collections/{id}` - Get collection details

### Images
- `POST /api/v1/collections/{id}/images` - Upload images
- `GET /api/v1/collections/{id}/images` - List images

### Search
- `POST /api/v1/search` - Search by image
- `GET /api/v1/searches` - Search history

### Billing
- `GET /api/v1/billing/usage` - Current usage
- `POST /api/v1/billing/webhook` - Stripe webhook

## Dependency Management

This project uses **`pyproject.toml`** (PEP 621) as the single source of truth for dependencies. Benefits:

- ✅ **Modern Standard**: PEP 621 is the official Python packaging standard
- ✅ **Single Source**: All project metadata in one file
- ✅ **Optional Dependencies**: Separate `dev`, `gpu` extras
- ✅ **Tool Configuration**: Black, Ruff, MyPy, Pytest configs included
- ✅ **Editable Install**: Use `pip install -e .` for development

The `requirements.txt` file is maintained for backwards compatibility and can be regenerated:

```bash
python scripts/generate_requirements.py
```

## Development

### Run Tests

```bash
# All tests
pytest

# With coverage
pytest --cov=app --cov-report=html

# Specific test file
pytest tests/unit/test_auth.py
```

### Code Quality

```bash
# Format code
black app/ tests/

# Lint
ruff check app/ tests/

# Type check
mypy app/
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1

# Show migration history
alembic history
```

## Environment Variables

See `.env.example` for all required variables:

- **Database**: `TURSO_DATABASE_URL`, `TURSO_AUTH_TOKEN`
- **Redis**: `UPSTASH_REDIS_URL`, `UPSTASH_REDIS_TOKEN`
- **Storage**: `B2_KEY_ID`, `B2_APPLICATION_KEY`, `B2_BUCKET_NAME`
- **Stripe**: `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`
- **JWT**: `JWT_SECRET_KEY`

## Deployment

### Docker

```bash
# Build image
docker build -t gear-rekognition-api .

# Run container
docker run -p 8000:8000 --env-file .env gear-rekognition-api
```

### Production Platforms

- **Railway**: `railway up`
- **Fly.io**: `fly deploy`
- **AWS**: Use Elastic Beanstalk or ECS

## Documentation

- **API Docs**: http://localhost:8000/api/v1/docs
- **ReDoc**: http://localhost:8000/api/v1/redoc
- **Implementation Plan**: See `/Users/manuel/.claude/plans/crispy-jingling-kahn.md`

## License

MIT License - See parent project LICENSE

## Support

For issues and questions, see the main gear-rekognition repository.
