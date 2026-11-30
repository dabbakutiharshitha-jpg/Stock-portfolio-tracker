# 📈 Stock Portfolio Performance Tracker

A comprehensive, full-stack investment portfolio tracking web application built with **Python**, **Streamlit**, **yfinance**, **Pandas**, and **Plotly**. 

The platform enables investors to track equities across **Indian (NSE, BSE)** and **US (NYSE, NASDAQ)** stock exchanges in real time, monitor portfolio valuations, calculate individual and aggregate profit/loss metrics, visualize asset allocations, and automatically persist timestamped performance logs to external CSV files.

---

## 1. Project Overview & Objectives

Managing cross-border stock investments often suffers from fragmented data, currency conflation, and lack of historical persistence. The **Stock Portfolio Performance Tracker** addresses these challenges by:
- Seamlessly unifying Indian and US equity tracking under an intuitive fintech dashboard.
- Retrieving **real-time and latest available stock prices** directly from Yahoo Finance without fabricated or hardcoded numbers.
- Enforcing **strict currency separation** between INR (₹) and USD ($), with live-sourced currency conversion for optional consolidated valuation.
- Providing **automated persistence** and **timestamped performance snapshots** to CSV files without overwriting history.
- Delivering high-fidelity interactive financial visualizations (asset allocation donuts, capital vs. market value comparisons, and historical equity curves).

---

## 2. Key Features

- **Multi-Market Support**:
  - **NSE (National Stock Exchange of India)**: e.g., `RELIANCE.NS`, `TCS.NS`, `INFY.NS`
  - **BSE (Bombay Stock Exchange)**: e.g., `RELIANCE.BO`, `TCS.BO`, `INFY.BO`
  - **NYSE & NASDAQ (United States)**: e.g., `AAPL`, `MSFT`, `NVDA`, `GOOGL`
  - Smart ticker normalization automatically formats exchange suffixes.
- **Real-Time Market Data Engine**:
  - Fast quote retrieval utilizing `yfinance` fast info with multi-tier fallback to daily historical close prices.
  - Transparent market status badges: *Active / Live*, *Market Closed / Delayed*, or *Unavailable*.
- **Accurate Valuation & Return Formulas**:
  - Per-holding total investment, current valuation, net profit/loss, and percentage return.
  - Currency-isolated aggregate metrics (INR and USD totals are never directly added).
  - Explicit warning badges when an asset's quote is missing, preventing incomplete totals from being misrepresented as complete.
- **Automated CSV Persistence & Logging**:
  - `data/portfolio.csv`: Tracks active holdings, purchase prices, quantities, and acquisition dates.
  - `data/performance_history.csv`: Automatically records timestamped valuation snapshots upon user portfolio refreshes while skipping rapid duplicates.
- **Interactive Financial Visualizations**:
  - Asset Allocation Pie & Donut Charts.
  - Capital Invested vs. Current Market Value Grouped Bar Charts.
  - Stock-wise Percentage Return Diverging Bar Charts (Green for gains, Red for losses).
  - Historical Portfolio Valuation Multi-Line Timeline Chart.
- **Position Management & CSV Export**:
  - In-place modification of purchase prices and quantities.
  - Position liquidation and removal with confirmation.
  - One-click direct CSV download for both current portfolio and historical performance logs.

---

## 3. Technology Stack

| Component | Technology | Description |
| :--- | :--- | :--- |
| **Language** | Python 3 | Core backend and mathematical engine |
| **Web Framework** | Streamlit | Responsive, high-performance UI and web server |
| **Market Data** | yfinance | Yahoo Finance market price & historical quote API |
| **Data Processing** | Pandas | Tabular data manipulation, aggregation, and analysis |
| **Interactive Charts** | Plotly | Financial charts and asset allocation diagrams |
| **Persistence** | CSV (Standard I/O) | Resilient, schema-enforced external storage |
| **Testing** | Pytest | Automated unit and integration test suite |

---

## 4. Project Directory Structure

```text
Stock-Portfolio-Performance/
│
├── app.py                      # Main Streamlit web application & fintech UI dashboard
├── portfolio.py                # Investment valuation engine, P&L formulas & schema contract
├── stock_data.py               # yfinance real market data fetcher & ticker normalizer
├── csv_logger.py               # CSV & PostgreSQL persistence, Buy/Sell ledger & snapshots
├── supabase_client.py          # Supabase Auth & Cloud PostgreSQL persistence adapter
├── supabase_schema.sql         # Production PostgreSQL schema with Row Level Security (RLS)
├── requirements.txt            # Python dependencies
├── README.md                   # Comprehensive project documentation
├── .gitignore                  # Git ignore rules for Python, cache, and OS files
│
├── data/
│   ├── .gitkeep
│   ├── portfolio.csv           # Persistent user portfolio holdings
│   ├── transactions.csv        # Buy and Sell execution ledger with Realized P&L
│   └── performance_history.csv # Timestamped valuation history snapshots
│
├── screenshots/
│   ├── .gitkeep
│   └── dashboard_preview.png   # High-resolution dashboard visualization preview
│
└── tests/
    ├── test_portfolio.py       # Core valuation & currency separation tests
    ├── test_e2e_workflows.py   # Full lifecycle simulation tests
    └── test_transactions.py    # Buy/Sell execution & Realized P&L tests
```

