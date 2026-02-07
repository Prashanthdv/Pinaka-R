# 📊 Stock Selection Process - Pinaka Trading Bot

## Complete Filter Flow for BUY/SELL Signal Generation

---

## 🎯 Overview

The Pinaka bot uses a **multi-layered filtering system** with confluence scoring to identify high-probability trading opportunities. Each stock must pass through **10 distinct filter stages** before generating a BUY or SELL signal.

---

## 📋 Filter Pipeline (Sequential Process)

### **STAGE 1: Universe Selection**
**Filter:** Stock Universe Definition  
**Criteria:** Stock must be in the configured symbols list  
**Current Setup:** Nifty 100 stocks (100 symbols)  
**Purpose:** Trade only liquid, high-quality stocks  

```
Stock Pool: 100 Nifty stocks
├── Nifty 50: 50 large-cap stocks
└── Nifty Next 50: 50 mid-to-large cap stocks
```

---

### **STAGE 2: Data Quality & Freshness**
**Filter:** Data Validation  
**Criteria:**
- Data file must exist for the symbol
- Must have all required columns (timestamp, OHLCV)
- Data should not be older than 10 minutes (configurable)
- No missing or corrupt data points

**Rejection Reasons:**
- ❌ No data file found
- ❌ Missing required columns
- ❌ Data older than `MAX_DATA_AGE_MINUTES` (10 min)
- ❌ Corrupted or incomplete data

---

### **STAGE 3: Technical Indicator Calculation**
**Filter:** Indicator Readiness  
**Criteria:** All indicators must be calculable

**Indicators Calculated:**
1. **RSI (14)** - Relative Strength Index
2. **MACD (12,26,9)** - Moving Average Convergence Divergence
3. **EMA 9, 21, 50** - Exponential Moving Averages
4. **ATR (14)** - Average True Range (volatility)
5. **Volume MA (20)** - Volume Moving Average
6. **Pivot Points** - Support/Resistance levels
7. **ADX (14)** - Average Directional Index (trend strength)

**Minimum Data Required:** 50 candles (for EMA-50)

**Rejection Reasons:**
- ❌ Insufficient historical data
- ❌ NaN/null values in indicators
- ❌ Extreme RSI values (>85 or <15) indicating data issues

---

### **STAGE 4: Market Regime Filter** ⭐ NEW
**Filter:** Market Condition Detection  
**Criteria:** Determine if market is trending or ranging

**ADX-Based Classification:**
- **Ranging Market** (ADX < 20): Choppy, no clear trend
- **Weak Trend** (ADX 20-25): Emerging trend
- **Trending Market** (ADX 25-40): Clear trend established
- **Strong Trend** (ADX > 40): Very strong directional movement

**Action Based on Regime:**
- Ranging: Reduce position size by 50%
- Weak Trend: Reduce position size by 25%
- Strong Trend: Full position size (100%)

**Note:** If `ENABLE_MARKET_REGIME_FILTER = False`, this stage is skipped

---

### **STAGE 5: Core Signal Conditions (BUY)**
**Filter:** Primary BUY Criteria  
**Minimum Required:** 4 out of 5 conditions must be met

#### BUY Conditions:
1. ✅ **RSI Not Overbought:** RSI < 55 (and > 25)
2. ✅ **MACD Bullish:** MACD Histogram > 0
3. ✅ **Short-term Uptrend:** EMA 9 > EMA 21
4. ✅ **Volume Confirmation:** Volume Ratio > 1.1 (10% above average)
5. ✅ **Price Action:** Bullish momentum present

**Rejection:** If fewer than 4 conditions are met

---

### **STAGE 6: Core Signal Conditions (SELL)**
**Filter:** Primary SELL Criteria  
**Minimum Required:** 4 out of 5 conditions must be met

#### SELL Conditions:
1. ✅ **RSI Not Oversold:** RSI > 45 (and < 75)
2. ✅ **MACD Bearish:** MACD Histogram < 0
3. ✅ **Short-term Downtrend:** EMA 9 < EMA 21
4. ✅ **Volume Confirmation:** Volume Ratio > 1.1 (10% above average)
5. ✅ **Price Action:** Bearish momentum present

