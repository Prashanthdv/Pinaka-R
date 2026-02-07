# Zerodha Kite Connect Integration Guide

## ✅ Integration Complete

Your trading bot now supports **Zerodha Kite Connect** for live trading on NSE (National Stock Exchange).

---

## 🚀 Quick Start Guide

### Step 1: Install Required Package

```powershell
pip install kiteconnect
```

Or install all requirements:
```powershell
pip install -r requirements.txt
```

### Step 2: Get Zerodha API Credentials

1. **Visit**: https://developers.kite.trade/
2. **Create App**: Login and create a new app
3. **Get Credentials**: Copy your API Key and API Secret

### Step 3: Configure Credentials

Edit **[config.py](config.py)** and add your credentials:

```python
# Zerodha Kite Connect Configuration
KITE_API_KEY = "your_api_key_here"
KITE_API_SECRET = "your_api_secret_here"
KITE_USER_ID = "YOUR_CLIENT_ID"  # Optional (e.g., AB1234)
```

### Step 4: Enable Live Trading

In **[config.py](config.py)**:

```python
# Trading Mode
PAPER_TRADING = False  # Set to False for live trading
```

---

## 🔐 Authentication Process

### First Time Authentication

1. **Start the bot**:
   ```powershell
   python scanner.py
   ```

2. **You'll see**:
   ```
   🔗 Login URL:
   https://kite.zerodha.com/connect/login?api_key=YOUR_KEY&v=3
   ```

3. **Steps**:
   - Copy and paste URL in browser
   - Login to Zerodha
   - After login, you'll be redirected to a URL like:
     ```
     http://127.0.0.1/?request_token=ABC123XYZ...&action=login&status=success
     ```
   - Copy the `request_token` value (ABC123XYZ...)
   
4. **Paste token** in terminal when prompted:
   ```
   Enter request_token: ABC123XYZ...
   ```

5. **Done!** Token is saved and valid for the day

### Daily Re-authentication

- Access tokens expire **daily**
- Bot will prompt for re-authentication each trading day
- Saved in `kite_access_token.json` (auto-loaded if valid)

---

## 📊 Live Trading Features

### Automatic Features

✅ **Real-time Price Fetching**: Live prices from Kite API  
✅ **Margin Management**: Auto-calculates position size based on available margin  
✅ **Order Placement**: Market, Limit, Stop-loss orders  
✅ **Position Tracking**: Monitors live positions every 10 seconds  
✅ **Trailing Stops**: Works with live trades  
✅ **Auto Square-off**: Closes all positions at market close  

### Order Types Supported

1. **Entry Orders**: Market orders for instant execution
2. **Stop Loss**: SL-M (Stop Loss Market) orders
3. **Target**: Limit orders at target price
4. **Modification**: Update stop loss for trailing

### Product Type

- **MIS** (Margin Intraday Square-off): Default for intraday trading
- Automatically squared off at 3:20 PM by Zerodha

---

## 💡 How It Works

### Signal Detection → Order Placement

```
1. Scanner detects signal (same as paper trading)
2. Bot calculates position size based on:
   - Available margin from Kite
   - Risk per trade (1%)
   - Stop loss distance
3. Places MARKET order through Kite API
4. Places separate SL and TARGET orders
5. Monitors position in real-time
6. Updates trailing stop if enabled
7. Exits on target/SL/trailing stop hit
```

### Position Monitoring (Live)

```
Paper Trading → Uses CSV data + yfinance
Live Trading  → Uses Kite LTP (Last Traded Price) API

Update Frequency: Every 10 seconds
```

---

## ⚙️ Configuration Differences

### Paper Trading vs Live Trading

| Feature | Paper Trading | Live Trading |
|---------|---------------|--------------|
| Capital Source | `INITIAL_CAPITAL` in config | Real margin from broker |
| Price Source | CSV files + yfinance | Kite LTP API |
| Order Execution | Simulated | Real orders via Kite |
| Risk | Zero | Real money at risk |
| Stop Loss | Virtual tracking | Real SL orders placed |
| Fees | Not considered | Brokerage + taxes apply |

---

## 🛡️ Safety Features

### Position Limits

```python
MAX_CONCURRENT_POSITIONS = 5  # Max simultaneous trades
RISK_PER_TRADE = 1.0          # Max 1% risk per trade
```

### Automatic Safeguards

1. **Margin Check**: Won't trade if insufficient margin
2. **Position Limit**: Respects MAX_CONCURRENT_POSITIONS
3. **Stop Loss**: Always placed for every trade
4. **End of Day**: Auto square-off at 3:00 PM
5. **Error Handling**: Fallback to paper trading if Kite fails

---

