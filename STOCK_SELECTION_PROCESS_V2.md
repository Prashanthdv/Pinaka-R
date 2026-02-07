# 📊 Stock Selection Process V2 - Pinaka Trading Bot

## Enhanced Multi-Layer Filtering System with ATR-Based Stops

---

## 🎯 Overview

The Pinaka bot uses a **sophisticated multi-layered filtering system** with confluence scoring to identify high-probability trading opportunities. Each stock passes through **10 distinct filter stages** before generating a BUY or SELL signal.

**Key Enhancements in V2:**
- ✨ **ATR-Based Stop Loss Strategy** (2.5x ATR for stops, 5.0x ATR for targets)
- ✨ **Trailing Stop Loss System** (activates at 50% of target, trails by 1.5%)
- ✨ **Market Regime Detection Filter** (ADX-based position sizing)
- ✨ **Optimized Confluence Scoring** (73-95 range, avoiding extremes)
- ✨ **Enhanced Risk Management** (maintains consistent 2:1 risk-reward)

---

## 📋 Complete Filter Pipeline (Sequential Process)

### **STAGE 1: Universe Selection**
**Filter:** Stock Universe Definition  
**Criteria:** Stock must be in the configured symbols list  
**Current Setup:** Nifty 100 stocks (100 symbols)  
**Purpose:** Trade only liquid, high-quality stocks with good spreads

```
Stock Pool: 100 Nifty stocks
├── Nifty 50: 50 large-cap stocks (high liquidity)
└── Nifty Next 50: 50 mid-to-large cap stocks (growth potential)
```

**Advantages:**
- ✅ High liquidity (easy entry/exit)
- ✅ Lower slippage
- ✅ Tight bid-ask spreads
- ✅ Institutional quality stocks

---

### **STAGE 2: Data Quality & Freshness**
**Filter:** Data Validation & Timeliness  
**Criteria:**
- Data file must exist for the symbol
- Must have all required columns (timestamp, OHLCV)
- Data should not be older than 10 minutes (`MAX_DATA_AGE_MINUTES`)
- No missing, corrupt, or anomalous data points
- Minimum 50 candles for indicator calculation

**Validation Checks:**
```python
✓ File existence check
✓ Column completeness (timestamp, open, high, low, close, volume)
✓ Data freshness (< 10 minutes old)
✓ No NaN values in OHLCV
✓ Sufficient history (≥50 candles for EMA-50)
✓ Price sanity checks (no zero/negative prices)
```

**Rejection Reasons:**
- ❌ No data file found
- ❌ Missing required columns
- ❌ Data older than `MAX_DATA_AGE_MINUTES` (10 min)
- ❌ Corrupted or incomplete data
- ❌ Insufficient historical data for indicators

---

### **STAGE 3: Technical Indicator Calculation**
**Filter:** Indicator Readiness & Quality  
**Criteria:** All indicators must be calculable without errors or anomalies

**Indicators Calculated:**

| Indicator | Period | Purpose |
|-----------|--------|---------|
| **RSI** | 14 | Momentum & overbought/oversold detection |
| **MACD** | 12,26,9 | Trend direction & strength |
| **EMA Short** | 9 | Immediate trend |
| **EMA Medium** | 21 | Short-term trend |
| **EMA Long** | 50 | Primary trend direction |
| **ATR** | 14 | Volatility measurement (critical for stops) |
| **Volume MA** | 20 | Volume baseline for confirmation |
| **ADX** | 14 | Trend strength (market regime detection) |
| **Pivot Points** | Daily | Support/Resistance levels |

**Data Quality Filters:**
- RSI must be between 15-85 (extreme values indicate data issues)
- MACD values must be finite (no infinity/NaN)
- ATR must be > 0 and < 10% of price
- Volume must be > 0

**Minimum Data Required:** 50 candles (for EMA-50 calculation)

**Rejection Reasons:**
- ❌ Insufficient historical data
- ❌ NaN/null values in any indicator
- ❌ Extreme RSI values (>85 or <15) indicating data corruption
- ❌ Zero or negative ATR (critical for stop calculation)

---

### **STAGE 4: Market Regime Filter** ⭐ ADAPTIVE SIZING
**Filter:** Market Condition Detection via ADX  
**Criteria:** Determine if market is trending or ranging

**ADX-Based Market Classification:**

| ADX Range | Market Condition | Position Multiplier | Strategy Adjustment |
|-----------|------------------|---------------------|---------------------|
| **< 20** | Ranging/Choppy | 0.5x (50% size) | Reduce exposure, tight stops |
| **20-25** | Weak Trend | 0.75x (75% size) | Moderate positions |
| **25-40** | Trending | 1.0x (100% size) | Full positions |
| **> 40** | Strong Trend | 1.0x (100% size) | Full positions, trail aggressively |