**Rejection:** If fewer than 4 conditions are met

---

### **STAGE 7: Confluence Score Calculation** ⭐ CRITICAL
**Filter:** Multi-Factor Signal Quality Assessment  
**Scoring:** 0-100 points (higher = better probability)

#### BUY Signal Scoring Breakdown (100 points max):

| Category | Points | Criteria |
|----------|--------|----------|
| **RSI Position** | 15 | RSI < 40 (oversold) = 15 pts<br>RSI < 50 = 8 pts |
| **MACD Signal** | 20-25 | MACD > Signal & Hist > 0 = 20 pts<br>Increasing histogram = +5 pts |
| **EMA Alignment** | 20 | EMA 9 > 21 > 50 (perfect) = 20 pts<br>EMA 9 > 21 only = 10 pts |
| **Volume Strength** | 15 | Volume > 1.5x average = 15 pts<br>Volume > 1.2x average = 8 pts |
| **Support Level** | 10 | Price at S1 level = 10 pts<br>Price at Pivot = 5 pts |
| **Bullish Candle** | 10 | Strong bullish body = 10 pts |
| **Trend Strength** | 10 | Positive trend = 10 pts<br>Neutral trend = 5 pts |

**Total:** 100 points possible

#### SELL Signal Scoring Breakdown (100 points max):

| Category | Points | Criteria |
|----------|--------|----------|
| **RSI Position** | 15 | RSI > 60 (overbought) = 15 pts<br>RSI > 50 = 8 pts |
| **MACD Signal** | 20-25 | MACD < Signal & Hist < 0 = 20 pts<br>Decreasing histogram = +5 pts |
| **EMA Alignment** | 20 | EMA 9 < 21 < 50 (perfect) = 20 pts<br>EMA 9 < 21 only = 10 pts |
| **Volume Strength** | 15 | Volume > 1.5x average = 15 pts<br>Volume > 1.2x average = 8 pts |
| **Resistance Level** | 10 | Price at R1 level = 10 pts<br>Price at Pivot = 5 pts |
| **Bearish Candle** | 10 | Strong bearish body = 10 pts |
| **Trend Strength** | 10 | Negative trend = 10 pts<br>Neutral trend = 5 pts |

**Total:** 100 points possible

---

### **STAGE 8: Confluence Score Threshold** ⭐ KEY FILTER
**Filter:** Minimum/Maximum Score Requirements  
**Current Configuration:**
- **MIN_CONFLUENCE_SCORE:** 73 points (optimized from analysis)
- **MAX_CONFLUENCE_SCORE:** 85 points (avoid overextended signals)

**Logic:**
- Signal score **MUST** be between 73-85 to pass
- Scores < 73: Rejected (low probability)
- Scores > 85: Rejected (overextended, likely reversal zone)

**Why Maximum Score?**  
Analysis showed scores of 90 had only 33% win rate (overbought/oversold extremes), while 75 had 80% win rate.

**Rejection Reasons:**
- ❌ Score < 73 (insufficient confluence)
- ❌ Score > 85 (overextended position)

---

### **STAGE 9: Position Management Filters**
**Filter:** Portfolio-Level Constraints

#### Active Positions Check:
- **MAX_CONCURRENT_POSITIONS:** 5 positions max
- **Rejection:** If 5 positions already active

#### Daily Trade Limit:
- **MAX_TRADES_PER_DAY:** 20 trades per day
- **Purpose:** Prevent overtrading
- **Rejection:** If daily limit reached

#### Signal Cooldown:
- **SIGNAL_COOLDOWN_MINUTES:** 10 minutes
- **Purpose:** Prevent duplicate signals on same stock
- **Rejection:** If same symbol signaled within last 10 min

#### Duplicate Prevention:
- **Check:** Ensure signal not already executed
- **Rejection:** If identical signal already in active positions

