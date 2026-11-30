"""
stock_data.py - Real-Time Stock Market Data Engine
Retrieves live and historical stock data using yfinance for Indian and US markets.
Supports NSE, BSE, NYSE, and NASDAQ with robust error handling and fallback logic.
Never substitutes hardcoded or fabricated stock prices.
"""

import datetime
from typing import Dict, Any, Optional, Tuple
import yfinance as yf


# Market constants and suffixes
MARKET_NSE = "NSE"
MARKET_BSE = "BSE"
MARKET_NYSE = "NYSE"
MARKET_NASDAQ = "NASDAQ"

SUPPORTED_MARKETS = [MARKET_NSE, MARKET_BSE, MARKET_NYSE, MARKET_NASDAQ]


def normalize_ticker(ticker: str, market: str) -> str:
    """
    Normalizes a ticker symbol based on the selected market.
    - NSE: appends .NS if missing
    - BSE: appends .BO if missing
    - NYSE/NASDAQ: strips whitespace, converts to uppercase
    """
    clean_ticker = ticker.strip().upper()
    market_upper = market.strip().upper()

    if market_upper == MARKET_NSE:
        if not clean_ticker.endswith(".NS"):
            # If user entered .BO accidentally for NSE, fix it
            if clean_ticker.endswith(".BO"):
                clean_ticker = clean_ticker[:-3] + ".NS"
            else:
                clean_ticker = f"{clean_ticker}.NS"
    elif market_upper == MARKET_BSE:
        if not clean_ticker.endswith(".BO"):
            if clean_ticker.endswith(".NS"):
                clean_ticker = clean_ticker[:-3] + ".BO"
            else:
                clean_ticker = f"{clean_ticker}.BO"
    elif market_upper in [MARKET_NYSE, MARKET_NASDAQ]:
        # Strip Indian market suffixes if accidentally added for US stocks
        if clean_ticker.endswith(".NS") or clean_ticker.endswith(".BO"):
            clean_ticker = clean_ticker[:-3]
    return clean_ticker


def infer_market_and_currency(ticker: str) -> Tuple[str, str]:
    """
    Infers the market and currency from a ticker symbol format.
    Returns (market, currency).
    """
    clean_ticker = ticker.strip().upper()
    if clean_ticker.endswith(".NS"):
        return MARKET_NSE, "INR"
    elif clean_ticker.endswith(".BO"):
        return MARKET_BSE, "INR"
    else:
        # Default US stock
        return MARKET_NASDAQ, "USD"


