# Gear Rekognition

**AI-powered visual similarity search for mountain photographers.**

Gear Rekognition helps photographers connect with their subjects by matching clothing patterns instead of faces. Users can upload a photo of their gear (jacket/pants) and find themselves in large collections of action photos.

---

## 🚀 Key Features

- **AI Gear Detection**: Automatically detects jackets and pants using a fine-tuned YOLOv8 model (DeepFashion2).
- **Visual Similarity Search**: Uses CLIP embeddings and FAISS for sub-second similarity matching across thousands of images.
- **Hybrid Storage**: Supports local filesystem (development) and S3-compatible storage like Backblaze B2 (staging/production).
- **Serverless Database**: Integration with Turso (libsql) for global, low-latency data access.
- **Modern Security**: JWT and API Key authentication, plus GitHub OAuth login.
- **Responsive UI**: Built with React, Tailwind CSS, and TanStack Query.

---

## 🛠️ Tech Stack

- **Backend**: FastAPI (Python 3.12), SQLAlchemy 2.0, Alembic.
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS.
- **AI/ML**: YOLOv8 (Detection), CLIP (Embeddings), FAISS (Vector Index).
- **Infrastructure**: Turso (Database), Backblaze B2 (Storage), Redis (Caching - Planned).

---

## 🏁 Getting Started

### 1. Prerequisites
- Python 3.12+
- Node.js 24+
- [sqlit](https://github.com/libsql/sqlit) (for Turso/SQLite local management)

### 2. Backend Setup
```bash
cd api
./scripts/setup-local.sh

# Initialize local database (SQLite)
./scripts/init-db.sh
```

### 3. Environment Configuration
Create a `.env.development` file in the `api/` directory (see `.env.development` for reference):
```env
ENVIRONMENT=development
DATABASE_URL=file:./data/local.db
JWT_SECRET=your_secret
# Add GitHub OAuth, B2, etc. if needed
```

### 4. Run the Application
**Backend:**
```bash
cd api
./scripts/run-api.sh development
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

---

## 📂 Environment Management

The system uses specific `.env` files for different stages:
- `.env.development`: Local SQLite + Local Filesystem.
- `.env.staging`: Turso (Remote) + Backblaze B2.
- `.env.production`: Turso (Remote) + Backblaze B2.

**Run migrations for specific environment:**
```bash
cd api
./scripts/migrate.sh staging upgrade head
```

---

## 🛠️ Helper Scripts (API)

- `init-db.sh`: Fresh local DB setup with WAL mode and model downloads.
- `run-api.sh <env>`: Runs uvicorn with the specified environment file.
- `migrate.sh <env> <args>`: Runs Alembic migrations against a specific environment.
- `generate-migration.sh "<message>"`: Autogenerates a new migration file.
- `reset-staging-db.sh`: (Caution) Wipes and re-migrates the staging database.

---

## 🔒 Privacy & Ethics

- **No Face Recognition**: The system specifically avoids facial biometric data, focusing only on clothing features.
- **Data Ownership**: Photographers maintain full control over their collections.
- **Secure Access**: All endpoints are protected via JWT or API Keys.
