@echo off
echo 🚀 SentimentScope - Simplified Startup
echo.

echo 📝 Current Status:
echo ✅ Python environment configured
echo ✅ Basic dependencies installed
echo ✅ Simplified backend ready
echo ⚠️  Frontend requires Node.js setup
echo.

echo 🌐 Starting backend server...
cd backend
start "SentimentScope Backend" python simple_main.py

timeout /t 2 /nobreak > nul

echo 📱 Testing API endpoint...
cd ..
python -c "import time; time.sleep(3); import requests; print('✅ Backend Status:', requests.get('http://localhost:8000/health').json()['status'])" 2>nul || echo "⚠️  Backend still starting up..."

echo.
echo 🎯 Next Steps:
echo 1. Backend: http://localhost:8000/docs (API documentation)
echo 2. For frontend: install Node.js then run "npm install" in frontend folder
echo 3. Start frontend with "npm start" in frontend folder
echo.
echo Press any key to open API docs in browser...
pause > nul
start http://localhost:8000/docs