def fetch_stock_quote(ticker: str, market: Optional[str] = None) -> Dict[str, Any]:
    """
    Fetches real-time or latest available market quote for a stock.
    Uses yfinance fast_info with fallbacks to history and info.
    Never fabricates or hardcodes prices.
    
    Returns a dictionary with:
    - ticker: str
    - market: str
    - currency: str
    - current_price: Optional[float]
    - previous_close: Optional[float]
    - day_change: Optional[float]
    - day_change_pct: Optional[float]
    - day_high: Optional[float]
    - day_low: Optional[float]
    - fifty_two_week_high: Optional[float]
    - fifty_two_week_low: Optional[float]
    - volume: Optional[int]
    - company_name: str
    - data_status: str ("Active / Live", "Market Closed / Delayed", "Unavailable")
    - last_updated: str
    - error: Optional[str]
    """
    if market:
        normalized_symbol = normalize_ticker(ticker, market)
        inferred_market = market
        currency = "INR" if market in [MARKET_NSE, MARKET_BSE] else "USD"
    else:
        inferred_market, currency = infer_market_and_currency(ticker)
        normalized_symbol = ticker.strip().upper()

    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    result: Dict[str, Any] = {
        "ticker": normalized_symbol,
        "raw_ticker": ticker.strip().upper(),
        "market": inferred_market,
        "currency": currency,
        "current_price": None,
        "previous_close": None,
        "day_change": None,
        "day_change_pct": None,
        "day_high": None,
        "day_low": None,
        "fifty_two_week_high": None,
        "fifty_two_week_low": None,
        "volume": None,
        "company_name": normalized_symbol,
        "data_status": "Unavailable",
        "last_updated": now_str,
        "error": None,
    }

    try:
        yf_ticker = yf.Ticker(normalized_symbol)
        
        # 1. Attempt fast_info retrieval (fastest and most reliable for real-time prices)
        fast_info = getattr(yf_ticker, "fast_info", None)
        current_price = None
        prev_close = None

        if fast_info:
            try:
                current_price = fast_info.get("lastPrice")
                prev_close = fast_info.get("previousClose")
                result["currency"] = fast_info.get("currency", currency) or currency
                result["day_high"] = fast_info.get("dayHigh")
                result["day_low"] = fast_info.get("dayLow")
                result["fifty_two_week_high"] = fast_info.get("yearHigh")
                result["fifty_two_week_low"] = fast_info.get("yearLow")
                result["volume"] = fast_info.get("lastVolume")
            except Exception:
                pass

        # 2. Fallback to historical daily closing price if fast_info didn't give price
        if current_price is None or current_price <= 0:
            try:
                hist = yf_ticker.history(period="5d", interval="1d")
                if hist is not None and not hist.empty:
                    close_series = hist["Close"].dropna()
                    if len(close_series) > 0:
                        current_price = float(close_series.iloc[-1])
                        if len(close_series) > 1 and (prev_close is None or prev_close <= 0):
                            prev_close = float(close_series.iloc[-2])
                        elif prev_close is None:
                            prev_close = float(hist["Open"].iloc[-1])
                        
                        if result["day_high"] is None:
                            result["day_high"] = float(hist["High"].iloc[-1])
                        if result["day_low"] is None:
                            result["day_low"] = float(hist["Low"].iloc[-1])
                        if result["volume"] is None:
                            result["volume"] = int(hist["Volume"].iloc[-1])
            except Exception:
                pass

        # 3. Fallback to info dictionary if still needed
        if current_price is None or current_price <= 0:
            try:
                info = yf_ticker.info
                if info and isinstance(info, dict):
                    current_price = (
                        info.get("currentPrice")
                        or info.get("regularMarketPrice")
                        or info.get("previousClose")
                    )
                    if prev_close is None:
                        prev_close = info.get("previousClose") or info.get("regularMarketPreviousClose")
                    if not result.get("company_name") or result["company_name"] == normalized_symbol:
                        result["company_name"] = info.get("shortName") or info.get("longName") or normalized_symbol
                    result["currency"] = info.get("currency", result["currency"]) or result["currency"]
            except Exception:
                pass

        # Populate company name if available
        try:
            info = getattr(yf_ticker, "info", {})
            if isinstance(info, dict):
                comp_name = info.get("shortName") or info.get("longName")
                if comp_name:
                    result["company_name"] = comp_name
        except Exception:
            pass

        # Validate price
        if current_price is not None and float(current_price) > 0:
            result["current_price"] = round(float(current_price), 2)
            result["data_status"] = "Active / Available"
            
            if prev_close is not None and float(prev_close) > 0:
                result["previous_close"] = round(float(prev_close), 2)
                change = result["current_price"] - result["previous_close"]
                pct_change = (change / result["previous_close"]) * 100
                result["day_change"] = round(change, 2)
                result["day_change_pct"] = round(pct_change, 2)
        else:
            result["data_status"] = "Unavailable"
            result["error"] = f"No live or historical price found for symbol '{normalized_symbol}'. Please verify the ticker."

    except Exception as exc:
        result["data_status"] = "Unavailable"
        result["error"] = f"Network or market data error: {str(exc)}"

    return result


def validate_ticker(ticker: str, market: str) -> Tuple[bool, str, Dict[str, Any], Optional[str]]:
    """
    Validates a stock ticker by querying yfinance for actual market data.
    Returns: (is_valid, normalized_ticker, quote_data, error_message)
    """
    if not ticker or not ticker.strip():
        return False, ticker, {}, "Stock ticker symbol cannot be empty."

    norm_symbol = normalize_ticker(ticker, market)
    quote = fetch_stock_quote(norm_symbol, market)

    if quote["current_price"] is not None and quote["current_price"] > 0:
        return True, norm_symbol, quote, None
    else:
        err = quote.get("error") or f"Unable to retrieve market data for symbol '{norm_symbol}' on {market}."
        return False, norm_symbol, quote, err


def get_usd_to_inr_rate() -> Tuple[Optional[float], str]:
    """
    Retrieves the current USD to INR exchange rate from yfinance.
    Returns (rate, status_message).
    """
    try:
        usd_inr = yf.Ticker("USDINR=X")
        rate = None
        fast_info = getattr(usd_inr, "fast_info", None)
        if fast_info:
            rate = fast_info.get("lastPrice")
        
        if rate is None or rate <= 0:
            hist = usd_inr.history(period="3d")
            if hist is not None and not hist.empty:
                rate = float(hist["Close"].iloc[-1])
        
        if rate is not None and rate > 0:
            return round(float(rate), 2), f"1 USD = ₹{round(float(rate), 2)} (Live FX Rate via Yahoo Finance)"
        return None, "USD/INR FX rate currently unavailable"
    except Exception as e:
        return None, f"FX rate lookup error: {str(e)}"