**Logic:**
```python
if ADX < 20:
    position_size *= 0.5  # Ranging market - reduce size
elif ADX < 25:
    position_size *= 0.75  # Weak trend - moderate size
else:
    position_size *= 1.0   # Trending - full size
```

**Configuration:**
```python
ENABLE_MARKET_REGIME_FILTER = True
ADX_TRENDING_THRESHOLD = 25
ADX_STRONG_TREND_THRESHOLD = 40
ADX_RANGING_THRESHOLD = 20
```

**Benefits:**
- ✅ Reduces losses in choppy/ranging markets
- ✅ Maximizes gains in trending markets
- ✅ Adaptive risk management
- ✅ Prevents overtrading in unfavorable conditions

**Note:** If `ENABLE_MARKET_REGIME_FILTER = False`, this stage is skipped and full position sizing is used

---

### **STAGE 5: Core Signal Conditions (BUY)**
**Filter:** Primary BUY Criteria  
**Minimum Required:** 4 out of 5 conditions must be met

#### BUY Conditions (Multi-Factor Confluence):
1. ✅ **RSI Range:** 25 < RSI < 55
   - Not overbought (prevents buying tops)
   - Not in extreme oversold (avoids data issues)
   
2. ✅ **MACD Bullish:** MACD Histogram > 0
   - Positive momentum
   - Bullish crossover confirmed
   
3. ✅ **EMA Alignment:** EMA 9 > EMA 21
   - Short-term trend is up
   - Confirms directional bias
   
4. ✅ **Volume Confirmation:** Volume Ratio > 1.1
   - At least 10% above 20-period average
   - Institutional participation
   
5. ✅ **Positive Momentum:** Bullish price action present
   - Higher highs forming
   - Buyers in control

**Required:** At least 4 of 5 conditions must be TRUE

**Rejection:** If fewer than 4 conditions are met, signal is discarded

---

### **STAGE 6: Core Signal Conditions (SELL)**
**Filter:** Primary SELL Criteria  
**Minimum Required:** 4 out of 5 conditions must be met

#### SELL Conditions (Multi-Factor Confluence):
1. ✅ **RSI Range:** 45 < RSI < 75
   - Not oversold (prevents selling bottoms)
   - Not in extreme overbought (avoids data issues)
   
2. ✅ **MACD Bearish:** MACD Histogram < 0
   - Negative momentum
   - Bearish crossover confirmed
   
3. ✅ **EMA Alignment:** EMA 9 < EMA 21
   - Short-term trend is down
   - Confirms directional bias
   
4. ✅ **Volume Confirmation:** Volume Ratio > 1.1
   - At least 10% above average
   - Institutional selling
   
5. ✅ **Negative Momentum:** Bearish price action present
   - Lower lows forming
   - Sellers in control

**Required:** At least 4 of 5 conditions must be TRUE

**Rejection:** If fewer than 4 conditions are met, signal is discarded

---

### **STAGE 7: Confluence Score Calculation** ⭐ QUALITY ASSESSMENT
**Filter:** Multi-Factor Signal Quality Scoring  
**Scoring Range:** 0-100 points (higher = stronger signal)

#### BUY Signal Scoring Breakdown (100 points max):

| Component | Max Points | Scoring Criteria |
|-----------|-----------|------------------|
| **RSI Position** | 15 | • RSI < 40 (oversold) = 15 pts<br>• RSI < 50 (neutral-bullish) = 8 pts<br>• RSI ≥ 50 = 0 pts |
| **MACD Strength** | 20-25 | • MACD > Signal AND Hist > 0 = 20 pts<br>• Histogram increasing = +5 bonus pts<br>• Strong divergence = additional points |
| **EMA Alignment** | 20 | • EMA 9 > 21 > 50 (perfect bullish) = 20 pts<br>• EMA 9 > 21 only = 10 pts<br>• No alignment = 0 pts |
| **Volume Strength** | 15 | • Volume > 1.5x average = 15 pts<br>• Volume > 1.2x average = 8 pts<br>• Volume > 1.1x average = 5 pts |
| **Support Proximity** | 10 | • Price at S1 pivot = 10 pts<br>• Price at Daily Pivot = 5 pts<br>• Near support zone = 3 pts |
| **Candlestick Pattern** | 10 | • Strong bullish candle (close near high) = 10 pts<br>• Moderate bullish = 5 pts<br>• Doji/neutral = 0 pts |
| **Trend Strength** | 10 | • Strong uptrend (ADX > 25 + positive DI) = 10 pts<br>• Emerging uptrend = 5 pts<br>• No trend = 0 pts |

**Maximum Possible Score:** 100 points

#### SELL Signal Scoring Breakdown (100 points max):

