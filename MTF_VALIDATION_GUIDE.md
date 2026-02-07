# 🎯 Multi-Timeframe (MTF) Validation Guide

## Overview

The Multi-Timeframe Validation system has been implemented to **filter out low-quality signals** by ensuring that 5-minute signals are confirmed by higher timeframes (15-minute, 1-hour) before executing trades.

---

## 🔧 Configuration Settings

### Location: `config.py`

```python
# Multi-Timeframe Confirmation Configuration
ENABLE_MTF_VALIDATION = True  # Enable/disable MTF validation
MTF_HIGHER_TIMEFRAMES = ['15m']  # Timeframes to validate against
MTF_REQUIRE_ALL_ALIGN = False  # Majority (50%) alignment required
MTF_MIN_HTF_ADX = 20  # Minimum ADX in higher timeframe
```

### Configuration Options:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `ENABLE_MTF_VALIDATION` | `True` | Master switch for MTF validation |
| `MTF_HIGHER_TIMEFRAMES` | `['15m']` | List of higher timeframes to check (15m, 1h, etc.) |
| `MTF_REQUIRE_ALL_ALIGN` | `False` | If True: All HTF must align; If False: 50%+ must align |
| `MTF_MIN_HTF_ADX` | `20` | Minimum ADX required in HTF for trend confirmation |

---

## 📊 How MTF Validation Works

### Step 1: Signal Generation
- Bot scans 5-minute data and finds potential BUY/SELL signals
- Calculates confluence score (75-95 range)

### Step 2: Higher Timeframe Validation
For each higher timeframe (15m, 1h), the system checks **4 alignment factors**:

#### For BUY Signals:
1. ✅ **EMA Alignment**: EMA 9 > EMA 21 (bullish trend)
2. ✅ **MACD Confirmation**: MACD Histogram > 0 (positive momentum)
3. ✅ **RSI Range**: 30 < RSI < 65 (favorable zone)
4. ✅ **Trend Strength**: ADX ≥ 20 (trending market)

#### For SELL Signals:
1. ✅ **EMA Alignment**: EMA 9 < EMA 21 (bearish trend)
2. ✅ **MACD Confirmation**: MACD Histogram < 0 (negative momentum)
3. ✅ **RSI Range**: 35 < RSI < 70 (favorable zone)
4. ✅ **Trend Strength**: ADX ≥ 20 (trending market)

### Step 3: Alignment Decision
- **Pass**: At least **3 out of 4 checks** must pass per timeframe
- If majority of timeframes align → Signal **APPROVED** ✅
- If alignment fails → Signal **REJECTED** ❌

### Step 4: Signal Execution
- Only MTF-validated signals are executed
- Rejected signals are logged but not traded

---

## 📈 Example Scenarios

### Scenario 1: Strong Signal (APPROVED ✅)

```
Symbol: RELIANCE
5min Signal: BUY @ ₹2,450
Confluence Score: 82/100

15min Validation:
  ✓ EMA Bullish (EMA9: 2,448 > EMA21: 2,440)
  ✓ MACD Bullish (Histogram: 0.45)
  ✓ RSI Favorable (RSI: 52)
  ✓ Trend Strong (ADX: 28)
  
Alignment Score: 4/4 ✓ APPROVED
Result: Trade EXECUTED
```

### Scenario 2: Weak Signal (REJECTED ❌)

```
Symbol: TCS
5min Signal: SELL @ ₹3,850
Confluence Score: 78/100

15min Validation:
  ✗ EMA Bullish (EMA9: 3,855 > EMA21: 3,840) - Conflicting!
  ✓ MACD Bearish (Histogram: -0.15)
  ✓ RSI Favorable (RSI: 58)
  ✗ Trend Weak (ADX: 18) - Below threshold!
  
Alignment Score: 2/4 ✗ REJECTED
Result: Trade SKIPPED
```

---

## 🎮 How to Use

### 1. Enable MTF Validation (Default)
```python
# config.py
ENABLE_MTF_VALIDATION = True
MTF_HIGHER_TIMEFRAMES = ['15m']
```

Run the bot as normal:
```bash
python scanner.py
```

### 2. Add Multiple Timeframes
For stronger validation, check both 15min AND 1hr:
```python
MTF_HIGHER_TIMEFRAMES = ['15m', '1h']
MTF_REQUIRE_ALL_ALIGN = False  # At least 1 must align
```

### 3. Strict Mode (All Must Align)
For ultra-conservative trading:
```python
MTF_HIGHER_TIMEFRAMES = ['15m', '1h']
MTF_REQUIRE_ALL_ALIGN = True  # BOTH must align
```

### 4. Disable MTF Validation
To revert to original behavior:
```python
ENABLE_MTF_VALIDATION = False
```

---

## 📋 Log Output Examples

### MTF Validation Enabled:

```
📊 RELIANCE - BUY SIGNAL
────────────────────────────────────────────────────────────────────────────────
Confluence Score: 82/100 - GOOD
Entry Price:      ₹2,450.00
Stop Loss:        ₹2,425.00
Target:           ₹2,500.00
Risk:             ₹25.00
Reward:           ₹50.00
R:R Ratio:        1:2.00
Technical Details:
  RSI:            52.34
  MACD:           0.0045
  Trend:          BULLISH
  Time:           2026-01-06 10:15:00
  MTF Status:     ✅ CONFIRMED (1/1 timeframes)
    15m   ✓  Score: 4/4 | RSI: 51.2 | ADX: 28.5
────────────────────────────────────────────────────────────────────────────────
🎯 POSITION OPENED - BUY RELIANCE
```