---

### **STAGE 10: Risk Management Validation**
**Filter:** Stop Loss & Target Calculation

**Calculations:**
- **Entry Price:** Current close price
- **Stop Loss:** Entry ± (ATR × 2.0)
  - BUY: Entry - (ATR × 2.0)
  - SELL: Entry + (ATR × 2.0)
- **Target:** Entry ± (ATR × 4.0)
  - BUY: Entry + (ATR × 4.0)
  - SELL: Entry - (ATR × 4.0)

**Risk-Reward Ratio:** 1:2 (risk ₹1000 to make ₹2000)

**Position Sizing:**
- Base calculation: (Capital × Risk%) / (Entry - Stop Loss)
- Adjusted by market regime multiplier
- Maximum position value validated

**Rejection Reasons:**
- ❌ Invalid ATR (too high/low)
- ❌ Stop loss too wide (>5% typically)
- ❌ Insufficient capital for position

---

## 🎯 Final Signal Generation

### ✅ **BUY SIGNAL** Generated When:
1. ✅ Stock in universe (Nifty 100)
2. ✅ Fresh, quality data available
3. ✅ All indicators calculated successfully
4. ✅ Market regime acceptable (or filter disabled)
5. ✅ 4/5 core BUY conditions met
6. ✅ Confluence score between 73-85
7. ✅ Not exceeding position limits
8. ✅ Not in cooldown period
9. ✅ Valid stop loss and target calculated
10. ✅ Sufficient capital available

### ✅ **SELL SIGNAL** Generated When:
1. ✅ Stock in universe (Nifty 100)
2. ✅ Fresh, quality data available
3. ✅ All indicators calculated successfully
4. ✅ Market regime acceptable (or filter disabled)
5. ✅ 4/5 core SELL conditions met
6. ✅ Confluence score between 73-85
7. ✅ Not exceeding position limits
8. ✅ Not in cooldown period
9. ✅ Valid stop loss and target calculated
10. ✅ Sufficient capital available

---

## 📊 Signal Quality Tiers

Based on Confluence Score:

| Score Range | Quality | Historical Win Rate* | Recommendation |
|-------------|---------|---------------------|----------------|
| 90-100 | ⚠️ Overextended | 33% | REJECT (too extreme) |
| 85-90 | 🟡 High Risk | 40% | REJECT (overextended) |
| **73-85** | **🟢 Optimal** | **60-80%** | **ACCEPT** |
| 70-73 | 🟡 Acceptable | 37% | REJECT (below threshold) |
| < 70 | 🔴 Low Quality | < 30% | REJECT (insufficient) |

*Based on January 2, 2026 analysis

---

## ⏰ Time-Based Filters

### Trading Hours:
- **Start Time:** 09:45 (avoid first 15 min volatility)
- **End Time:** 14:19 (no new positions after this)
- **Square Off:** 15:00 (close all positions)

### Avoid Trading During:
- 09:15-09:45: Opening volatility
- 13:00-14:00: Low win rate period (based on analysis)

### Best Trading Windows:
- 10:30-11:30: 100% win rate historically
- 11:00-12:00: High probability setups

---

## 🔄 Complete Flow Diagram

```
Start
  ↓
[Stock Universe] → Is stock in Nifty 100?
  ↓ Yes
[Data Quality] → Is data fresh and complete?
  ↓ Yes
[Indicators] → Can all indicators be calculated?
  ↓ Yes
[Market Regime] → Determine trend strength (ADX)
  ↓
[Core Conditions] → Do 4/5 conditions match?
  ↓ Yes
[Confluence Score] → Calculate 0-100 score
  ↓
[Score Filter] → Is score between 73-85?
  ↓ Yes
[Position Limits] → Under max positions (5)?
  ↓ Yes
[Cooldown Check] → Not signaled in last 10 min?
  ↓ Yes
[Risk Calc] → Valid SL/Target with ATR?
  ↓ Yes
[Capital Check] → Enough capital for position?
  ↓ Yes
✅ GENERATE SIGNAL (BUY/SELL)
  ↓
[Position Execution] → Enter trade with calculated SL/Target
  ↓
[Position Monitoring] → Track for exit conditions:
  - Target Hit
  - Stop Loss Hit
  - Trailing Stop
  - EOD Square Off
```