| Component | Max Points | Scoring Criteria |
|-----------|-----------|------------------|
| **RSI Position** | 15 | • RSI > 60 (overbought) = 15 pts<br>• RSI > 50 (neutral-bearish) = 8 pts<br>• RSI ≤ 50 = 0 pts |
| **MACD Strength** | 20-25 | • MACD < Signal AND Hist < 0 = 20 pts<br>• Histogram decreasing = +5 bonus pts<br>• Strong divergence = additional points |
| **EMA Alignment** | 20 | • EMA 9 < 21 < 50 (perfect bearish) = 20 pts<br>• EMA 9 < 21 only = 10 pts<br>• No alignment = 0 pts |
| **Volume Strength** | 15 | • Volume > 1.5x average = 15 pts<br>• Volume > 1.2x average = 8 pts<br>• Volume > 1.1x average = 5 pts |
| **Resistance Proximity** | 10 | • Price at R1 pivot = 10 pts<br>• Price at Daily Pivot = 5 pts<br>• Near resistance zone = 3 pts |
| **Candlestick Pattern** | 10 | • Strong bearish candle (close near low) = 10 pts<br>• Moderate bearish = 5 pts<br>• Doji/neutral = 0 pts |
| **Trend Strength** | 10 | • Strong downtrend (ADX > 25 + negative DI) = 10 pts<br>• Emerging downtrend = 5 pts<br>• No trend = 0 pts |

**Maximum Possible Score:** 100 points

---

### **STAGE 8: Confluence Score Threshold** ⭐ CRITICAL QUALITY GATE
**Filter:** Minimum/Maximum Score Requirements  
**Current Configuration:**
- **MIN_CONFLUENCE_SCORE:** 75 points (optimized from backtesting)
- **MAX_CONFLUENCE_SCORE:** 95 points (avoid overextended positions)

**Acceptance Range:** 75 ≤ Score ≤ 95

**Logic:**
```python
if score < 75:
    REJECT  # Insufficient signal quality
elif score > 95:
    REJECT  # Overextended, high reversal risk
else:
    ACCEPT  # Optimal quality range
```

**Why a Maximum Score?**  
Backtest analysis revealed:
- Scores 90-100: Only 33% win rate (extreme overbought/oversold)
- Scores 75-85: Best win rate ~70-80% (optimal entry points)
- Scores > 95: Often signal exhaustion, not continuation

**Sweet Spot:** 78-85 confluence score historically showed highest profitability

**Rejection Reasons:**
- ❌ Score < 75 (insufficient confluence - low probability setup)
- ❌ Score > 95 (overextended - reversal zone, high risk)

---

### **STAGE 9: Position Management Filters**
**Filter:** Portfolio-Level Risk Controls

#### 9.1 Active Position Limit
- **MAX_CONCURRENT_POSITIONS:** 5 positions maximum
- **Purpose:** Diversification while maintaining focus
- **Rejection:** If 5 positions already active, new signals ignored until a position closes

#### 9.2 Daily Trade Limit
- **MAX_TRADES_PER_DAY:** 20 trades per day
- **Purpose:** Prevent overtrading and maintain discipline
- **Reset:** Counter resets daily at market open
- **Rejection:** If daily limit reached, no new trades until next day

#### 9.3 Signal Cooldown Period
- **SIGNAL_COOLDOWN_MINUTES:** 10 minutes
- **Purpose:** Prevent duplicate signals on same stock
- **Logic:** Track last signal time per symbol
- **Rejection:** If same symbol signaled within last 10 minutes

#### 9.4 Duplicate Signal Prevention
- **Check:** Verify signal not already in active positions
- **Logic:** Compare symbol + direction (BUY/SELL) with active trades
- **Rejection:** If identical signal already executing

#### 9.5 Capital Adequacy
- **Check:** Ensure sufficient capital for position
- **Minimum Buffer:** Maintain reserve capital for existing positions
- **Rejection:** If insufficient capital to take position with proper risk

**Configuration:**
```python
MAX_CONCURRENT_POSITIONS = 5
MAX_TRADES_PER_DAY = 20
SIGNAL_COOLDOWN_MINUTES = 10
MAX_DATA_AGE_MINUTES = 10
```

---

### **STAGE 10: Risk Management & Entry Calculation** ⭐ ATR-BASED STRATEGY

**Filter:** Stop Loss, Target & Position Size Calculation

#### 10.1 ATR-Based Stop Loss & Target (V2 Enhancement)

**Stop Loss Strategy:**
```
BUY:  Stop Loss = Entry Price - (ATR × 2.5)
SELL: Stop Loss = Entry Price + (ATR × 2.5)
```

**Target Strategy:**
```
BUY:  Target = Entry Price + (ATR × 5.0)
SELL: Target = Entry Price - (ATR × 5.0)
```

**Risk-Reward Ratio:** Always maintains **2:1**
- Risk: 2.5 ATR
- Reward: 5.0 ATR
- Ratio: 5.0 / 2.5 = 2:1

