# Live Data Integration - Architecture Diagram

```
┌──────────────────────────────────────────────────────────────────────────┐
│                         ZERODHA LIVE DATA STREAM                         │
│                         (Docker Container)                               │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
                    ▼                               ▼
        ┌─────────────────────┐         ┌──────────────────────┐
        │   Redis Server      │         │   CSV File Writer    │
        │   (Port: 6379)      │         │                      │
        │                     │         │   Writes to:         │
        │ Channels:           │         │   C:\...\zerodha_    │
        │  tick:RELIANCE      │         │         live\        │
        │  tick:TCS           │         │   ├── 1m\           │
        │  tick:INFY          │         │   ├── 5m\           │
        │  ...                │         │   ├── 15m\          │
        │                     │         │   ├── 1h\           │
        │ Keys:               │         │   └── 1d\           │
        │  latest_tick:       │         │                      │
        │    RELIANCE         │         │   Format:            │
        │  latest_tick:TCS    │         │   SYMBOL.csv         │
        └─────────────────────┘         └──────────────────────┘
                    │                               │
                    │                               │
        ┌───────────┴───────────┐      ┌────────────┴─────────────┐
        │                       │      │                          │
        ▼                       │      ▼                          │
┌──────────────────┐            │  ┌──────────────────────┐      │
│ Redis Subscriber │            │  │ BestPerformanceBot   │      │
│ (redis_          │            │  │                      │      │
│  subscriber.py)  │            │  │ load_stock_data()    │      │
│                  │            │  │ - Reads CSV files    │      │
│ Features:        │            │  │ - Calculates         │      │
│ - Subscribe to   │            │  │   indicators         │      │
│   channels       │            │  │ - Generates signals  │      │
│ - Get latest tick│            │  │                      │      │
│ - Get LTP        │            │  │ Indicators:          │      │
│ - Real-time      │            │  │ - RSI, MACD          │      │
│   streaming      │            │  │ - EMA (9,21,50)      │      │
│                  │            │  │ - ADX, ATR           │      │
│ Fallback: None   │            │  │ - Volume Analysis    │      │
│                  │            │  │                      │      │
└──────────────────┘            │  │ Fallback: yfinance   │      │
        │                       │  └──────────────────────┘      │
        │                       │              │                 │
        │                       │              │                 │
        │                       │              ▼                 │
        │                       │  ┌──────────────────────┐      │
        │                       │  │ Signal Generation    │      │
        │                       │  │                      │      │
        │                       │  │ - Confluence Score   │      │
        │                       │  │ - MTF Validation     │      │
        │                       │  │ - Risk-Reward Calc   │      │
        │                       │  │                      │      │
        │                       │  │ Output: BUY/SELL     │      │
        │                       │  └──────────────────────┘      │
        │                       │              │                 │
        │                       │              │                 │
        │                       └──────────────┼─────────────────┘
        │                                      │
        │                                      ▼
        │                       ┌──────────────────────────────────┐
        │                       │      Scanner (scanner.py)        │
        │                       │                                  │
        │                       │  Main Loop:                      │
        │                       │  1. Scan all symbols             │
        │                       │  2. Get signals from Bot         │
        │                       │  3. Execute trades               │
        │                       │  4. Monitor positions            │
        │                       │                                  │
        │                       │  Features:                       │
        │                       │  - Paper/Live Trading            │
        │                       │  - Position Management           │
        │                       │  - Stop Loss / Targets           │
        │                       │  - Trailing Stop                 │
        │                       │  - Daily Reports                 │
        │                       └──────────────────────────────────┘
        │                                      │
        │                                      │
        └──────────────────────────────────────┤
                                               │
                                               ▼
                        ┌────────────────────────────────────┐
                        │   Position Monitoring Thread       │
                        │   (Every 10 seconds)               │
                        │                                    │
                        │   get_live_price() priority:       │
                        │   1. Redis tick data ← FASTEST     │
                        │   2. Live CSV (1m)                 │
                        │   3. yfinance API                  │
                        │                                    │
                        │   Checks:                          │
                        │   - Stop Loss hit?                 │
                        │   - Target reached?                │
                        │   - Trailing stop triggered?       │
                        │   - Partial profit booking?        │
                        │                                    │
                        │   Actions:                         │
                        │   - Exit position                  │
                        │   - Move stop to breakeven         │
                        │   - Book partial profits           │
                        │   - Update peak price              │
                        └────────────────────────────────────┘
                                               │
                                               ▼
                        ┌────────────────────────────────────┐
                        │   Trade Logs & Reporting           │
                        │                                    │
                        │   CSV Files:                       │
                        │   - Trade_Log_DDMMYY.csv          │
                        │   - Positions_Log_DDMMYY.csv      │
                        │                                    │
                        │   JSON Files:                      │
                        │   - positions.json                 │
                        │   - trades_history.json            │
                        │                                    │
                        │   Email Reports:                   │
                        │   - Daily summary at 15:34         │
                        │   - Attachments (CSV logs)         │
                        │   - P&L statistics                 │
                        └────────────────────────────────────┘
```