---

## 📈 Example: BUY Signal for COALINDIA

Let's walk through a real example:

### Step-by-Step:
1. **Universe:** ✅ COALINDIA is in Nifty 100
2. **Data:** ✅ 5-min data available, 2 min old
3. **Indicators:** ✅ All calculated
   - RSI: 42 (not overbought)
   - MACD Hist: 0.5 (positive)
   - EMA: 9 > 21 > 50 (aligned)
   - Volume: 1.6x average
   - ATR: 4.2
4. **Market Regime:** ✅ ADX = 28 (trending)
5. **Core Conditions:** ✅ 5/5 met
   - RSI < 55 ✅
   - MACD > 0 ✅
   - EMA 9 > 21 ✅
   - Volume > 1.1 ✅
   - Bullish momentum ✅
6. **Confluence Score:** ✅ 83 points
   - RSI (8) + MACD (25) + EMA (20) + Volume (15) + Support (5) + Candle (10) = 83
7. **Score Range:** ✅ 83 is between 73-85
8. **Positions:** ✅ Currently 3/5 positions
9. **Cooldown:** ✅ Last signal 15 min ago
10. **Risk Calc:** ✅ 
    - Entry: 405.90
    - SL: 397.50 (ATR × 2.0)
    - Target: 422.70 (ATR × 4.0)
    - Quantity: 676 shares

**Result:** 🟢 **BUY SIGNAL GENERATED**

---

## 🎯 Key Takeaways

### Strengths:
- ✅ Multi-layered filtering reduces false signals
- ✅ Confluence scoring prioritizes quality over quantity
- ✅ Market regime awareness adjusts to conditions
- ✅ Comprehensive risk management built-in
- ✅ Position limits prevent overtrading

### What Makes a Signal Strong:
1. **Multiple confirmations** (4+ indicators agreeing)
2. **High volume** (1.5x+ average)
3. **Clear trend** (EMA alignment)
4. **Optimal score** (73-85 range)
5. **Good timing** (10:30-11:30 window)

### Signal Rejection is Good:
- Most stocks will be rejected - this is intentional
- Bot is designed for quality, not quantity
- Fewer, better trades lead to higher win rates
- Protection against false breakouts and whipsaws

---

## 📝 Configuration Summary

Current optimized settings (as of Jan 3, 2026):

```python
# Entry Filters
MIN_CONFLUENCE_SCORE = 73
MAX_CONFLUENCE_SCORE = 85
MIN_VOLUME_RATIO = 1.1

# Position Management
MAX_CONCURRENT_POSITIONS = 5
MAX_TRADES_PER_DAY = 20
SIGNAL_COOLDOWN_MINUTES = 10

# Risk Management
ATR_MULTIPLIER_SL = 2.0
ATR_MULTIPLIER_TARGET = 4.0
RISK_REWARD_RATIO = 2.0
RISK_PER_TRADE = 1.0%

# Market Regime
ENABLE_MARKET_REGIME_FILTER = True
ADX_TRENDING_THRESHOLD = 25
ADX_RANGING_THRESHOLD = 20
```

---

## 🔍 Monitoring & Validation

### Daily Review:
- Check win rate by confluence score range
- Monitor best/worst time slots
- Track stock-specific performance
- Validate signal quality vs outcomes

### Continuous Optimization:
- Adjust score thresholds based on results
- Refine time-based filters
- Update stock blacklist/whitelist
- Tune market regime multipliers

---

**Document Version:** 1.0  
**Last Updated:** January 3, 2026  
**Bot Name:** Pinaka - Best Performance Trading Bot  
**Strategy:** Multi-Indicator Confluence with Risk Management