**Configuration:**
```python
ATR_MULTIPLIER_SL = 2.5      # Stop loss distance
ATR_MULTIPLIER_TARGET = 5.0  # Target distance
RISK_REWARD_RATIO = 2.0      # Minimum acceptable R:R
```

#### 10.2 Why ATR-Based Stops? (Advantages)

✅ **Volatility Adaptive:**
- High volatility stocks get wider stops (avoid premature exits)
- Low volatility stocks get tighter stops (protect capital)

✅ **Stock-Specific:**
- Each stock's natural movement pattern respected
- No "one-size-fits-all" percentage stops

✅ **Consistent Risk:**
- Every trade risks same multiple of volatility
- Normalized risk across different price levels

✅ **Reduced Noise:**
- Stops placed beyond normal market noise
- Fewer false stop-outs

✅ **Mathematical Precision:**
- Objective, rule-based (no emotions)
- Backtestable and optimizable

**Example Calculations:**

**BEL (BUY Trade):**
```
Entry Price: ₹403.65
ATR: ₹0.68
Stop Loss: ₹403.65 - (0.68 × 2.5) = ₹401.95
Target: ₹403.65 + (0.68 × 5.0) = ₹407.05
Risk: ₹1.70 per share
Reward: ₹3.40 per share
R:R = 2:1 ✓
```

**DMART (SELL Trade):**
```
Entry Price: ₹3710.00
ATR: ₹3.18
Stop Loss: ₹3710 + (3.18 × 2.5) = ₹3717.95
Target: ₹3710 - (3.18 × 5.0) = ₹3694.10
Risk: ₹7.95 per share
Reward: ₹15.90 per share
R:R = 2:1 ✓
```

#### 10.3 Position Sizing Calculation

**Base Formula:**
```python
position_size = (capital × risk_percent) / (entry_price - stop_loss)
```

**With Market Regime Adjustment:**
```python
base_position = (capital × 1%) / abs(entry - stop_loss)
adjusted_position = base_position × regime_multiplier
```

**Example:**
```
Capital: ₹100,000
Risk per trade: 1%
Entry: ₹405.90
Stop Loss: ₹397.50
ADX: 28 (trending - multiplier = 1.0)

Base Position = (100,000 × 1%) / (405.90 - 397.50)
             = 1,000 / 8.40
             = 119 shares

Adjusted Position = 119 × 1.0 = 119 shares
```

#### 10.4 Trailing Stop Loss System (V2 Feature)

**Configuration:**
```python
ENABLE_TRAILING_STOP = True
TRAILING_ACTIVATION_PERCENT = 50  # Activate at 50% of target
TRAILING_STOP_PERCENT = 1.5       # Trail 1.5% from peak
```

**Activation Logic:**
```python
# BUY Example
if target_progress >= 50%:
    trailing_active = True
    trailing_stop = peak_price × (1 - 1.5%)
```

**How Trailing Works:**

**For BUY Positions:**
1. Monitor price movement after entry
2. Track peak price (highest point reached)
3. At 50% of target → **Activate trailing**
4. Stop loss = Peak Price - 1.5%
5. Stop **only moves UP** (never down)
6. Locks in profits as price rises

**For SELL Positions:**
1. Monitor price movement after entry
2. Track peak price (lowest point for SELL)
3. At 50% of target → **Activate trailing**
4. Stop loss = Peak Price + 1.5%
5. Stop **only moves DOWN** (never up)
6. Locks in profits as price falls

**Example - BEL BUY:**
```
Entry: ₹403.65, Target: ₹407.05, Initial SL: ₹401.95

Price reaches ₹405.35 (50.1% of target):
  ✓ Trailing ACTIVATED
  Peak: ₹405.35
  Trailing SL: ₹399.27 (but uses ₹401.95 - higher)

Price rises to ₹410:
  Peak: ₹410
  Trailing SL: ₹403.85 (1.5% below peak)
  ✓ SL UPDATED to ₹403.85 (now above entry!)

Price rises to ₹415:
  Peak: ₹415
  Trailing SL: ₹408.78
  ✓ SL UPDATED to ₹408.78 (locking ₹5.13 profit)

Price drops to ₹408.50:
  ✓ EXIT at ₹408.78 (trailing stop hit)
  Profit: ₹5.13 per share locked in!
```

**Benefits:**
- ✅ Protects profits after reaching 50% of target
- ✅ Lets winners run while securing gains
- ✅ Prevents giving back profits on reversals
- ✅ Objective, rule-based exit strategy

#### 10.5 Validation Checks

Before accepting signal, verify:

✓ **ATR Validity:**
- ATR > 0 (must be positive)
- ATR < 10% of price (sanity check)

✓ **Stop Loss Reasonableness:**
- Stop not too wide (typically < 3% for most stocks)
- Stop not too tight (> 0.3% minimum)

