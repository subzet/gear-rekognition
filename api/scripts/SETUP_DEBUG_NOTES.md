# Setup Script Debug Notes

## Bugs Found and Fixed

### 1. ❌ Incorrect Project Name (Line 4)
**Before:**
```bash
echo "🚀 Setting up Data Stack dbt local development environment"
```

**After:**
```bash
echo "🚀 Setting up Gear Rekognition API local development environment"
```

**Issue:** Copy-paste error - referenced wrong project name.

---

### 2. ❌ Wrong Python Version Requirement (Line 22)
**Before:**
```bash
MIN_PYTHON_VERSION="3.10.0"
```

**After:**
```bash
MIN_PYTHON_VERSION="3.11"
```

**Issue:** `pyproject.toml` specifies `requires-python = ">=3.11"` but script checked for 3.10.

---

### 3. ❌ Confusing Virtual Environment Naming (Lines 27, 35, 50)
**Before:**
```bash
VENV_NAME="gear-rekognition-api"
python3 -m venv ${VENV_NAME}
source ${VENV_NAME}/bin/activate
# ...
echo "Activate the virtual environment by running: source $VENV_NAME/bin/activate"
```

**After:**
```bash
VENV_DIR="venv"
python3 -m venv "$VENV_DIR"
source "$VENV_DIR/bin/activate"
# ...
echo "     source venv/bin/activate"
```

**Issue:**
- Used non-standard name "gear-rekognition-api" instead of standard "venv"
- Told user to activate venv manually even though script already sources it
- Inconsistent with `.gitignore` which expects `venv/`

---

### 4. ❌ Broken Python Version Check Logic (Lines 14-18)
**Before:**
```bash
local current_version=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:3])))')
if [ "$(printf '%s\n' "$version" "$current_version" | sort -V | head -n1)" != "$version" ]; then
```

**After:**
```bash
local current_version=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
local required_major=$(echo $version | cut -d. -f1)
local required_minor=$(echo $version | cut -d. -f2)
# ... proper major/minor comparison
```

**Issue:**
- `sort -V` not available on all systems (macOS)
- Overcomplicated comparison
- Should only check major.minor, not patch version

---

### 5. ❌ Missing .env File Setup
**Before:** No check for .env file

**After:**
```bash
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✅ Created .env file. Please update it with your credentials!"
fi
```

**Issue:** Script didn't handle missing .env file.

---

### 6. ❌ Missing Data Directories Creation
**Before:** No data directory creation

**After:**
```bash
mkdir -p data/indexes data/uploads
```

**Issue:** Script didn't create required directories.

---

### 7. ❌ Missing Database Initialization
**Before:** No database setup

**After:**
```bash
if [ -f "alembic/versions/"*.py ]; then
    alembic upgrade head
else
    alembic revision --autogenerate -m "Initial schema"
    alembic upgrade head
fi
```

**Issue:** Database wasn't initialized, would cause errors on first run.

---

### 8. ❌ Missing ML Models Check
**Before:** No model verification

**After:**
```bash
MODELS_DIR="${REPO_ROOT}/../models"
if [ ! -f "$MODELS_DIR/yolov8n.pt" ] || [ ! -f "$MODELS_DIR/deepfashion2_yolov8s-seg.pt" ]; then
    echo "⚠️  ML models not found."
    # ... instructions
fi
```

**Issue:** No guidance on downloading required ML models.

---

### 9. ❌ Incomplete Next Steps
**Before:**
```bash
echo "Activate the virtual environment by running: source $VENV_NAME/bin/activate"
```

**After:**
```bash
echo "📋 Next steps:"
echo "  1. Update .env with your credentials"
echo "  2. Activate venv: source venv/bin/activate"
echo "  3. Start server: uvicorn app.main:app --reload"
echo "  4. Visit docs: http://localhost:8000/api/v1/docs"
echo ""
echo "🧪 To run tests: pytest"
echo "🎨 To format: black app/ tests/"
```

**Issue:** Insufficient guidance for new developers.

---

### 10. ❌ Missing Path Navigation
**Before:** Assumed script run from correct directory

**After:**
```bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"
```

**Issue:** Script could fail if run from wrong directory.

---

## Additional Improvements

### ✅ Added setuptools and wheel
```bash
pip install --upgrade pip setuptools wheel
```

### ✅ Better Progress Indicators
Added emoji indicators for each step:
- 🚀 Setup start
- 🐍 Python check
- 🔧 Virtual environment
- ⬆️ Upgrades
- 📦 Package installation
- 🔍 File checks
- 📁 Directory creation
- 🗄️ Database setup
- 🤖 Model check
- ✅ Completion

### ✅ Clearer Instructions
Structured next steps with numbered list and separate sections for testing and code formatting.

---

## Testing the Script

Run from any directory:
```bash
cd /Users/manuel/Documents/projects/own/gear-rekognition/api
./scripts/setup-local.sh
```

Or from scripts directory:
```bash
cd /Users/manuel/Documents/projects/own/gear-rekognition/api/scripts
./setup-local.sh
```

Both should work correctly now.
