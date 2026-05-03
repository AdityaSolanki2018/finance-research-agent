import yfinance as yf
import httpx
from app.models import StockData

def get_stock_data(ticker: str) -> dict:
    """
    Fetches real stock data from Yahoo Finance.
    The agent calls this to get current price, market cap, P/E ratio etc.
    """
    try:
        stock = yf.Ticker(ticker)
        info = stock.info

        # Format market cap into readable string
        market_cap = info.get("marketCap")
        if market_cap:
            if market_cap >= 1_000_000_000_000:
                market_cap_str = f"${market_cap / 1_000_000_000_000:.2f}T"
            elif market_cap >= 1_000_000_000:
                market_cap_str = f"${market_cap / 1_000_000_000:.2f}B"
            else:
                market_cap_str = f"${market_cap / 1_000_000:.2f}M"
        else:
            market_cap_str = "N/A"

        # Calculate price change percentage
        current = info.get("currentPrice") or info.get("regularMarketPrice")
        previous_close = info.get("previousClose")
        change_pct = None
        if current and previous_close:
            change_pct = ((current - previous_close) / previous_close) * 100

        stock_data = StockData(
            ticker=ticker.upper(),
            company_name=info.get("longName", ticker),
            current_price=current,
            price_change_percent=round(change_pct, 2) if change_pct else None,
            market_cap=market_cap_str,
            pe_ratio=info.get("trailingPE"),
            fifty_two_week_high=info.get("fiftyTwoWeekHigh"),
            fifty_two_week_low=info.get("fiftyTwoWeekLow"),
            analyst_recommendation=info.get("recommendationKey", "N/A")
        )

        return stock_data.model_dump()

    except Exception as e:
        return {"error": f"Could not fetch stock data for {ticker}: {str(e)}"}


def get_company_news(company: str) -> dict:
    """
    Fetches latest news about a company using a free news API.
    The agent calls this to understand recent events affecting the stock.
    """
    try:
        url = f"https://newsdata.io/api/1/news?q={company}+stock&language=en&category=business"
        with httpx.Client(timeout=10.0) as client:
            response = client.get(url)

        if response.status_code == 200:
            data = response.json()
            articles = data.get("results", [])[:5]
            news_items = []
            for article in articles:
                news_items.append({
                    "title": article.get("title", ""),
                    "description": article.get("description", "")[:200],
                    "published": article.get("pubDate", "")
                })
            return {"company": company, "news": news_items}
        else:
            return {"company": company, "news": [], "note": "News API unavailable, proceeding with stock data only"}

    except Exception as e:
        return {"company": company, "news": [], "note": f"News fetch failed: {str(e)}, proceeding with stock data only"}


def analyze_competitors(tickers: list) -> dict:
    """
    Fetches stock data for multiple competitor companies.
    The agent calls this to do a comparative analysis.
    """
    results = {}
    for ticker in tickers:
        data = get_stock_data(ticker)
        results[ticker] = data
    return {"competitors": results}


def calculate_investment_metrics(ticker: str) -> dict:
    """
    Calculates advanced investment metrics from historical data.
    The agent calls this to assess volatility and momentum.
    """
    try:
        stock = yf.Ticker(ticker)

        # Get 6 months of historical data
        hist = stock.history(period="6mo")

        if hist.empty:
            return {"error": "No historical data available"}

        # Calculate metrics
        returns = hist["Close"].pct_change().dropna()
        volatility = returns.std() * (252 ** 0.5) * 100  # Annualized volatility

        # Simple momentum: current price vs 3 months ago
        current_price = hist["Close"].iloc[-1]
        three_month_price = hist["Close"].iloc[-63] if len(hist) >= 63 else hist["Close"].iloc[0]
        momentum = ((current_price - three_month_price) / three_month_price) * 100

        # Average volume trend
        recent_volume = hist["Volume"].tail(10).mean()
        overall_volume = hist["Volume"].mean()
        volume_trend = "increasing" if recent_volume > overall_volume else "decreasing"

        return {
            "ticker": ticker,
            "annualized_volatility_percent": round(volatility, 2),
            "three_month_momentum_percent": round(momentum, 2),
            "volume_trend": volume_trend,
            "data_points": len(hist)
        }

    except Exception as e:
        return {"error": f"Could not calculate metrics: {str(e)}"}


# Tool schemas for OpenAI
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_stock_data",
            "description": "Fetches real-time stock data including price, market cap, P/E ratio, and analyst recommendations. Always call this first for the main company.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticker": {
                        "type": "string",
                        "description": "Stock ticker symbol e.g. NVDA, AAPL, MSFT"
                    }
                },
                "required": ["ticker"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_company_news",
            "description": "Fetches latest news articles about a company. Use this to understand recent events, earnings, product launches, or controversies affecting the stock.",
            "parameters": {
                "type": "object",
                "properties": {
                    "company": {
                        "type": "string",
                        "description": "Company name e.g. 'NVIDIA', 'Apple', 'Tesla'"
                    }
                },
                "required": ["company"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_competitors",
            "description": "Fetches stock data for competitor companies for comparison. Use this when the user wants competitive analysis.",
            "parameters": {
                "type": "object",
                "properties": {
                    "tickers": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of competitor ticker symbols e.g. ['AMD', 'INTC']"
                    }
                },
                "required": ["tickers"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_investment_metrics",
            "description": "Calculates advanced metrics like volatility, momentum, and volume trends from 6 months of historical data. Use this for deeper analysis.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticker": {
                        "type": "string",
                        "description": "Stock ticker symbol e.g. NVDA"
                    }
                },
                "required": ["ticker"]
            }
        }
    }
]