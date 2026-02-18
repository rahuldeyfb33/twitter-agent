# Running Twitter Agent with Poetry

Now that your project is Poetry-based, here's how to run it:

## Option 1: Double-click start.bat (Easiest for Windows)

Simply double-click `start.bat` in the project root. This will:
1. Install Python dependencies using Poetry
2. Install Node.js dependencies using npm
3. Start the FastAPI backend on `http://localhost:8000`
4. Start the React frontend on `http://localhost:3000`
5. Open your browser automatically

---

## Option 2: Manual Commands (For Development)

### Step 1: Install Dependencies

```powershell
cd C:\Programming\twitter-agent
poetry install
```

### Step 2: Start the Backend

In one terminal, run:
```powershell
cd C:\Programming\twitter-agent
poetry run uvicorn backend.main:app --reload --port 8000
```

### Step 3: Start the Frontend

In another terminal, run:
```powershell
cd C:\Programming\twitter-agent\frontend
npm run dev
```

### Step 4: Open Your Browser

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000/docs (FastAPI docs)

---

## Adding New Python Dependencies

If you need to add a new Python package, use:

```powershell
poetry add package-name
```

For example:
```powershell
poetry add requests
```

To add a dev dependency:
```powershell
poetry add --group dev pytest
```

This automatically updates `pyproject.toml` and `poetry.lock`.

---

## Removing Python Dependencies

```powershell
poetry remove package-name
```

---

## Managing Dependencies

- **`pyproject.toml`** → Your declared dependencies (like package.json)
- **`poetry.lock`** → Locked versions for reproducible installs

When you commit to Git, commit **both files**.

---

## Troubleshooting

**"poetry: command not found"**
- Install Poetry from https://python-poetry.org/docs/#installation

**"poetry run uvicorn: ModuleNotFoundError"**
- Make sure you've run `poetry install` first

**Backend won't start on port 8000**
- Change the port: `poetry run uvicorn backend.main:app --port 8001`

**Frontend won't start on port 3000**
- In `frontend/`, run: `npm run dev -- --port 3001`

---

## Virtual Environment

Poetry automatically manages a virtual environment for your project. You can activate it manually:

```powershell
poetry shell
```

Exit with:
```powershell
exit
```


