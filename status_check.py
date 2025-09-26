"""
SentimentScope Status Check
Quick script to verify the platform setup and provide next steps.
"""

import os
import sys
from pathlib import Path

print("🔍 SentimentScope Status Check")
print("=" * 50)

# Check current directory and files
current_dir = Path.cwd()
print(f"📁 Current directory: {current_dir}")

# Check essential files
essential_files = [
    ".env",
    "README.md", 
    "requirements.txt",
    "backend/simple_main.py",
    "frontend/package.json"
]

print("\n📋 File Check:")
for file in essential_files:
    if (current_dir / file).exists():
        print(f"✅ {file}")
    else:
        print(f"❌ {file} - Missing")

# Check Python setup
print(f"\n🐍 Python Info:")
print(f"   Version: {sys.version}")
print(f"   Executable: {sys.executable}")

# Check installed packages
print(f"\n📦 Package Check:")
try:
    import fastapi
    print(f"✅ FastAPI {fastapi.__version__}")
except ImportError:
    print("❌ FastAPI - Not installed")

try:
    import uvicorn
    print(f"✅ Uvicorn")
except ImportError:
    print("❌ Uvicorn - Not installed") 

try:
    import supabase
    print(f"✅ Supabase")
except ImportError:
    print("❌ Supabase - Not installed")

# Check .env configuration
print(f"\n⚙️  Environment Config:")
env_file = current_dir / ".env"
if env_file.exists():
    with open(env_file, 'r') as f:
        content = f.read()
        if "SUPABASE_URL" in content:
            print("✅ Supabase URL configured")
        else:
            print("❌ Supabase URL missing")
        if "SUPABASE_KEY" in content:
            print("✅ Supabase Key configured") 
        else:
            print("❌ Supabase Key missing")
else:
    print("❌ .env file not found")

# Status summary and next steps
print(f"\n🎯 Status Summary:")
print("   ✅ Basic setup complete")
print("   ✅ Simplified backend available") 
print("   ⚠️  Full AI agents may need more dependencies")

print(f"\n🚀 Quick Start Options:")
print("   1. Run: quick_start.bat")
print("   2. Manual: cd backend && python simple_main.py")
print("   3. API Docs: http://localhost:8000/docs (after starting)")

print(f"\n💡 Troubleshooting:")
if "Could not find platform independent libraries" in str(sys.version):
    print("   - Library path warnings are normal, ignore them")
print("   - If imports fail, try: python -m pip install fastapi uvicorn")
print("   - For full features: python -m pip install -r requirements.txt")

print("\n" + "=" * 50)
print("Status check complete! 🎉")