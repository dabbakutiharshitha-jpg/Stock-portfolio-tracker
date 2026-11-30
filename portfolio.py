"""
portfolio.py - Investment Portfolio Valuation & Analytics Engine
Calculates per-stock and aggregate portfolio metrics:
- Total purchase investment = Purchase Price * Quantity
- Current market value = Current Price * Quantity
- Unrealized Profit/Loss = Current Market Value - Total Investment
- Realized Profit/Loss = Realized gains/losses from completed sales
- Percentage Return = (Unrealized Profit/Loss / Total Investment) * 100
- Intraday Gain/Loss = Sum of (Day Change * Quantity) when reliable

Enforces strict currency separation (INR vs USD) and guarantees a consistent data contract.
"""

from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
from stock_data import fetch_stock_quote, get_usd_to_inr_rate


def create_empty_summary(currency_code: str) -> Dict[str, Any]:
    """Guaranteed baseline summary schema."""
    return {
        "currency": currency_code,
        "total_investment": 0.0,
        "current_market_value": 0.0,
        "profit_loss": 0.0,
        "unrealized_profit_loss": 0.0,
        "realized_profit_loss": 0.0,
        "percentage_return": 0.0,
        "day_gain_loss": None,
        "day_gain_loss_pct": None,
        "day_change_reliable": False,
        "holdings_count": 0,
        "complete_holdings_count": 0,
        "is_complete": True,
        "missing_tickers": [],
        "best_performer": None,
        "worst_performer": None
    }


def calculate_holding_metrics(
    purchase_price: float,
    current_price: Optional[float],
    quantity: float
) -> Dict[str, Optional[float]]:
    """Calculates performance metrics for an individual stock holding."""
    if purchase_price <= 0 or quantity <= 0:
        return {
            "total_investment": 0.0,
            "current_market_value": None,
            "profit_loss": None,
            "percentage_return": None
        }

    total_investment = round(purchase_price * quantity, 2)

    if current_price is None or current_price <= 0:
        return {
            "total_investment": total_investment,
            "current_market_value": None,
            "profit_loss": None,
            "percentage_return": None
        }

    current_market_value = round(current_price * quantity, 2)
    profit_loss = round(current_market_value - total_investment, 2)
    
    if total_investment > 0:
        percentage_return = round((profit_loss / total_investment) * 100, 2)
    else:
        percentage_return = 0.0

    return {
        "total_investment": total_investment,
        "current_market_value": current_market_value,
        "profit_loss": profit_loss,
        "percentage_return": percentage_return
    }


