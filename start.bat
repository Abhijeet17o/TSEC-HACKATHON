@echo off
echo 🚀 SentimentScope - Starting Platform...
echo.

echo Installing Python dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ❌ Pip installation failed. Trying alternative method...
    python -m ensurepip --default-pip
    pip install -r requirements.txt
)

echo.
echo Installing frontend dependencies...
cd frontend
npm install
cd ..

echo.
echo ✅ Setup complete! Starting services...
echo.

echo Starting backend (FastAPI)...
start "SentimentScope Backend" cmd /k "cd backend && python -m uvicorn main:app --reload"

timeout /t 3 /nobreak > nul

echo Starting frontend (React)...
start "SentimentScope Frontend" cmd /k "cd frontend && npm start"

echo.
echo 🌐 Platform will open in your browser:
echo Frontend: http://localhost:3000
echo Backend:  http://localhost:8000
echo.
echo Press any key to exit...
pause > nul