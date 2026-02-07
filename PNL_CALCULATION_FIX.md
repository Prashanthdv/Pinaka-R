# P&L Calculation Bug Fix - January 22, 2026

## Issues Found

### 1. **Zero P&L for Partial Exit Trades** ⚠️ CRITICAL
**Problem**: When partial profit booking occurred (at 50% target), and the remaining position hit the breakeven stop loss, the P&L showed as **ZERO** even though partial profit was already realized.

**Root Cause**: 
- Code was setting flag `partial_50_booked = True` during partial exits
- But in `close_position()` function, it was checking for `partial_booked` flag (wrong name!)
- This caused the partial P&L to **never be added** to the final P&L

**Example**:
```
Trade: HDFCAMC SELL (ACTUAL CASE FROM JAN 21, 2026)
Entry: ₹2480.90 × 43 shares
50% Target Hit at: ₹2458.80 (partial exit of 21 shares)
Partial P&L: ₹464.10 💰

Stop Loss moved to Entry (₹2480.90)
Remaining: 22 shares
Exit at Stop Loss: ₹2480.90

Expected TOTAL P&L: ₹464.10 (from partial exit)
Actual Recorded P&L: ₹0.00 ❌ (partial profit was lost!)

💸 LOST PROFIT: ₹464.10
```

### 2. **Incorrect P&L Percentage Calculation** 📊
**Problem**: P&L percentage was calculated using the **remaining quantity** after partial exit, not the **original total quantity**.

**Impact**: 
- If 50% was exited, the P&L% would be calculated on only 50% of capital
- Made percentages appear inflated or deflated
- Inaccurate performance metrics

**Example**:
```
Original Quantity: 100 shares
Partial Exit: 50 shares at profit
Remaining: 50 shares

P&L% should be calculated on: 100 shares (original capital)
Was being calculated on: 50 shares (remaining) ❌
```

### 3. **Incorrect Quantity Logged in CSV** 📝
**Problem**: Trade log CSV was saving the **remaining quantity** instead of the **original total quantity**.

**Impact**:
- CSV showed only 50% of actual shares traded
- Made it look like smaller positions than reality
- Analysis tools would show wrong position sizes

---

## Fixes Applied

### Fix 1: Added `original_quantity` Tracking
```python
# In execute_paper_trade() and execute_live_trade()
position = {
    ...
    'quantity': quantity,
    'original_quantity': quantity,  # Track original before partial exits
    ...
}
```

### Fix 2: Corrected Flag Name in P&L Calculation
```python
# OLD (WRONG):
if position.get('partial_booked', False):  # ❌ Wrong flag name!

# NEW (CORRECT):
if position.get('partial_50_booked', False):  # ✅ Correct flag
```

### Fix 3: Fixed P&L Percentage Calculation
```python
# OLD (WRONG):
pnl_percent = (pnl / (position['entry_price'] * position['quantity'])) * 100
# Uses remaining quantity ❌

# NEW (CORRECT):
original_qty = position.get('original_quantity', position['quantity'])
pnl_percent = (pnl / (position['entry_price'] * original_qty)) * 100
# Uses original total quantity ✅
```

### Fix 4: Corrected CSV Quantity Logging
```python
# OLD (WRONG):
'quantity': position['quantity'],  # Logs remaining quantity ❌

# NEW (CORRECT):
total_quantity = position.get('original_quantity', position['quantity'])
'quantity': total_quantity,  # Logs original total quantity ✅
```

---

## Testing Recommendations

1. **Check Historical Trades**: Review past trades with partial exits (check logs from Jan 21, 2026)
   - Look for trades with exit_reason containing partial exits
   - Verify if P&L should have been higher

2. **Monitor New Trades**: Watch for:
   - Trades that hit 50% target and book partial profit
   - Then hit breakeven stop loss
   - Verify P&L includes the partial profit

3. **Validate CSV Logs**: 
   - Check that quantity column shows original position size
   - Verify P&L and P&L% are accurate

---

## Impact Analysis

### Before Fix:
- ❌ Partial profits were **lost** when breakeven SL hit
- ❌ P&L% calculations were **incorrect**
- ❌ CSV logs showed **wrong quantities**
- ❌ Performance metrics were **inaccurate**

### After Fix:
- ✅ All partial profits are **properly included**
- ✅ P&L% calculated on **original capital**
- ✅ CSV logs show **correct quantities**
- ✅ Accurate performance tracking

---

## Files Modified

1. `scanner.py`:
   - Lines 306-322: Added `original_quantity` to paper trades
   - Lines 407-426: Added `original_quantity` to live trades  
   - Lines 681-696: Fixed P&L calculation with correct flag and original quantity
   - Lines 723-736: Fixed CSV logging to use original quantity

---

## Example: Corrected Trade Flow

```
📈 HDFCAMC SELL Position
Entry: ₹2480.90 × 22 shares = ₹54,579.80

Stage 1: 50% Target Hit
- Partial Exit: 11 shares @ ₹2470
- Partial P&L: (₹2480.90 - ₹2470) × 11 = ₹119.90 💰
- Remaining: 11 shares
- SL moved to Entry (₹2480.90)

Stage 2: Stop Loss Hit
- Exit: 11 shares @ ₹2480.90 (breakeven)
- Remaining P&L: (₹2480.90 - ₹2480.90) × 11 = ₹0.00

✅ TOTAL P&L: ₹119.90 + ₹0.00 = ₹119.90
✅ P&L%: ₹119.90 / ₹54,579.80 = 0.22%
✅ CSV Quantity: 22 shares (original)

Before Fix:
❌ Total P&L: ₹0.00 (partial profit lost!)
❌ P&L%: Wrong calculation
❌ CSV Quantity: 11 shares (only remaining)
```

---

## Next Steps

1. ✅ **Fix Applied**: Code updated in scanner.py
2. ⏳ **Testing**: Monitor next set of trades with partial exits
3. 📊 **Verify**: Check CSV logs match actual P&L
4. 🔍 **Review**: Analyze past trades to recalculate true performance

---

## Verified Affected Trades

### Trade #1: HDFCAMC (Jan 21, 2026) 
- **Type**: SELL
- **Entry**: ₹2480.90 × 43 shares  
- **Partial Exit**: 21 shares @ ₹2458.80
- **Actual Partial P&L**: ₹464.10 ✅
- **Remaining**: 22 shares
- **Final Exit**: ₹2480.90 (breakeven SL)
- **Recorded Total P&L**: ₹0.00 ❌
- **Should Have Been**: ₹464.10
- **Lost Profit**: ₹464.10 💸

### Trade #2: BAJAJHLDNG (Jan 21, 2026)
- **Type**: BUY
- **Entry**: ₹10,609.00 × 20 shares
- **Final Exit**: ₹10,609.00 (EOD)
- **Recorded P&L**: ₹0.00
- **Note**: Needs position log analysis to determine if partial exit occurred

**Estimated Total Lost Profit**: ~₹464+ (minimum from verified HDFCAMC trade)

---

**Fix Status**: ✅ COMPLETED
**Date**: January 22, 2026
**Priority**: CRITICAL - Affects all partial exit trades