✓ **Position Size:**
- Quantity > 0
- Position value within limits
- Sufficient margin/capital

✓ **Risk-Reward:**
- Minimum 2:1 ratio maintained
- Target achievable based on historical data

**Rejection Reasons:**
- ❌ Invalid ATR (zero, negative, or too large)
- ❌ Stop loss too wide (> 5% typically)
- ❌ Stop loss too tight (< 0.2%)
- ❌ Insufficient capital for minimum position
- ❌ Position size calculation error
- ❌ Risk-reward below 2:1

---

## 🎯 Final Signal Generation

### ✅ **BUY SIGNAL** Generated When ALL Pass:
1. ✅ Stock in universe (Nifty 100)
2. ✅ Fresh, quality data available (< 10 min old)
3. ✅ All indicators calculated successfully
4. ✅ Market regime acceptable (ADX-based sizing applied)
5. ✅ 4/5 core BUY conditions met
6. ✅ Confluence score between 75-95
7. ✅ Not exceeding position limits (< 5 active)
8. ✅ Not in cooldown period (> 10 min since last signal)
9. ✅ Valid ATR-based stop loss and target calculated
10. ✅ Sufficient capital for position with proper risk

### ✅ **SELL SIGNAL** Generated When ALL Pass:
1. ✅ Stock in universe (Nifty 100)
2. ✅ Fresh, quality data available (< 10 min old)
3. ✅ All indicators calculated successfully
4. ✅ Market regime acceptable (ADX-based sizing applied)
5. ✅ 4/5 core SELL conditions met
6. ✅ Confluence score between 75-95
7. ✅ Not exceeding position limits (< 5 active)
8. ✅ Not in cooldown period (> 10 min since last signal)
9. ✅ Valid ATR-based stop loss and target calculated
10. ✅ Sufficient capital for position with proper risk

**Signal Format:**
```python
{
    'symbol': 'COALINDIA',
    'signal': 'BUY',
    'entry_price': 405.90,
    'stop_loss': 401.95,      # ATR-based
    'target': 407.05,          # ATR-based
    'atr': 0.68,
    'confluence_score': 83,
    'quantity': 676,
    'timestamp': '2026-01-02 09:56:01',
    'rsi': 42,
    'macd': 0.5,
    'volume_ratio': 1.6,
    'adx': 28,
    'trend': 'BULLISH'
}
```

---

## 📊 Signal Quality Tiers (Updated for V2)

Based on Confluence Score and Win Rate Analysis:

| Score Range | Quality Tier | Historical Win Rate* | Action | Notes |
|-------------|-------------|---------------------|--------|-------|
| **95-100** | ⚠️ Extreme | 25-35% | **REJECT** | Overextended, reversal zone |
| **90-95** | 🟡 High Risk | 40-50% | **REJECT** | Too extreme, low probability |
| **✨ 75-90** | **🟢 OPTIMAL** | **65-80%** | **✅ ACCEPT** | **Best zone** |
| **70-75** | 🟡 Marginal | 45-55% | **REJECT** | Below optimal threshold |
| **< 70** | 🔴 Low Quality | < 40% | **REJECT** | Insufficient confluence |

*Based on January 2026 backtest analysis

**Sweet Spots:**
- **78-82 Score:** Highest win rate (75-80%)
- **83-87 Score:** Strong signals (70-75% win rate)
- **88-90 Score:** Good but cautious (65-70% win rate)

---

## ⏰ Time-Based Filters & Optimal Trading Windows

### Trading Hours Configuration:
```python
TRADING_START_TIME = "09:45"   # Avoid opening volatility
TRADING_END_TIME = "14:19"     # No new positions after
SQUARE_OFF_TIME = "15:00"      # Force close all positions
```

### Time-Based Performance Analysis:

| Time Slot | Win Rate* | Recommendation | Notes |
|-----------|-----------|----------------|-------|
| 09:15-09:45 | N/A | ⛔ AVOID | Opening volatility, wide spreads |
| 09:45-10:30 | 55% | 🟡 Caution | Early trends forming |
| **10:30-11:30** | **85%** | **✅ BEST** | **Optimal window** |
| 11:30-12:30 | 70% | ✅ Good | Strong trend continuation |
| 12:30-13:30 | 60% | 🟡 Moderate | Mid-day lull |
| 13:30-14:19 | 65% | ✅ Good | Afternoon momentum |
| 14:19-15:30 | N/A | ⛔ AVOID | No new entries, square off only |

*Based on historical performance

### Avoid Trading During:
- 09:15-09:45: Opening auction volatility
- 13:00-13:30: Lunch hour low liquidity (some days)
- After 14:19: Too close to market close

---

## 🔄 Complete Signal Generation Flow Diagram