## Data Flow for Signal Generation

```
Step 1: Load Data
    CSV File (zerodha_live/5m/RELIANCE.csv)
    ↓
    datetime,open,high,low,close,volume
    ↓
    Parsed DataFrame with timestamp

Step 2: Calculate Indicators
    RSI (14)         → Momentum
    MACD (12,26,9)   → Trend
    EMA (9,21,50)    → Trend Direction
    ADX (14)         → Trend Strength
    ATR (14)         → Volatility
    Volume Ratio     → Volume Confirmation

Step 3: Calculate Confluence Score (0-100)
    RSI Condition         → 15 points
    MACD Condition        → 25 points (20+5 bonus)
    EMA Trend             → 20 points
    Volume Confirmation   → 15 points
    Price vs Pivot        → 10 points
    Candlestick Pattern   → 10 points
    Trend Strength        → 10 points
    ────────────────────────────────
    Total Score           → Max 100

Step 4: Multi-Timeframe Validation (Optional)
    Check 15m timeframe
    Check 1h timeframe
    ↓
    Align? Yes → Signal APPROVED
    Align? No  → Signal REJECTED

Step 5: Generate Signal
    {
        'symbol': 'RELIANCE',
        'signal': 'BUY',
        'entry_price': 1395.40,
        'stop_loss': 1385.30,
        'target': 1415.60,
        'confluence_score': 85,
        'rsi': 42.5,
        'macd': 2.34,
        'trend': 'BULLISH',
        'mtf_validated': True
    }
```

## Data Flow for Position Monitoring

```
Position Opened
    ↓
Every 10 seconds...
    ↓
┌─────────────────────────────────────┐
│ Get Current Price (3-tier)          │
│                                     │
│ Try 1: Redis Tick Data              │
│   ├─ Success? → Use LTP             │
│   └─ Failed?  → Try 2               │
│                                     │
│ Try 2: Live CSV (1m)                │
│   ├─ Success? → Use last close      │
│   └─ Failed?  → Try 3               │
│                                     │
│ Try 3: yfinance API                 │
│   ├─ Success? → Use current price   │
│   └─ Failed?  → Skip this check     │
└─────────────────────────────────────┘
    ↓
Current Price = 1402.50
    ↓
┌─────────────────────────────────────┐
│ Check Exit Conditions               │
│                                     │
│ 1. Stop Loss Hit?                   │
│    1402.50 <= 1385.30? NO           │
│                                     │
│ 2. Target Reached?                  │
│    1402.50 >= 1415.60? NO           │
│                                     │
│ 3. Partial Target (50%)?            │
│    1402.50 >= 1405.50? NO           │
│    (1395.40 + 50% of 20.20)         │
│                                     │
│ 4. Trailing Stop?                   │
│    After 50% target reached         │
│    Trail by 1.5%                    │
└─────────────────────────────────────┘
    ↓
No Exit → Continue Monitoring
    ↓
Update Peak Price if Higher
    ↓
Save Position State
    ↓
Log to Positions_Log_DDMMYY.csv
```

## Configuration Priority System

```
config.py
    ├── USE_LIVE_CSV_DATA = True
    │       ↓
    │   CSV files from Redis stream
    │   (For signal generation)
    │
    ├── USE_REDIS_TICK_DATA = True
    │       ↓
    │   Tick data from Redis
    │   (For position monitoring)
    │
    └── DATA_SOURCE_PRIORITY = ['live_csv', 'redis_tick', 'yfinance']
            ↓
        Automatic fallback chain
```

## Error Handling & Fallback

```
Scenario 1: Redis Not Available
    ├─ Signal Generation: Use CSV files (if available) or yfinance
    ├─ Position Monitoring: Use CSV files or yfinance
    └─ Bot continues working with degraded performance

Scenario 2: CSV Files Missing
    ├─ Signal Generation: Use yfinance (slower, less accurate)
    ├─ Position Monitoring: Use yfinance
    └─ Warning logged, bot continues

Scenario 3: All Data Sources Failed
    ├─ Skip that symbol for this scan cycle
    ├─ Log error
    └─ Continue with next symbol

Scenario 4: Stale Data Detected
    ├─ Log warning if data > 600 minutes old
    ├─ Still use data (better than nothing)
    └─ Continue monitoring
```

---

**Legend**:
- `┌─┐ └─┘` = Component boundary
- `│ ▼`     = Data flow direction
- `├─`      = Decision branch
- `→`       = Transformation
- `CSV`     = Persistent storage
- `Redis`   = Real-time data stream