---

## 5. Mathematical Formulas & Sample Calculations

For each holding $i$ with Purchase Price $P_i$, Current Market Price $C_i$, and Share Quantity $Q_i$:

1. **Total Purchase Investment**:
   $$\text{Total Investment}_i = P_i \times Q_i$$
2. **Current Market Value**:
   $$\text{Current Market Value}_i = C_i \times Q_i$$
3. **Net Profit / Loss**:
   $$\text{Profit / Loss}_i = \text{Current Market Value}_i - \text{Total Investment}_i$$
4. **Percentage Return (%)**:
   $$\text{Percentage Return}_i = \left( \frac{\text{Profit / Loss}_i}{\text{Total Investment}_i} \right) \times 100$$

### Sample Calculation Walkthrough

| Stock Ticker | Market | Currency | Purchase Price ($P$) | Current Price ($C$) | Quantity ($Q$) | Total Invested | Market Value | Profit / Loss | Return % |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **RELIANCE.NS** | NSE | INR | ₹1,250.00 | ₹1,377.50 | 15.0 | ₹18,750.00 | ₹20,662.50 | +₹1,912.50 | **+10.20%** |
| **AAPL** | NASDAQ | USD | \$210.00 | \$342.56 | 10.0 | \$2,100.00 | \$3,425.60 | +\$1,325.60 | **+63.12%** |

---

## 6. CSV Data Storage Schema

### 1. `data/portfolio.csv`
Preserves current user holdings:
- `Ticker`: Standardized symbol (e.g., `RELIANCE.NS`, `AAPL`).
- `Market`: Selected exchange (`NSE`, `BSE`, `NYSE`, `NASDAQ`).
- `Currency`: Base currency (`INR` or `USD`).
- `Purchase_Price`: Weighted acquisition price per share.
- `Quantity`: Number of shares held.
- `Date_Added`: Date when the position was entered.

### 2. `data/performance_history.csv`
Preserves immutable timestamped portfolio snapshots:
- `Timestamp`: Formatted date and time (`YYYY-MM-DD HH:MM:SS`).
- `Ticker`: Standardized symbol.
- `Market`: Exchange.
- `Currency`: Base currency.
- `Purchase_Price`: Acquisition price.
- `Current_Price`: Live market price at snapshot time.
- `Quantity`: Shares owned.
- `Total_Investment`: Total capital allocated.
- `Current_Market_Value`: Worth at snapshot time.
- `Profit_Loss`: Net gain/loss at snapshot time.
- `Percentage_Return`: Percentage return at snapshot time.

---

## 7. Installation & Setup Instructions

### Prerequisites
- Python 3.9+ (Tested on Python 3.14)
- Internet connection for fetching real-time market quotes via Yahoo Finance

### Step 1: Clone or Navigate to the Workspace
```bash
git clone <repository-url>
cd "Stock portfolio performancetracker"
```

### Step 2: Install Required Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Launch the Streamlit Web Application
```bash
streamlit run app.py
```

The application will launch in your default web browser at `http://localhost:8501`.

---

## 8. Executing the Test Suite

The project includes an automated test suite covering ticker normalization, market inference, financial calculation formulas, currency separation, CSV persistence, and duplicate logging prevention.

To run the tests:
```bash
pytest tests/test_portfolio.py -v
```

### Test Results
```text
tests/test_e2e_workflows.py::test_complete_portfolio_lifecycle PASSED    [  7%]
tests/test_portfolio.py::test_ticker_normalization PASSED                [ 15%]
tests/test_portfolio.py::test_infer_market_and_currency PASSED           [ 23%]
tests/test_portfolio.py::test_holding_calculations_gain PASSED           [ 30%]
tests/test_portfolio.py::test_holding_calculations_loss PASSED           [ 38%]
tests/test_portfolio.py::test_holding_calculations_zero_or_negative PASSED [ 46%]
tests/test_portfolio.py::test_portfolio_currency_separation PASSED       [ 53%]
tests/test_portfolio.py::test_incomplete_portfolio_valuation PASSED      [ 61%]
tests/test_portfolio.py::test_csv_persistence_crud PASSED                [ 69%]
tests/test_portfolio.py::test_csv_performance_logging_and_duplicate_prevention PASSED [ 76%]
tests/test_portfolio.py::test_input_validation PASSED                    [ 84%]
tests/test_transactions.py::test_buy_and_sell_with_realized_pnl PASSED   [ 92%]
tests/test_transactions.py::test_evaluate_portfolio_realized_contract PASSED [100%]

======================== 13 passed in 6.45s ========================
```

---

## 9. Dashboard Preview

![Stock Portfolio Performance Tracker Dashboard](screenshots/dashboard_preview.png)

---

## 10. Limitations & Financial Disclaimer

- **Market Data Latency**: Market data is sourced via `yfinance` from Yahoo Finance. Depending on exchange policies, free quotes for certain equity exchanges may be delayed by up to 15 minutes during active market hours.
- **No Fabricated Data**: The system strictly refuses to substitute fabricated or hardcoded stock prices. If a symbol is delisted or the API experiences an outage, the system will explicitly report the position as *Unavailable* and exclude it from complete valuation.
- **Educational & Personal Tracking**: This software is intended solely for investment tracking and educational analysis. It does not constitute registered financial, investment, tax, or legal advice.