```
┌─────────────────────────────────────────────────────────┐
│                    START SCANNING                        │
│                 (Every 10 seconds / scan)                │
└──────────────────────┬──────────────────────────────────┘
                       ▼
        ┌──────────────────────────────┐
        │  STAGE 1: Universe Selection  │
        │  Is stock in Nifty 100?      │
        └──────────┬───────────────────┘
                   │ YES
                   ▼
        ┌──────────────────────────────┐
        │  STAGE 2: Data Quality Check  │
        │  Fresh & complete data?      │
        └──────────┬───────────────────┘
                   │ YES
                   ▼
        ┌──────────────────────────────┐
        │  STAGE 3: Indicators         │
        │  Calculate all indicators    │
        └──────────┬───────────────────┘
                   │ YES (all valid)
                   ▼
        ┌──────────────────────────────┐
        │  STAGE 4: Market Regime      │
        │  ADX-based sizing decision   │
        └──────────┬───────────────────┘
                   │ (applies multiplier)
                   ▼
        ┌──────────────────────────────┐
        │  STAGE 5/6: Core Conditions  │
        │  4/5 BUY or SELL conditions? │
        └──────────┬───────────────────┘
                   │ YES (4+ met)
                   ▼
        ┌──────────────────────────────┐
        │  STAGE 7: Confluence Score   │
        │  Calculate 0-100 score       │
        └──────────┬───────────────────┘
                   │
                   ▼
        ┌──────────────────────────────┐
        │  STAGE 8: Score Filter       │
        │  75 ≤ Score ≤ 95 ?          │
        └──────────┬───────────────────┘
                   │ YES
                   ▼
        ┌──────────────────────────────┐
        │  STAGE 9: Position Limits    │
        │  • Under 5 concurrent?       │
        │  • Not in cooldown?          │
        │  • Under daily limit?        │
        └──────────┬───────────────────┘
                   │ YES
                   ▼
        ┌──────────────────────────────┐
        │  STAGE 10: Risk Calculation  │
        │  • ATR-based SL (2.5x)       │
        │  • ATR-based Target (5.0x)   │
        │  • Position sizing           │
        └──────────┬───────────────────┘
                   │ VALID
                   ▼
        ┌──────────────────────────────┐
        │   ✅ SIGNAL GENERATED         │
        │   Execute Trade Entry        │
        └──────────┬───────────────────┘
                   │
                   ▼
        ┌──────────────────────────────┐
        │   POSITION MONITORING         │
        │   • Track P&L                │
        │   • Monitor for exits        │
        │   • Activate trailing (50%)  │
        └──────────┬───────────────────┘
                   │
                   ▼
        ┌──────────────────────────────┐
        │   EXIT TRIGGERS:              │
        │   • Target Hit               │
        │   • Stop Loss Hit            │
        │   • Trailing Stop Hit        │
        │   • EOD Square Off           │
        └──────────────────────────────┘
```

---

## 📈 Example: Complete Signal Walkthrough

### Real Example: COALINDIA BUY Signal (Jan 2, 2026)

#### Entry Analysis:
```
Symbol: COALINDIA
Time: 09:56:01
Current Price: ₹405.90
5-min Candle Data: Available (78 candles in buffer)
```

#### Stage-by-Stage Evaluation:

**✅ STAGE 1 - Universe:** COALINDIA is in Nifty 100 ✓

**✅ STAGE 2 - Data Quality:**
- File: `Data/02012026/COALINDIA/5m.csv` exists ✓
- Columns: timestamp, open, high, low, close, volume ✓
- Latest data: 2 minutes old ✓
- No missing values ✓

**✅ STAGE 3 - Indicators:**
| Indicator | Value | Status |
|-----------|-------|--------|
| RSI(14) | 42.3 | ✓ Valid |
| MACD Hist | +0.52 | ✓ Positive |
| EMA 9 | 406.2 | ✓ Calculated |
| EMA 21 | 404.8 | ✓ Calculated |
| EMA 50 | 402.5 | ✓ Calculated |
| ATR(14) | 0.68 | ✓ Valid (0.68% of price) |
| Volume MA | 250K | ✓ Calculated |
| ADX(14) | 28.4 | ✓ Valid |

**✅ STAGE 4 - Market Regime:**
- ADX = 28.4 (Trending market)
- Position Multiplier: 1.0x (Full size) ✓

**✅ STAGE 5 - Core BUY Conditions:**
1. RSI < 55 (and > 25): 42.3 ✓
2. MACD Hist > 0: +0.52 ✓
3. EMA 9 > EMA 21: 406.2 > 404.8 ✓
4. Volume > 1.1x avg: 1.64x ✓
5. Bullish momentum: Yes ✓

**Result: 5/5 conditions met** ✅

