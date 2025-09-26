"""
SentimentScope Backend Launcher
Simple script to start the FastAPI backend with proper path handling.
"""

import sys
import os
from pathlib import Path

# Add the parent directory to Python path so we can find installed packages
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))
sys.path.insert(0, str(parent_dir / "Lib" / "site-packages"))

print("🚀 Starting SentimentScope Backend...")
print(f"📁 Working directory: {os.getcwd()}")
print(f"🐍 Python path includes: {len(sys.path)} directories")

try:
    # Test imports
    import uvicorn
    print("✅ Uvicorn imported successfully")
    
    # Try to import our main app
    try:
        from main import app
        print("✅ FastAPI app imported successfully")
        
        print("\n🌐 Starting server at http://localhost:8000")
        print("📚 API docs at http://localhost:8000/docs")
        print("🛑 Press Ctrl+C to stop")
        print("-" * 50)
        
        uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
        
    except ImportError as e:
        print(f"❌ Could not import main app: {e}")
        print("Creating minimal FastAPI app for testing...")
        
        from fastapi import FastAPI
        test_app = FastAPI(title="SentimentScope Test", version="1.0.0")
        
        @test_app.get("/")
        def read_root():
            return {"message": "SentimentScope Backend is running!", "status": "ok"}
            
        @test_app.get("/health")
        def health_check():
            return {"status": "healthy", "platform": "SentimentScope"}
        
        print("🌐 Starting test server at http://localhost:8000")
        uvicorn.run(test_app, host="0.0.0.0", port=8000, reload=True)
        
except ImportError as e:
    print(f"❌ Failed to import uvicorn: {e}")
    print("\n💡 Try installing uvicorn first:")
    print("   python -m pip install uvicorn")
except KeyboardInterrupt:
    print("\n🛑 Server stopped by user")
except Exception as e:
    print(f"❌ Unexpected error: {e}")
    print("\n🔍 Debugging info:")
    print(f"   Current directory: {os.getcwd()}")
    print(f"   Python executable: {sys.executable}")
    print(f"   Python version: {sys.version}")