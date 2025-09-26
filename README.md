# SentimentScope 📈

> **AI-Powered Market Sentiment Forecasting Platform**

SentimentScope leverages advanced agentic AI to analyze market sentiment from social media data, providing real-time insights and predictive forecasting for informed decision-making.

[![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.117.1-green.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-blue.svg)](https://reactjs.org/)
[![LangChain](https://img.shields.io/badge/LangChain-0.3-orange.svg)](https://langchain.com/)

## 🚀 Features

- **📊 Real-time Insights**: Advanced sentiment analysis with trend forecasting
- **🤖 AI Research Assistant**: Interactive chat with intelligent market analysis
- **📋 Daily Digest**: Automated comprehensive market summaries
- **🔍 Multi-source Analysis**: Social media sentiment aggregation
- **📈 Predictive Modeling**: Facebook Prophet-powered forecasting
- **🎯 Agentic AI**: LangChain-orchestrated intelligent agents

## Quick Start

### 1. Configure Environment
Edit `.env` file:
```
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your-supabase-anon-key  
SUPABASE_DATABASE_URL=postgresql://postgres:password@db.project-id.supabase.co:5432/postgres
```

### 2. Quick Start (Simplified)
```bash
# Option 1: Use the batch file
quick_start.bat

# Option 2: Manual start
cd backend && python simple_main.py
```

### 3. Full Setup (Advanced)
```bash
# Install Python dependencies
python -m pip install fastapi uvicorn schedule langchain supabase

# For full features, install all requirements
python -m pip install -r requirements.txt

# Start full backend (if all dependencies work)
cd backend && python launch.py

# Start frontend (requires Node.js)
cd frontend && npm install && npm start
```

### 3. Access
- 🌐 **Frontend**: http://localhost:3000 (React app)
- 🔧 **Backend API**: http://localhost:8000 
- 📚 **API Docs**: http://localhost:8000/docs
- 🧪 **Health Check**: http://localhost:8000/health

## 📱 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API status and info |
| `/health` | GET | System health check |
| `/api/insights` | GET | Market sentiment insights |
| `/api/chat` | POST | AI research assistant |
| `/api/digest` | GET | Daily market digest |

## 🤖 AI Agents

1. **Data Collection Agent**: Aggregates multi-source market data
2. **Sentiment Analysis Agent**: Processes text for emotional insights  
3. **Forecasting Agent**: Predicts future market trends
4. **Summarization Agent**: Creates concise market summaries
5. **Research Agent**: Answers complex market questions

## 🔧 Configuration

Edit `.env` file with your Supabase credentials:
```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
SUPABASE_DATABASE_URL=postgresql://postgres:password@db.project.supabase.co:5432/postgres
```

## 📊 Sample Data

The platform includes a comprehensive synthetic data generator that creates realistic social media posts with:
- Platform-specific engagement metrics
- Temporal sentiment patterns  
- Topic categorization
- Geographic distribution
- Demographic targeting

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature-name`
3. Commit changes: `git commit -am 'Add feature'`
4. Push to branch: `git push origin feature-name`
5. Submit pull request

## 📄 License

MIT License - see LICENSE file for details

## 🔗 Links

- **Demo**: [Live Demo](https://sentimentscope-demo.vercel.app) _(Coming Soon)_
- **Documentation**: [Full Docs](https://docs.sentimentscope.ai) _(Coming Soon)_
- **Issues**: [GitHub Issues](https://github.com/yourusername/sentimentscope/issues)

## 🛠️ Tech Stack

### Backend
- **FastAPI**: High-performance Python web framework
- **LangChain**: Advanced AI agent orchestration
- **Supabase**: Cloud PostgreSQL database
- **HuggingFace**: Transformer models for sentiment analysis
- **Facebook Prophet**: Time series forecasting

### Frontend
- **React 18**: Modern UI framework
- **Tailwind CSS**: Utility-first styling
- **Recharts**: Interactive data visualization

### AI/ML
- **5 Specialized Agents**: Data collection, analysis, forecasting, summarization, research
- **Synthetic Data Generator**: Realistic social media data simulation
- **Multi-platform Sentiment**: Twitter, Reddit, news analysis

## 🏗️ Architecture

```
SentimentScope/
├── backend/           # FastAPI + AI Agents
│   ├── agents/        # LangChain AI agents
│   ├── database/      # Models & migrations
│   └── tools/         # Utility functions
├── frontend/          # React application
│   ├── src/pages/     # Main app pages
│   └── src/components # Reusable components
└── .env              # Configuration
```