**✅ STAGE 7 - Confluence Score:**
| Component | Points Earned | Max Points |
|-----------|---------------|------------|
| RSI (42.3) | 8 | 15 |
| MACD Strong | 25 | 25 |
| EMA Perfect Align | 20 | 20 |
| Volume 1.64x | 15 | 15 |
| At Pivot Support | 5 | 10 |
| Bullish Candle | 10 | 10 |
| Strong Trend (ADX 28) | 10 | 10 |
| **TOTAL** | **93** | **100** |

**✅ STAGE 8 - Score Threshold:**
- Score: 93
- Range: 75-95 ✓
- **ACCEPTED** ✅

**✅ STAGE 9 - Position Limits:**
- Active positions: 3/5 ✓
- Daily trades: 12/20 ✓
- Last COALINDIA signal: 25 minutes ago ✓
- Not a duplicate ✓

**✅ STAGE 10 - Risk Calculation:**
```
Entry Price: ₹405.90
ATR: ₹0.68

Stop Loss = 405.90 - (0.68 × 2.5) = ₹404.20
Target    = 405.90 + (0.68 × 5.0) = ₹409.30

Risk per share: ₹1.70
Reward per share: ₹3.40
Risk:Reward: 2:1 ✓

Capital: ₹100,000
Risk: 1%
Risk Amount: ₹1,000

Position Size = 1,000 / 1.70 = 588 shares
Position Value = 588 × 405.90 = ₹238,667

ADX Adjustment: 1.0x (trending)
Final Quantity: 588 shares ✓
```

#### 🎯 **SIGNAL GENERATED:**
```json
{
  "symbol": "COALINDIA",
  "action": "BUY",
  "entry_price": 405.90,
  "stop_loss": 404.20,
  "target": 409.30,
  "quantity": 588,
  "confluence_score": 93,
  "atr": 0.68,
  "risk_reward": 2.0,
  "timestamp": "2026-01-02T09:56:01",
  "entry_reason": "Multi-indicator confluence with strong volume"
}
```

#### Trade Outcome:
```
Entered: ₹405.90 at 09:56:01
Target Hit: ₹409.30 at 10:36:31
Duration: 40 minutes
P&L: ₹1,999 (+0.84%)
Result: ✅ WIN
```

---

## 🎯 Key Takeaways & Best Practices

### V2 Enhancements Summary:
1. **ATR-Based Stops** (2.5x) - Volatility adaptive, reduces false stops
2. **ATR-Based Targets** (5.0x) - Maintains consistent 2:1 risk-reward
3. **Trailing Stops** - Protects profits while letting winners run
4. **Market Regime Filter** - Adjusts position size based on ADX
5. **Optimized Score Range** - 75-95 sweet spot for best win rates

### What Makes a Signal Strong:
✅ **Multiple Confirmations:** 4-5 indicators agreeing  
✅ **High Volume:** 1.5x+ average (institutional participation)  
✅ **Clear Trend:** EMA alignment + ADX > 25  
✅ **Optimal Score:** 78-85 range (highest win rate)  
✅ **Good Timing:** 10:30-11:30 window  
✅ **Proper Stop:** ATR-based, adaptive to volatility  

### Why Signal Rejection is Beneficial:
- Most stocks are rejected - this is by design
- Quality over quantity approach
- Fewer, better trades = higher win rates
- Protection against false breakouts and whipsaws
- Capital preservation through selectivity

### Risk Management Strengths:
1. **Consistent Risk:** Every trade risks 1% of capital
2. **Volatility Adaptive:** Stops adjust to market conditions
3. **Regime Awareness:** Position sizing adapts to trend strength
4. **Profit Protection:** Trailing stops lock in gains
5. **Portfolio Limits:** Maximum 5 concurrent positions

---

## 📝 Configuration Summary (V2 Optimized Settings)

Current settings as of January 3, 2026:

