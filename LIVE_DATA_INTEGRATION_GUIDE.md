# Live Data Integration Guide

## Overview
The bot now integrates with live streaming data from Redis and uses CSV files for analysis and signal generation.

## 🔧 Configuration Changes

### 1. New Configuration in config.py

```python
# Live Data Configuration (Redis Stream)
LIVE_DATA_PATH = r"C:\Users\prash\Copilot Bots\Data\zerodha_live"
USE_LIVE_CSV_DATA = True  # Use live CSV data from Redis stream

# Redis Configuration for Position Monitoring (Tick Data)
REDIS_HOST = 'localhost'
REDIS_PORT = 6379
REDIS_DB = 0
REDIS_PASSWORD = None  # Set to 'mySecretPassword123' if using password
USE_REDIS_TICK_DATA = True
```

### 2. Data Source Priority

The bot now uses a 3-tier priority system:

1. **Live CSV Data** (Primary for analysis and signals)
   - Path: `C:\Users\prash\Copilot Bots\Data\zerodha_live`
   - Timeframes: 1m, 5m, 15m, 1h, 1d
   - Format: datetime, open, high, low, close, volume

2. **Redis Tick Data** (For real-time position monitoring)
   - Docker Container on port 6379
   - Provides tick-by-tick price updates
   - Used for low-latency position monitoring

3. **yfinance** (Fallback)
   - Used when live data is unavailable

## 📂 CSV File Structure

### Expected Format
```csv
datetime,open,high,low,close,volume
2026-02-01 09:15:00+05:30,1395.4,1400.5,1390.2,1398.6,12345
```

### Directory Structure
```
C:\Users\prash\Copilot Bots\Data\zerodha_live\
├── 1m\
│   ├── RELIANCE.csv
│   ├── TCS.csv
│   └── ...
├── 5m\
│   ├── RELIANCE.csv
│   └── ...
├── 15m\
├── 1h\
└── 1d\
```

## 🐳 Docker Redis Container Setup

Your Docker container should be running with:
- **Port**: 6379
- **Host**: localhost
- **Password**: Optional (configure in config.py)

### Redis Channel Structure
- Channel format: `tick:{SYMBOL}`
- Latest tick key: `latest_tick:{SYMBOL}`

### Tick Data Format (JSON)
```json
{
  "last_price": 1395.4,
  "ltp": 1395.4,
  "timestamp": "2026-02-01T09:15:00",
  "volume": 12345,
  "oi": 0
}
```

## 🚀 Installation Steps

### Step 1: Install Dependencies
```powershell
pip install redis>=5.0.0
```

Or install all requirements:
```powershell
pip install -r requirements.txt
```

### Step 2: Verify Data Path
Ensure CSV files exist in the configured path:
```powershell
Get-ChildItem "C:\Users\prash\Copilot Bots\Data\zerodha_live" -Recurse
```

### Step 3: Test Configuration
Run the test script to verify everything is working:
```powershell
python test_live_data.py
```

### Step 4: Start the Bot
```powershell
python scanner.py
```

## 🔍 How It Works

### Signal Generation (Analysis)
1. Bot scans symbols during trading hours
2. Loads latest CSV data from `LIVE_DATA_PATH/{timeframe}/{SYMBOL}.csv`
3. Calculates technical indicators (RSI, MACD, EMA, ADX, etc.)
4. Generates buy/sell signals based on confluence score
5. Validates signals with multi-timeframe analysis (if enabled)

### Position Monitoring (Real-time)
1. Background thread monitors open positions every 10 seconds
2. Fetches current price using:
   - **Priority 1**: Redis tick data (fastest, real-time)
   - **Priority 2**: Latest 1m CSV data (recent close)
   - **Priority 3**: yfinance (fallback)
3. Checks stop-loss, target, and trailing stop conditions
4. Executes exits when conditions are met

## 📊 Data Flow Diagram

