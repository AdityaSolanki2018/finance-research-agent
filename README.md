# 📈 AI Finance Research Agent

An agentic AI that conducts real-time stock research using GPT-4o, real market data, and streaming responses. Built with the ReAct + Planning pattern.

## 🎯 What it does

A user asks "Should I invest in NVIDIA?" → the AI agent autonomously:
1. Fetches real-time stock data (price, P/E ratio, market cap) via Yahoo Finance
2. Retrieves latest company news
3. Analyzes competitor stocks for comparison
4. Calculates volatility and momentum metrics
5. Streams a structured research report back in real time

## 🏗️ Architecture
User Request → FastAPI → Planning Phase → Agentic Tool Loop → Streaming Response
↓
[get_stock_data]         ← Yahoo Finance
[get_company_news]       ← News API
[analyze_competitors]    ← Yahoo Finance
[calculate_metrics]      ← Historical Data

## 🛠️ Tech Stack

- **LLM**: GPT-4o via OpenAI API
- **Agentic Pattern**: ReAct + Planning with streaming
- **Stock Data**: Yahoo Finance (yfinance)
- **API Framework**: FastAPI + Pydantic
- **Streaming**: Server-Sent Events (SSE)
- **Containerization**: Docker
- **Cloud**: Azure App Service
- **Language**: Python 3.11

## 🚀 Run Locally

### Without Docker

```bash
git clone https://github.com/YOUR_USERNAME/finance-research-agent.git
cd finance-research-agent
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
echo "OPENAI_API_KEY=your_key_here" > .env
uvicorn main:app --reload
```

### With Docker

```bash
docker build -t finance-research-agent .
docker run -p 8000:8000 -e OPENAI_API_KEY=your_key_here finance-research-agent
```

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Service info |
| GET | `/health` | Health check |
| POST | `/research` | Full streaming research report |
| GET | `/quick-research/{ticker}` | Quick research by ticker |
| GET | `/demo` | Interactive UI demo |

### Example Request

```json
POST /research
{
  "company": "NVIDIA",
  "question": "Should I invest in NVIDIA given the current AI boom?",
  "depth": "detailed",
  "include_competitors": true
}
```

## 🧠 Key Concepts Demonstrated

- **Agentic AI**: LLM autonomously plans and executes multi-step research
- **ReAct + Planning**: Agent reasons, acts, observes in an iterative loop
- **Streaming**: Server-Sent Events stream tokens in real time like ChatGPT
- **Real Data**: Live stock prices and news via Yahoo Finance
- **Tool Calling**: Four specialized research tools with JSON schemas
- **Generator Functions**: Python yield for memory-efficient streaming
- **Docker + Azure**: Production-grade containerized deployment

## ⚠️ Disclaimer

This is a portfolio/demonstration project. Not financial advice.