## 📈 Example Live Trade Flow

### Signal Detected: RELIANCE BUY
```
Entry: ₹2500.00
Stop Loss: ₹2490.00
Target: ₹2520.00
Confluence: 85/100
```

### Bot Actions:
```
1. Check available margin: ₹50,000
2. Calculate risk: ₹10 per share
3. Risk allocation: ₹500 (1% of ₹50k)
4. Position size: 50 shares (₹500 ÷ ₹10)
5. Place MARKET BUY order: 50 shares
6. Place SL-M at ₹2490: 50 shares
7. Place LIMIT SELL at ₹2520: 50 shares
```

### Monitoring:
```
Every 10 seconds:
- Fetch LTP from Kite
- Check if trailing stop should activate
- Update stop loss if trailing active
- Check if target/SL hit
```

### Exit Scenarios:

**Scenario A - Target Hit:**
```
Price reaches ₹2520 → LIMIT order executes
Profit: (₹2520 - ₹2500) × 50 = ₹1,000
```

**Scenario B - Trailing Stop:**
```
Price reaches ₹2515 (75% of target)
Trailing activated, SL moved to ₹2505
Price reverses to ₹2505 → SL triggers
Profit: (₹2505 - ₹2500) × 50 = ₹250
```

**Scenario C - Stop Loss:**
```
Price drops to ₹2490 → SL-M executes
Loss: (₹2490 - ₹2500) × 50 = -₹500
```

---

## 🔧 Testing Recommendations

### Phase 1: Paper Trading (Week 1)
- Keep `PAPER_TRADING = True`
- Validate signals and strategy
- Monitor win rate and P&L

### Phase 2: Small Live Test (Week 2-3)
- Set `PAPER_TRADING = False`
- Reduce `RISK_PER_TRADE = 0.5%`
- Trade with small capital (₹10,000)
- Verify order execution

### Phase 3: Full Live (Week 4+)
- Increase `RISK_PER_TRADE = 1.0%`
- Use full allocated capital
- Monitor and optimize

---

## 📝 Logs and Tracking

### Live Trading Indicators

In logs, live trades are marked:
```
📈 LIVE POSITION OPENED - BUY RELIANCE
Order ID: 240101000012345
```

### Position Monitoring
```
🟢 RELIANCE     | BUY  | Entry: ₹2500.00 | Current: ₹2515.00 | P&L: ₹+750.00 (+0.60%) 🔄
                                                                Live price from Kite ↑
```

---

## ⚠️ Important Notes

### 1. **API Rate Limits**
- Kite has rate limits (3 requests/second)
- Bot uses batch LTP calls to minimize requests
- Avoid running multiple bots with same credentials

### 2. **Market Hours**
- Authentication URL expires after a few minutes
- Complete auth process quickly
- Re-authenticate if token expires

### 3. **Order Modifications**
- Trailing stop updates modify existing SL orders
- Kite may reject too frequent modifications
- Bot handles errors gracefully

### 4. **Debugging**
Check these files for issues:
- `logs/bot_log_DD-MM-YYYY.log` - All activity
- `kite_access_token.json` - Auth token (don't share!)
- `positions.json` - Active positions
- `trades_history.json` - Completed trades

### 5. **Costs**
Remember to account for:
- Brokerage: ₹20 or 0.03% per order
- STT: 0.025% on sell side
- Transaction charges
- GST on brokerage

---

## 🆘 Troubleshooting

### "Authentication Failed"
- Verify API Key and Secret in config.py
- Ensure app is active on Kite Connect portal
- Request token might be expired, try again

### "Insufficient Margin"
- Check available margin: `kite_broker.get_margins()`
- Reduce RISK_PER_TRADE
- Close other positions

### "Order Placement Failed"
- Check symbol name (must match Kite format)
- Verify trading hours
- Check circuit limits on stock
- Review Kite order history

### Bot Falls Back to Paper Trading
- kiteconnect package not installed
- Authentication failed
- API credentials incorrect

---

## 📞 Support Resources

- **Kite Connect Docs**: https://kite.trade/docs/connect/v3/
- **API Reference**: https://kite.trade/docs/connect/v3/api.html
- **Forums**: https://kite.trade/forum/

---

## ✨ Next Steps

1. ✅ Install kiteconnect: `pip install kiteconnect`
2. ✅ Get API credentials from Kite Connect
3. ✅ Update config.py with credentials
4. ✅ Test in paper trading first
5. ✅ Switch to live trading when confident
6. ✅ Monitor and optimize

---

**Status**: 🟢 READY FOR LIVE TRADING

Your bot is fully integrated with Zerodha Kite Connect. Start with paper trading, then gradually transition to live trading!