```
Redis Live Stream (Docker)
    ↓
CSV Files (1m, 5m, 15m, 1h, 1d)
    ↓
BestPerformanceBot.load_stock_data()
    ↓
Technical Analysis & Signal Generation
    ↓
Scanner.execute_paper_trade() / execute_live_trade()
    ↓
Position Monitoring (Redis Tick Data)
    ↓
Exit Management (SL/Target/Trailing)
```

## ⚙️ Key Features

### 1. Automatic Failover
- If Redis is unavailable, falls back to CSV data
- If CSV is unavailable, falls back to yfinance
- Graceful degradation ensures bot keeps running

### 2. Low Latency Position Monitoring
- Redis tick data provides sub-second price updates
- Critical for precise stop-loss and target execution
- Minimizes slippage in fast-moving markets

### 3. Historical Data for Analysis
- CSV files provide complete OHLCV data
- Used for calculating indicators (RSI, MACD, ADX, etc.)
- Enables multi-timeframe validation

### 4. Flexible Configuration
- Enable/disable Redis tick data independently
- Enable/disable live CSV data independently
- Easy to switch between live and historical data

## 🔧 Troubleshooting

### Issue: Redis Connection Failed
**Solution**: 
1. Check if Docker container is running:
   ```powershell
   docker ps
   ```
2. Verify port 6379 is accessible
3. Check Redis password in config.py

### Issue: CSV Files Not Found
**Solution**:
1. Verify path in config.py: `LIVE_DATA_PATH`
2. Check if CSV files exist:
   ```powershell
   Get-ChildItem "C:\Users\prash\Copilot Bots\Data\zerodha_live\5m"
   ```
3. Ensure Redis stream is writing CSV files

### Issue: Old Data Warning
**Solution**:
- Check if Redis stream is still running
- Verify CSV files are being updated
- Default max age: 600 minutes (10 hours)
- Configure: `MAX_DATA_AGE_MINUTES` in config.py

### Issue: Module 'redis' Not Found
**Solution**:
```powershell
pip install redis>=5.0.0
```

## 📝 Testing

### Quick Test Commands

1. **Test CSV Format**:
   ```powershell
   python -c "import pandas as pd; df = pd.read_csv(r'C:\Users\prash\Copilot Bots\Data\zerodha_live\5m\RELIANCE.csv'); print(df.tail())"
   ```

2. **Test Redis Connection**:
   ```powershell
   python -c "from redis_subscriber import get_redis_subscriber; r = get_redis_subscriber(); print('Connected!' if r and r.connected else 'Failed')"
   ```

3. **Run Full Test Suite**:
   ```powershell
   python test_live_data.py
   ```

## 🎯 Benefits

1. **Real-time Data**: Live CSV updates from Redis stream
2. **Low Latency**: Tick data for position monitoring (< 1 second)
3. **Reliability**: 3-tier fallback system ensures continuity
4. **Accuracy**: OHLCV data for precise technical analysis
5. **Scalability**: Docker-based architecture for easy deployment

## 📌 Important Notes

- **CSV files should be updated continuously** by your Redis data streaming service
- **Redis tick data is optional** but recommended for better position monitoring
- **Bot will work without Redis** using CSV files and yfinance
- **Multi-timeframe validation** uses different CSV timeframes (5m, 15m, 1h)
- **All timestamps are automatically handled** (timezone-aware or timezone-naive)

## 🔐 Security

- Redis password (if enabled): Configure in `config.py`
- Do not commit credentials to version control
- Use environment variables for production deployment

## 📚 Related Files

- **config.py**: Main configuration
- **redis_subscriber.py**: Redis connection handler
- **best_performance_bot.py**: Data loading and analysis
- **scanner.py**: Main trading loop
- **test_live_data.py**: Test suite
- **requirements.txt**: Python dependencies

---

**Last Updated**: February 1, 2026  
**Version**: 2.0 - Live Data Integration
