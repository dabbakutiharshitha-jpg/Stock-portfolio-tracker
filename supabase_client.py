"""
supabase_client.py - Supabase Authentication & PostgreSQL Persistence Client
Provides authentication, Row Level Security (RLS) enforcement, and dual-mode
persistence (Supabase Cloud PostgreSQL + Local Fallback).
"""

import os
import datetime
from typing import Dict, Any, Optional, Tuple, List
import pandas as pd

# Check for supabase package
try:
    from supabase import create_client, Client
    SUPABASE_PACKAGE_AVAILABLE = True
except ImportError:
    SUPABASE_PACKAGE_AVAILABLE = False
    Client = Any


class SupabaseService:
    def __init__(self):
        self.url: Optional[str] = os.environ.get("SUPABASE_URL")
        self.key: Optional[str] = os.environ.get("SUPABASE_KEY") or os.environ.get("SUPABASE_ANON_KEY")
        self.client: Optional[Client] = None
        self._init_client()

    def _init_client(self):
        if SUPABASE_PACKAGE_AVAILABLE and self.url and self.key:
            try:
                self.client = create_client(self.url, self.key)
            except Exception as e:
                print(f"Failed to initialize Supabase client: {e}")
                self.client = None
        else:
            self.client = None

    def configure(self, url: str, key: str) -> bool:
        """Dynamically configure Supabase credentials at runtime."""
        self.url = url.strip()
        self.key = key.strip()
        os.environ["SUPABASE_URL"] = self.url
        os.environ["SUPABASE_KEY"] = self.key
        self._init_client()
        return self.is_connected()

    def is_connected(self) -> bool:
        """Returns True if a live Supabase client is connected."""
        return self.client is not None

    # -----------------------------------------------------
    # Authentication Methods
    # -----------------------------------------------------
    def sign_up(self, email: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Registers a new user with Supabase Auth."""
        if not self.is_connected():
            return False, "Supabase credentials not configured. Using local session mode.", None

        try:
            res = self.client.auth.sign_up({"email": email, "password": password})
            if res and res.user:
                return True, "Registration successful! You can now log in.", {
                    "id": str(res.user.id),
                    "email": res.user.email
                }
            return False, "Registration failed. Please check your credentials.", None
        except Exception as e:
            return False, f"Sign up error: {str(e)}", None

    def sign_in(self, email: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Authenticates an existing user with Supabase Auth."""
        if not self.is_connected():
            return False, "Supabase credentials not configured.", None

        try:
            res = self.client.auth.sign_in_with_password({"email": email, "password": password})
            if res and res.user:
                return True, "Logged in successfully.", {
                    "id": str(res.user.id),
                    "email": res.user.email,
                    "access_token": getattr(res.session, "access_token", None)
                }
            return False, "Invalid email or password.", None
        except Exception as e:
            return False, f"Login error: {str(e)}", None

    def sign_out(self) -> bool:
        """Signs out the current user session."""
        if self.is_connected():
            try:
                self.client.auth.sign_out()
                return True
            except Exception:
                return False
        return True

    # -----------------------------------------------------
    # Holdings & Portfolio Database Persistence
    # -----------------------------------------------------
    def get_user_holdings(self, user_id: str) -> List[Dict[str, Any]]:
        """Retrieves active holdings for a specific user from Supabase PostgreSQL."""
        if not self.is_connected() or not user_id:
            return []

        try:
            res = self.client.table("holdings").select("*").eq("user_id", user_id).execute()
            return res.data or []
        except Exception as e:
            print(f"Error fetching holdings from Supabase: {e}")
            return []

    def upsert_user_holding(
        self,
        user_id: str,
        ticker: str,
        market: str,
        currency: str,
        purchase_price: float,
        quantity: float
    ) -> bool:
        """Upserts a holding position for the authenticated user in Supabase."""
        if not self.is_connected() or not user_id:
            return False

        try:
            payload = {
                "user_id": user_id,
                "ticker": ticker.strip().upper(),
                "market": market,
                "currency": currency,
                "purchase_price": float(purchase_price),
                "quantity": float(quantity),
                "updated_at": datetime.datetime.now().isoformat()
            }
            self.client.table("holdings").upsert(payload, on_conflict="user_id,ticker").execute()
            return True
        except Exception as e:
            print(f"Error upserting holding to Supabase: {e}")
            return False

    def delete_user_holding(self, user_id: str, ticker: str) -> bool:
        """Deletes a holding for the user in Supabase."""
        if not self.is_connected() or not user_id:
            return False

        try:
            self.client.table("holdings").delete().eq("user_id", user_id).eq("ticker", ticker.strip().upper()).execute()
            return True
        except Exception as e:
            print(f"Error deleting holding from Supabase: {e}")
            return False

    # -----------------------------------------------------
    # Transactions (Buy & Sell with Realized P&L)
    # -----------------------------------------------------
    def record_transaction(
        self,
        user_id: str,
        ticker: str,
        market: str,
        currency: str,
        transaction_type: str,
        price: float,
        quantity: float,
        total_amount: float,
        realized_pnl: float = 0.0
    ) -> bool:
        """Records a buy or sell transaction in Supabase PostgreSQL."""
        if not self.is_connected() or not user_id:
            return False

        try:
            payload = {
                "user_id": user_id,
                "ticker": ticker.strip().upper(),
                "market": market,
                "currency": currency,
                "transaction_type": transaction_type.upper(),
                "price": float(price),
                "quantity": float(quantity),
                "total_amount": float(total_amount),
                "realized_pnl": float(realized_pnl),
                "transaction_date": datetime.datetime.now().isoformat()
            }
            self.client.table("transactions").insert(payload).execute()
            return True
        except Exception as e:
            print(f"Error logging transaction to Supabase: {e}")
            return False

    def get_user_transactions(self, user_id: str) -> List[Dict[str, Any]]:
        """Retrieves transaction history for the user from Supabase."""
        if not self.is_connected() or not user_id:
            return []

        try:
            res = self.client.table("transactions").select("*").eq("user_id", user_id).order("transaction_date", desc=True).execute()
            return res.data or []
        except Exception as e:
            print(f"Error fetching transactions from Supabase: {e}")
            return []

    # -----------------------------------------------------
    # Performance Snapshots
    # -----------------------------------------------------
    def record_snapshot(self, user_id: str, holdings_summary: List[Dict[str, Any]]) -> bool:
        """Records timestamped valuation snapshots in Supabase."""
        if not self.is_connected() or not user_id or not holdings_summary:
            return False

        try:
            now_str = datetime.datetime.now().isoformat()
            rows = []
            for h in holdings_summary:
                if not h.get("has_valid_price"):
                    continue
                rows.append({
                    "user_id": user_id,
                    "snapshot_timestamp": now_str,
                    "ticker": h["ticker"],
                    "market": h["market"],
                    "currency": h["currency"],
                    "purchase_price": float(h["purchase_price"]),
                    "current_price": float(h["current_price"]),
                    "quantity": float(h["quantity"]),
                    "total_investment": float(h["total_investment"]),
                    "current_market_value": float(h["current_market_value"]),
                    "profit_loss": float(h["profit_loss"]),
                    "percentage_return": float(h["percentage_return"])
                })
            if rows:
                self.client.table("performance_snapshots").insert(rows).execute()
            return True
        except Exception as e:
            print(f"Error saving snapshot to Supabase: {e}")
            return False


# Global singleton instance
supabase_service = SupabaseService()