def evaluate_portfolio(
    portfolio_df: pd.DataFrame,
    quotes_cache: Optional[Dict[str, Dict[str, Any]]] = None,
    fx_rate: Optional[float] = None,
    fx_status: Optional[str] = None,
    realized_pnl_map: Optional[Dict[str, float]] = None
) -> Dict[str, Any]:
    """
    Evaluates the complete portfolio with real market data.
    Guarantees strict schema contract for INR, USD, and Consolidated summaries.
    """
    if quotes_cache is None:
        quotes_cache = {}

    if realized_pnl_map is None:
        try:
            import csv_logger
            realized_pnl_map = csv_logger.get_realized_pnl_totals()
        except Exception:
            realized_pnl_map = {"INR": 0.0, "USD": 0.0}

    holdings_details: List[Dict[str, Any]] = []

    if portfolio_df.empty:
        inr_s = create_empty_summary("INR")
        inr_s["realized_profit_loss"] = realized_pnl_map.get("INR", 0.0)
        usd_s = create_empty_summary("USD")
        usd_s["realized_profit_loss"] = realized_pnl_map.get("USD", 0.0)

        return {
            "inr_summary": inr_s,
            "usd_summary": usd_s,
            "holdings_details": [],
            "fx_rate": fx_rate,
            "fx_status": fx_status or "No holdings",
            "combined_summary_inr": None
        }

    # Evaluate each active holding
    for _, row in portfolio_df.iterrows():
        ticker = str(row["Ticker"]).strip().upper()
        market = str(row["Market"]).strip().upper()
        currency = str(row["Currency"]).strip().upper()
        purchase_price = float(row["Purchase_Price"])
        quantity = float(row["Quantity"])
        date_added = str(row.get("Date_Added", ""))

        if ticker in quotes_cache:
            quote = quotes_cache[ticker]
        else:
            quote = fetch_stock_quote(ticker, market)
            quotes_cache[ticker] = quote

        current_price = quote.get("current_price")
        company_name = quote.get("company_name", ticker)
        data_status = quote.get("data_status", "Unavailable")
        day_change = quote.get("day_change")
        day_change_pct = quote.get("day_change_pct")

        metrics = calculate_holding_metrics(purchase_price, current_price, quantity)

        holding_dict = {
            "ticker": ticker,
            "market": market,
            "currency": currency,
            "company_name": company_name,
            "purchase_price": purchase_price,
            "current_price": current_price,
            "quantity": quantity,
            "date_added": date_added,
            "total_investment": metrics["total_investment"],
            "current_market_value": metrics["current_market_value"],
            "profit_loss": metrics["profit_loss"],
            "unrealized_profit_loss": metrics["profit_loss"],
            "percentage_return": metrics["percentage_return"],
            "day_change": day_change,
            "day_change_pct": day_change_pct,
            "data_status": data_status,
            "has_valid_price": current_price is not None and current_price > 0,
            "error": quote.get("error")
        }
        holdings_details.append(holding_dict)

    # Partition holdings by currency
    inr_holdings = [h for h in holdings_details if h["currency"] == "INR"]
    usd_holdings = [h for h in holdings_details if h["currency"] == "USD"]

    def aggregate_currency_group(holdings: List[Dict[str, Any]], curr_code: str) -> Dict[str, Any]:
        summary = create_empty_summary(curr_code)
        summary["realized_profit_loss"] = realized_pnl_map.get(curr_code, 0.0)

        if not holdings:
            return summary

        total_inv = sum(h["total_investment"] for h in holdings)
        valid_holdings = [h for h in holdings if h["has_valid_price"]]
        missing_tickers = [h["ticker"] for h in holdings if not h["has_valid_price"]]
        is_complete = len(missing_tickers) == 0

        current_val = sum(h["current_market_value"] for h in valid_holdings if h["current_market_value"] is not None)
        valid_inv_for_val = sum(h["total_investment"] for h in valid_holdings)

        # Intraday Gain / Loss
        day_chg_items = [h for h in valid_holdings if h.get("day_change") is not None]
        day_change_reliable = (len(day_chg_items) == len(valid_holdings)) and len(valid_holdings) > 0
        if day_change_reliable:
            day_gain_loss = round(sum(h["day_change"] * h["quantity"] for h in valid_holdings), 2)
            prev_val = current_val - day_gain_loss
            day_gain_loss_pct = round((day_gain_loss / prev_val) * 100, 2) if prev_val > 0 else 0.0
        else:
            day_gain_loss = None
            day_gain_loss_pct = None

        if is_complete:
            unrealized_pnl = round(current_val - total_inv, 2)
            pct_ret = round((unrealized_pnl / total_inv) * 100, 2) if total_inv > 0 else 0.0
        else:
            unrealized_pnl = round(current_val - valid_inv_for_val, 2)
            pct_ret = round((unrealized_pnl / valid_inv_for_val) * 100, 2) if valid_inv_for_val > 0 else 0.0

        valid_with_returns = [h for h in valid_holdings if h["percentage_return"] is not None]
        best_performer = max(valid_with_returns, key=lambda x: x["percentage_return"]) if valid_with_returns else None
        worst_performer = min(valid_with_returns, key=lambda x: x["percentage_return"]) if valid_with_returns else None

        summary.update({
            "total_investment": round(total_inv, 2),
            "current_market_value": round(current_val, 2),
            "profit_loss": unrealized_pnl,
            "unrealized_profit_loss": unrealized_pnl,
            "percentage_return": pct_ret,
            "day_gain_loss": day_gain_loss,
            "day_gain_loss_pct": day_gain_loss_pct,
            "day_change_reliable": day_change_reliable,
            "holdings_count": len(holdings),
            "complete_holdings_count": len(valid_holdings),
            "is_complete": is_complete,
            "missing_tickers": missing_tickers,
            "best_performer": best_performer,
            "worst_performer": worst_performer
        })
        return summary

    inr_summary = aggregate_currency_group(inr_holdings, "INR")
    usd_summary = aggregate_currency_group(usd_holdings, "USD")

    # Fetch live USD to INR exchange rate for optional sourced conversion if not provided
    if fx_rate is None:
        fx_rate, fx_status = get_usd_to_inr_rate()
    elif fx_status is None:
        fx_status = f"1 USD = ₹{fx_rate} (Provided FX Rate)"

    combined_summary_inr = None
    if fx_rate and fx_rate > 0:
        usd_inv_inr = usd_summary["total_investment"] * fx_rate
        usd_val_inr = usd_summary["current_market_value"] * fx_rate
        usd_realized_inr = usd_summary["realized_profit_loss"] * fx_rate
        total_inv_converted = round(inr_summary["total_investment"] + usd_inv_inr, 2)
        total_val_converted = round(inr_summary["current_market_value"] + usd_val_inr, 2)
        total_pnl_converted = round(total_val_converted - total_inv_converted, 2)
        total_ret_converted = round((total_pnl_converted / total_inv_converted) * 100, 2) if total_inv_converted > 0 else 0.0
        total_realized_converted = round(inr_summary["realized_profit_loss"] + usd_realized_inr, 2)

        combined_summary_inr = {
            "currency": "INR (USD Converted)",
            "fx_rate": fx_rate,
            "fx_status": fx_status,
            "total_investment": total_inv_converted,
            "current_market_value": total_val_converted,
            "profit_loss": total_pnl_converted,
            "unrealized_profit_loss": total_pnl_converted,
            "realized_profit_loss": total_realized_converted,
            "percentage_return": total_ret_converted,
            "day_change_reliable": inr_summary["day_change_reliable"] and usd_summary["day_change_reliable"],
            "is_complete": inr_summary["is_complete"] and usd_summary["is_complete"],
            "missing_tickers": inr_summary["missing_tickers"] + usd_summary["missing_tickers"]
        }

    return {
        "inr_summary": inr_summary,
        "usd_summary": usd_summary,
        "holdings_details": holdings_details,
        "fx_rate": fx_rate,
        "fx_status": fx_status,
        "combined_summary_inr": combined_summary_inr
    }