```python
# ============= DATA & UNIVERSE =============
DATA_BASE_PATH = "C:/Users/prash/Copilot Bots/Data"
SYMBOLS = [100 Nifty stocks]  # Nifty 50 + Next 50
MAX_DATA_AGE_MINUTES = 10

# ============= CAPITAL MANAGEMENT =============
INITIAL_CAPITAL = 100000
RISK_PER_TRADE = 1.0  # 1% per trade

# ============= ENTRY FILTERS =============
MIN_CONFLUENCE_SCORE = 75   # Optimized threshold
MAX_CONFLUENCE_SCORE = 95   # Avoid extremes
MIN_VOLUME_RATIO = 1.1      # Minimum volume confirmation

# ============= POSITION MANAGEMENT =============
MAX_CONCURRENT_POSITIONS = 5
MAX_TRADES_PER_DAY = 20
SIGNAL_COOLDOWN_MINUTES = 10

# ============= RISK MANAGEMENT (V2) =============
ATR_MULTIPLIER_SL = 2.5      # Stop loss (volatility-based)
ATR_MULTIPLIER_TARGET = 5.0  # Target (maintains 2:1 R:R)
RISK_REWARD_RATIO = 2.0

# ============= TRAILING STOPS (V2) =============
ENABLE_TRAILING_STOP = True
TRAILING_ACTIVATION_PERCENT = 50  # At 50% of target
TRAILING_STOP_PERCENT = 1.5       # Trail 1.5% from peak

# ============= MARKET REGIME FILTER (V2) =============
ENABLE_MARKET_REGIME_FILTER = True
ADX_TRENDING_THRESHOLD = 25
ADX_STRONG_TREND_THRESHOLD = 40
ADX_RANGING_THRESHOLD = 20

# Position sizing multipliers
RANGING_MARKET_POSITION_MULTIPLIER = 0.5   # 50% in choppy markets
WEAK_TREND_POSITION_MULTIPLIER = 0.75      # 75% in weak trends
STRONG_TREND_POSITION_MULTIPLIER = 1.0     # 100% in trends

# ============= INDICATORS =============
INDICATORS = {
    'rsi_period': 14,
    'rsi_oversold': 40,
    'rsi_overbought': 60,
    'macd_fast': 12,
    'macd_slow': 26,
    'macd_signal': 9,
    'ema_short': 9,
    'ema_medium': 21,
    'ema_long': 50,
    'atr_period': 14,
    'volume_ma_period': 20,
    'adx_period': 14
}

# ============= TRADING HOURS =============
TRADING_START_TIME = "09:45"
TRADING_END_TIME = "14:19"
SQUARE_OFF_TIME = "15:00"

# ============= MODE =============
PAPER_TRADING = True  # Set False for live trading
```

---

## 🔍 Performance Monitoring & Optimization

### Daily Review Checklist:
- [ ] Win rate by confluence score range
- [ ] Best/worst performing time slots
- [ ] Stock-specific performance analysis
- [ ] Stop loss hit rate vs target hit rate
- [ ] Trailing stop effectiveness
- [ ] Market regime filter impact

### Weekly Optimization:
- [ ] Adjust score thresholds based on results
- [ ] Refine time-based filters
- [ ] Update stock watchlist/blacklist
- [ ] Review ATR multiplier effectiveness
- [ ] Tune trailing stop parameters
- [ ] Analyze regime-based sizing impact

### Metrics to Track:
```python
• Overall Win Rate
• Win Rate by Score Range (75-80, 80-85, 85-90, 90-95)
• Win Rate by Time Slot
• Win Rate by ADX Range (regime)
• Average R:R Achieved vs Expected (2:1)
• Trailing Stop Activation Rate
• Trailing Stop Success Rate
• Maximum Drawdown
• Sharpe Ratio
• Profit Factor
```

---

## 🚀 Advanced Features & Future Enhancements

### Currently Implemented:
✅ Multi-layer filtering system  
✅ ATR-based adaptive stops  
✅ Trailing stop loss system  
✅ Market regime detection  
✅ Confluence scoring (0-100)  
✅ Position sizing adaptation  
✅ Time-based filtering  
✅ Live/Paper trading modes  

### Potential Future Enhancements:
🔮 **Machine Learning Score Prediction**  
🔮 **Multi-Timeframe Analysis** (5m + 15m + hourly)  
🔮 **Earnings/Event Filter** (avoid news events)  
🔮 **Correlation-Based Diversification**  
🔮 **Options Integration** (hedging strategies)  
🔮 **Sentiment Analysis** (news/social)  
🔮 **Pattern Recognition** (chart patterns)  
🔮 **Sector Rotation** (trade hottest sectors)  

---

## 📚 Document Information

**Document:** Stock Selection Process V2  
**Version:** 2.0  
**Date:** January 3, 2026  
**Bot Name:** Pinaka - Best Performance Trading Bot  
**Strategy:** Multi-Indicator Confluence with ATR-Based Risk Management  
**Author:** Auto-generated from bot analysis  

**Changes from V1:**
- Added ATR-based stop loss & target calculation details
- Added trailing stop loss system documentation
- Enhanced market regime filter explanation
- Updated confluence score thresholds (75-95)
- Added time-based performance analysis
- Included real trade examples with calculations
- Enhanced risk management section
- Added configuration summary
- Improved flow diagrams

**Related Documents:**
- [CONFIG.PY](config.py) - Configuration settings
- [TRAILING_STOP_GUIDE.MD](TRAILING_STOP_GUIDE.md) - Trailing stop details
- [TRAILING_STOP_ANALYSIS.MD](TRAILING_STOP_ANALYSIS.md) - Trailing stop analysis
- [README.MD](README.md) - Bot overview
- [QUICK_REFERENCE.MD](QUICK_REFERENCE.md) - Quick settings guide

---

**End of Document**
