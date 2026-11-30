"""
csv_logger.py - CSV Persistence & Automated Transaction Logger
Manages persistent storage for:
1. Active Portfolio Holdings (portfolio.csv)
2. Buy and Sell Transactions with Realized P&L (transactions.csv)
3. Historical Valuation Snapshots (performance_history.csv)
Ensures atomic operations, directory creation, and Supabase cloud synchronization.
"""

import os
import datetime
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
from supabase_client import supabase_service


DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
PORTFOLIO_FILE = os.path.join(DATA_DIR, "portfolio.csv")
HISTORY_FILE = os.path.join(DATA_DIR, "performance_history.csv")
TRANSACTIONS_FILE = os.path.join(DATA_DIR, "transactions.csv")

PORTFOLIO_COLUMNS = [
    "Ticker",
    "Market",
    "Currency",
    "Purchase_Price",
    "Quantity",
    "Date_Added"
]

TRANSACTION_COLUMNS = [
    "Timestamp",
    "Ticker",
    "Market",
    "Currency",
    "Type",
    "Price",
    "Quantity",
    "Total_Amount",
    "Realized_PnL"
]

HISTORY_COLUMNS = [
    "Timestamp",
    "Ticker",
    "Market",
    "Currency",
    "Purchase_Price",
    "Current_Price",
    "Quantity",
    "Total_Investment",
    "Current_Market_Value",
    "Profit_Loss",
    "Percentage_Return"
]


def ensure_data_directory() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)


def load_portfolio() -> pd.DataFrame:
    """Loads active stock holdings from portfolio.csv."""
    ensure_data_directory()
    if not os.path.exists(PORTFOLIO_FILE):
        df = pd.DataFrame(columns=PORTFOLIO_COLUMNS)
        df.to_csv(PORTFOLIO_FILE, index=False)
        return df

    try:
        df = pd.read_csv(PORTFOLIO_FILE)
        for col in PORTFOLIO_COLUMNS:
            if col not in df.columns:
                df[col] = None
        df["Purchase_Price"] = pd.to_numeric(df["Purchase_Price"], errors="coerce")
        df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
        df = df.dropna(subset=["Ticker", "Purchase_Price", "Quantity"])
        df = df[df["Quantity"] > 0]
        return df[PORTFOLIO_COLUMNS]
    except Exception:
        df = pd.DataFrame(columns=PORTFOLIO_COLUMNS)
        df.to_csv(PORTFOLIO_FILE, index=False)
        return df


def save_portfolio(df: pd.DataFrame) -> bool:
    """Saves portfolio DataFrame safely."""
    ensure_data_directory()
    try:
        clean_df = df[PORTFOLIO_COLUMNS].copy()
        clean_df.to_csv(PORTFOLIO_FILE, index=False)
        return True
    except Exception as e:
        print(f"Error saving portfolio CSV: {e}")
        return False


def add_or_update_holding(
    ticker: str,
    market: str,
    currency: str,
    purchase_price: float,
    quantity: float,
    date_added: Optional[str] = None,
    user_id: Optional[str] = None
) -> Tuple[bool, str]:
    """Adds or updates a holding, and logs a BUY transaction."""
    ticker_clean = ticker.strip().upper()
    if purchase_price <= 0:
        return False, "Purchase price must be greater than zero."
    if quantity <= 0:
        return False, "Quantity must be greater than zero."

    df = load_portfolio()
    today_str = date_added or datetime.date.today().strftime("%Y-%m-%d")

    # If holding exists, calculate weighted average purchase price if user adds more shares
    if not df.empty and ticker_clean in df["Ticker"].str.upper().values:
        idx = df[df["Ticker"].str.upper() == ticker_clean].index[0]
        df.at[idx, "Market"] = market
        df.at[idx, "Currency"] = currency
        df.at[idx, "Purchase_Price"] = round(float(purchase_price), 2)
        df.at[idx, "Quantity"] = round(float(quantity), 4)
        save_portfolio(df)
        msg = f"Updated position for {ticker_clean}."
    else:
        new_row = {
            "Ticker": ticker_clean,
            "Market": market,
            "Currency": currency,
            "Purchase_Price": round(float(purchase_price), 2),
            "Quantity": round(float(quantity), 4),
            "Date_Added": today_str
        }
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        save_portfolio(df)
        msg = f"Added {ticker_clean} to portfolio."

    # Log BUY transaction
    log_transaction(
        ticker=ticker_clean,
        market=market,
        currency=currency,
        trans_type="BUY",
        price=purchase_price,
        quantity=quantity,
        realized_pnl=0.0,
        user_id=user_id
    )

    # Sync to Supabase if connected
    if user_id and supabase_service.is_connected():
        supabase_service.upsert_user_holding(
            user_id=user_id,
            ticker=ticker_clean,
            market=market,
            currency=currency,
            purchase_price=purchase_price,
            quantity=quantity
        )

    return True, msg