### MTF Validation Rejected:

```
📊 TCS - SELL SIGNAL
────────────────────────────────────────────────────────────────────────────────
Confluence Score: 78/100 - GOOD
Entry Price:      ₹3,850.00
Stop Loss:        ₹3,875.00
Target:           ₹3,800.00
Risk:             ₹25.00
Reward:           ₹50.00
R:R Ratio:        1:2.00
Technical Details:
  RSI:            58.20
  MACD:           -0.0015
  Trend:          BEARISH
  Time:           2026-01-06 10:15:00
  MTF Status:     ❌ REJECTED (0/1 timeframes)
    15m   ✗  Score: 2/4 | RSI: 58.3 | ADX: 18.2

❌ MTF: TCS SELL signal rejected - HTF not aligned (0/1)
⏳ Signal not executed (MTF validation failed)
```

---

## 🎯 Benefits

### 1. **Reduced False Signals**
- Filters out counter-trend signals that only appear in 5min data
- Ensures institutional-level trend alignment

### 2. **Higher Win Rate**
- Only trades when multiple timeframes agree
- Reduces whipsaws and choppy market trades

### 3. **Better Risk Management**
- Avoids entering against the prevailing trend
- Improves overall profitability

### 4. **Flexibility**
- Easy to enable/disable
- Configurable strictness levels
- Can add more timeframes as needed

---

## ⚙️ Advanced Configuration

### Scenario 1: Day Trader (Fast Signals)
```python
ENABLE_MTF_VALIDATION = True
MTF_HIGHER_TIMEFRAMES = ['15m']  # Only check 15min
MTF_REQUIRE_ALL_ALIGN = False
MTF_MIN_HTF_ADX = 15  # Lower threshold for more signals
```

### Scenario 2: Swing Trader (Quality Focus)
```python
ENABLE_MTF_VALIDATION = True
MTF_HIGHER_TIMEFRAMES = ['15m', '1h', '4h']  # Multiple timeframes
MTF_REQUIRE_ALL_ALIGN = True  # All must align
MTF_MIN_HTF_ADX = 25  # Strong trends only
```

### Scenario 3: Scalper (Maximum Signals)
```python
ENABLE_MTF_VALIDATION = False  # Disable for more opportunities
```

---

## 🔍 Troubleshooting

### Issue: No signals generated after enabling MTF

**Possible Reasons:**
1. Higher timeframe data not available
2. MTF criteria too strict
3. Market is ranging (conflicting timeframes)

**Solutions:**
```python
# Make validation less strict
MTF_REQUIRE_ALL_ALIGN = False
MTF_MIN_HTF_ADX = 15  # Lower from 20 to 15

# Or check if data exists
# Ensure you have 15min data files in your Data folder
```

### Issue: Too many signals still getting through

**Solution: Make validation stricter**
```python
MTF_REQUIRE_ALL_ALIGN = True  # All must align
MTF_MIN_HTF_ADX = 25  # Increase threshold
MTF_HIGHER_TIMEFRAMES = ['15m', '1h']  # Add more timeframes
```

---

## 📊 Performance Monitoring

Track MTF validation effectiveness in your logs:

```python
# Monitor these metrics:
- Total signals generated (before MTF)
- Signals validated (after MTF)
- Rejection rate
- Win rate comparison (with vs without MTF)
```

Example analysis:
```
Before MTF: 50 signals/day, 60% win rate
After MTF:  15 signals/day, 75% win rate

Result: 3x fewer trades but 25% higher win rate
Better quality over quantity ✅
```

---

## 🚀 Next Steps

1. **Enable MTF validation** with default settings
2. **Monitor performance** for 5-10 trading days
3. **Adjust parameters** based on results
4. **Compare win rates** before/after MTF
5. **Fine-tune** timeframes and thresholds

---

## 📝 Technical Implementation

### Files Modified:

1. **config.py**
   - Added MTF configuration parameters

2. **best_performance_bot.py**
   - Added `validate_multi_timeframe()` method
   - Added `get_live_signals_with_mtf()` method
   - Validates each signal against higher timeframes

3. **scanner.py**
   - Updated to use MTF-validated signals
   - Enhanced logging to show MTF validation results

### Code Flow:

```
1. Scanner scans symbol (5min data)
2. Bot generates signal with confluence score
3. MTF validation triggered:
   a. Load 15min data
   b. Calculate 15min indicators
   c. Check 4 alignment factors
   d. Score: 3/4 needed to pass
4. If validated → Execute trade
5. If rejected → Skip and log reason
```

---

## ✅ Verification

To verify MTF is working, check your logs for:

```
✅ MTF: RELIANCE BUY signal confirmed - HTF aligned (1/1)
❌ MTF: TCS SELL signal rejected - HTF not aligned (0/1)
```

You should see:
- Fewer total trades executed
- More detailed MTF status in signal logs
- Higher quality signals being taken

---

**Date Implemented:** January 6, 2026  
**Version:** Pinaka Dev V1.2 - Multi-Timeframe Validation

