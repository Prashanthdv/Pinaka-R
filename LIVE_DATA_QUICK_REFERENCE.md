# Live Data Integration - Quick Reference Card

## 🚀 Quick Start (3 Steps)

```powershell
# Step 1: Run setup script
setup_live_data.bat

# Step 2: Test configuration
python test_live_data.py

# Step 3: Start bot
python scanner.py
```

---

## 📁 File Locations

| Item | Path |
|------|------|
| Live CSV Data | `C:\Users\prash\Copilot Bots\Data\zerodha_live\` |
| Configuration | `config.py` |
| Redis Subscriber | `redis_subscriber.py` |
| Bot Logic | `best_performance_bot.py` |
| Main Scanner | `scanner.py` |
| Test Script | `test_live_data.py` |

---

## ⚙️ Key Configuration Settings

```python
# In config.py

# Enable live CSV data (from Redis stream)
USE_LIVE_CSV_DATA = True

# Enable Redis tick data (for monitoring)
USE_REDIS_TICK_DATA = True

# Redis connection
REDIS_HOST = 'localhost'
REDIS_PORT = 6379
REDIS_PASSWORD = None  # Set if using password
```

---

## 📊 Data Source Priority

### For Signal Generation (Analysis):
1. **Live CSV** → `C:\...\zerodha_live\{timeframe}\{SYMBOL}.csv`
2. **Legacy CSV** → `C:\...\Data\{date}\{SYMBOL}\{timeframe}.csv`
3. **yfinance API** → Fallback

### For Position Monitoring (Price):
1. **Redis Tick** → Real-time from Docker (fastest)
2. **Live CSV 1m** → Last candle close
3. **yfinance API** → Fallback

---

## 🐳 Docker Requirements

```bash
# Redis container must be running
Port: 6379
Host: localhost
DB: 0
Password: Optional (configure in config.py)
```

---

## 📂 CSV File Structure Required

```
zerodha_live\
├── 1m\
│   ├── RELIANCE.csv
│   ├── TCS.csv
│   └── INFY.csv
├── 5m\
│   └── ...
├── 15m\
│   └── ...
├── 1h\
│   └── ...
└── 1d\
    └── ...
```

### CSV Format:
```csv
datetime,open,high,low,close,volume
2026-02-01 09:15:00+05:30,1395.4,1400.5,1390.2,1398.6,12345
```

---

## 🔍 Troubleshooting Commands

### Check CSV Files Exist
```powershell
Get-ChildItem "C:\Users\prash\Copilot Bots\Data\zerodha_live\5m"
```

### Test CSV Format
```powershell
python -c "import pandas as pd; df = pd.read_csv(r'C:\Users\prash\Copilot Bots\Data\zerodha_live\5m\RELIANCE.csv'); print(df.tail())"
```

### Test Redis Connection
```powershell
python -c "from redis_subscriber import get_redis_subscriber; r = get_redis_subscriber(); print('✅ Connected!' if r and r.connected else '❌ Failed')"
```

### Check Docker Container
```powershell
docker ps | Select-String "6379"
```

---

## ⚠️ Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| Module 'redis' not found | Run: `pip install redis>=5.0.0` |
| CSV files not found | Check `LIVE_DATA_PATH` in config.py |
| Redis connection failed | Verify Docker container running on 6379 |
| Old data warning | Check if Redis stream is updating CSV files |

---

## 📝 Testing Checklist

- [ ] Redis package installed (`pip install redis`)
- [ ] Docker container running (port 6379)
- [ ] CSV files exist in `zerodha_live` folder
- [ ] CSV files have correct format (datetime,open,high,low,close,volume)
- [ ] Test script passes (`python test_live_data.py`)
- [ ] Bot starts without errors (`python scanner.py`)

---

## 🎯 What Changed?

| Component | Before | After |
|-----------|--------|-------|
| Data Source | yfinance only | Live CSV (primary) + Redis tick + yfinance (fallback) |
| Signal Generation | Historical data | Live streaming CSV data |
| Position Monitoring | yfinance (slow) | Redis tick (fast) → CSV → yfinance |
| Latency | ~15-30 seconds | < 1 second (with Redis) |
| Reliability | Single source | 3-tier fallback system |

---

## 📚 Documentation Files

| File | Purpose |
|------|---------|
| `LIVE_DATA_INTEGRATION_GUIDE.md` | Complete setup and usage guide |
| `LIVE_DATA_INTEGRATION_SUMMARY.md` | Summary of all changes |
| `ARCHITECTURE_DIAGRAM.md` | Visual architecture and data flow |
| `LIVE_DATA_QUICK_REFERENCE.md` | This quick reference card |

---

## 🔐 Security Notes

- Redis password: Configure in `config.py` (REDIS_PASSWORD)
- Don't commit credentials to git
- Use environment variables for production

---

## 📞 Support

For issues or questions:
1. Check `LIVE_DATA_INTEGRATION_GUIDE.md`
2. Run `python test_live_data.py` for diagnostics
3. Check bot logs in `logs/` folder

---

## ✅ Success Indicators

When bot starts, you should see:
```
✅ Connected to Redis at localhost:6379
📡 Subscribed to 100/100 symbols on Redis
📊 Redis tick data will be used for position monitoring
🤖 BEST PERFORMANCE BOT - PAPER TRADING MODE
```

When scanning:
```
📊 Loaded live data for RELIANCE (5m) from Redis stream
```

When monitoring positions:
```
📈 RELIANCE - Current: ₹1402.50 | Entry: ₹1395.40 | P&L: +₹710.00 (+0.51%)
   Source: Redis tick data (real-time)
```

---

**Last Updated**: February 1, 2026  
**Version**: 2.0 - Live Data Integration