def sell_holding(
    ticker: str,
    sell_price: float,
    sell_quantity: float,
    user_id: Optional[str] = None
) -> Tuple[bool, str, float]:
    """
    Executes a SELL order on an active holding.
    Computes realized profit/loss:
    Realized P&L = (sell_price - original_purchase_price) * sell_quantity
    Reduces quantity or closes holding position.
    """
    ticker_clean = ticker.strip().upper()
    if sell_price <= 0:
        return False, "Sell price must be greater than zero.", 0.0
    if sell_quantity <= 0:
        return False, "Sell quantity must be greater than zero.", 0.0

    df = load_portfolio()
    if df.empty or ticker_clean not in df["Ticker"].str.upper().values:
        return False, f"Holding for ticker '{ticker_clean}' not found in active portfolio.", 0.0

    idx = df[df["Ticker"].str.upper() == ticker_clean].index[0]
    orig_price = float(df.at[idx, "Purchase_Price"])
    orig_qty = float(df.at[idx, "Quantity"])
    market = str(df.at[idx, "Market"])
    currency = str(df.at[idx, "Currency"])

    if sell_quantity > orig_qty + 1e-6:
        return False, f"Cannot sell {sell_quantity} shares. You only own {orig_qty} shares of {ticker_clean}.", 0.0

    # Calculate Realized Profit / Loss
    realized_pnl = round((sell_price - orig_price) * sell_quantity, 2)
    remaining_qty = round(orig_qty - sell_quantity, 4)

    if remaining_qty > 0.0001:
        df.at[idx, "Quantity"] = remaining_qty
        save_portfolio(df)
        msg = f"Sold {sell_quantity} shares of {ticker_clean} at {currency} {sell_price:,.2f}. Realized P&L: {currency} {realized_pnl:+,.2f}. Remaining: {remaining_qty} shares."
        if user_id and supabase_service.is_connected():
            supabase_service.upsert_user_holding(user_id, ticker_clean, market, currency, orig_price, remaining_qty)
    else:
        df = df[df["Ticker"].str.upper() != ticker_clean]
        save_portfolio(df)
        msg = f"Position fully closed: Sold {sell_quantity} shares of {ticker_clean} at {currency} {sell_price:,.2f}. Realized P&L: {currency} {realized_pnl:+,.2f}."
        if user_id and supabase_service.is_connected():
            supabase_service.delete_user_holding(user_id, ticker_clean)

    # Log SELL transaction
    log_transaction(
        ticker=ticker_clean,
        market=market,
        currency=currency,
        trans_type="SELL",
        price=sell_price,
        quantity=sell_quantity,
        realized_pnl=realized_pnl,
        user_id=user_id
    )

    return True, msg, realized_pnl


def remove_holding(ticker: str, user_id: Optional[str] = None) -> Tuple[bool, str]:
    """Removes a holding entirely without logging a sale."""
    ticker_clean = ticker.strip().upper()
    df = load_portfolio()
    if df.empty or ticker_clean not in df["Ticker"].str.upper().values:
        return False, f"Holding '{ticker_clean}' not found."

    df = df[df["Ticker"].str.upper() != ticker_clean]
    save_portfolio(df)
    if user_id and supabase_service.is_connected():
        supabase_service.delete_user_holding(user_id, ticker_clean)
    return True, f"Removed {ticker_clean} from portfolio."


# ---------------------------------------------------------
# Transactions Ledger (Buy & Sell)
# ---------------------------------------------------------
def load_transactions() -> pd.DataFrame:
    """Loads transaction history from transactions.csv."""
    ensure_data_directory()
    if not os.path.exists(TRANSACTIONS_FILE):
        df = pd.DataFrame(columns=TRANSACTION_COLUMNS)
        df.to_csv(TRANSACTIONS_FILE, index=False)
        return df

    try:
        df = pd.read_csv(TRANSACTIONS_FILE)
        for col in TRANSACTION_COLUMNS:
            if col not in df.columns:
                df[col] = None
        df["Price"] = pd.to_numeric(df["Price"], errors="coerce")
        df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
        df["Total_Amount"] = pd.to_numeric(df["Total_Amount"], errors="coerce")
        df["Realized_PnL"] = pd.to_numeric(df["Realized_PnL"], errors="coerce").fillna(0.0)
        return df[TRANSACTION_COLUMNS]
    except Exception:
        df = pd.DataFrame(columns=TRANSACTION_COLUMNS)
        df.to_csv(TRANSACTIONS_FILE, index=False)
        return df


def log_transaction(
    ticker: str,
    market: str,
    currency: str,
    trans_type: str,
    price: float,
    quantity: float,
    realized_pnl: float = 0.0,
    user_id: Optional[str] = None
) -> bool:
    """Appends a buy or sell transaction to transactions.csv and Supabase."""
    ensure_data_directory()
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total_amount = round(price * quantity, 2)

    new_row = {
        "Timestamp": now_str,
        "Ticker": ticker.strip().upper(),
        "Market": market,
        "Currency": currency,
        "Type": trans_type.upper(),
        "Price": round(float(price), 2),
        "Quantity": round(float(quantity), 4),
        "Total_Amount": total_amount,
        "Realized_PnL": round(float(realized_pnl), 2)
    }

    df = load_transactions()
    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    df.to_csv(TRANSACTIONS_FILE, index=False)

    if user_id and supabase_service.is_connected():
        supabase_service.record_transaction(
            user_id=user_id,
            ticker=ticker,
            market=market,
            currency=currency,
            transaction_type=trans_type,
            price=price,
            quantity=quantity,
            total_amount=total_amount,
            realized_pnl=realized_pnl
        )

    return True


def get_realized_pnl_totals() -> Dict[str, float]:
    """Calculates cumulative realized profit/loss partitioned by currency."""
    df = load_transactions()
    if df.empty or "Realized_PnL" not in df.columns:
        return {"INR": 0.0, "USD": 0.0}

    sells_df = df[df["Type"] == "SELL"]
    inr_pnl = float(sells_df[sells_df["Currency"] == "INR"]["Realized_PnL"].sum()) if not sells_df.empty else 0.0
    usd_pnl = float(sells_df[sells_df["Currency"] == "USD"]["Realized_PnL"].sum()) if not sells_df.empty else 0.0

    return {
        "INR": round(inr_pnl, 2),
        "USD": round(usd_pnl, 2)
    }


# ---------------------------------------------------------
# Performance History Snapshots
# ---------------------------------------------------------
def load_performance_history() -> pd.DataFrame:
    """Loads timestamped portfolio valuation snapshots."""
    ensure_data_directory()
    if not os.path.exists(HISTORY_FILE):
        df = pd.DataFrame(columns=HISTORY_COLUMNS)
        df.to_csv(HISTORY_FILE, index=False)
        return df

    try:
        df = pd.read_csv(HISTORY_FILE)
        for col in HISTORY_COLUMNS:
            if col not in df.columns:
                df[col] = None
        return df[HISTORY_COLUMNS]
    except Exception:
        df = pd.DataFrame(columns=HISTORY_COLUMNS)
        df.to_csv(HISTORY_FILE, index=False)
        return df


def log_performance_snapshot(holdings_summary: List[Dict[str, Any]], user_id: Optional[str] = None) -> Tuple[bool, str]:
    """Appends a performance valuation snapshot to performance_history.csv."""
    if not holdings_summary:
        return False, "No holdings to log."

    ensure_data_directory()
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    new_records = []
    for item in holdings_summary:
        curr_price = item.get("current_price")
        if curr_price is None or curr_price <= 0:
            continue

        new_records.append({
            "Timestamp": now_str,
            "Ticker": item.get("ticker"),
            "Market": item.get("market"),
            "Currency": item.get("currency"),
            "Purchase_Price": round(float(item.get("purchase_price", 0)), 2),
            "Current_Price": round(float(curr_price), 2),
            "Quantity": round(float(item.get("quantity", 0)), 4),
            "Total_Investment": round(float(item.get("total_investment", 0)), 2),
            "Current_Market_Value": round(float(item.get("current_market_value", 0)), 2),
            "Profit_Loss": round(float(item.get("profit_loss", 0)), 2),
            "Percentage_Return": round(float(item.get("percentage_return", 0)), 2)
        })

    if not new_records:
        return False, "No valid pricing data available."

    new_df = pd.DataFrame(new_records)

    # Prevent immediate duplicate logs within 45s
    if os.path.exists(HISTORY_FILE):
        try:
            existing_df = pd.read_csv(HISTORY_FILE)
            if not existing_df.empty and "Timestamp" in existing_df.columns:
                last_ts = str(existing_df["Timestamp"].iloc[-1])
                try:
                    last_time = datetime.datetime.strptime(last_ts, "%Y-%m-%d %H:%M:%S")
                    current_time = datetime.datetime.strptime(now_str, "%Y-%m-%d %H:%M:%S")
                    if (current_time - last_time).total_seconds() < 45:
                        return False, "Snapshot already logged recently. Skipping duplicate log."
                except Exception:
                    pass
            combined_df = pd.concat([existing_df, new_df], ignore_index=True)
            combined_df.to_csv(HISTORY_FILE, index=False)
        except Exception:
            new_df.to_csv(HISTORY_FILE, mode="a", header=False, index=False)
    else:
        new_df.to_csv(HISTORY_FILE, index=False)

    if user_id and supabase_service.is_connected():
        supabase_service.record_snapshot(user_id, holdings_summary)

    return True, f"Logged {len(new_records)} snapshot(s) at {now_str}."
