"""
Quick test to verify ADX calculation is working
Run this to confirm ADX values are no longer 0
"""

import sys
sys.path.insert(0, r'C:\Users\prash\Copilot Bots\Pinaka_Dev_V1')

from best_performance_bot import BestPerformanceBot
from datetime import datetime
import config

# Get today's date for data path
today = datetime.now().strftime('%d%m%Y')
data_path = f"{config.DATA_BASE_PATH}\\{today}"

print("="*80)
print("ADX CALCULATION VERIFICATION TEST")
print("="*80)

# Initialize bot
bot = BestPerformanceBot(
    data_path=data_path,
    risk_reward_ratio=config.RISK_REWARD_RATIO,
    risk_per_trade=config.RISK_PER_TRADE
)

# Test a few symbols
test_symbols = ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK']

for symbol in test_symbols:
    print(f"\nTesting {symbol}...")
    
    # Load 5-minute data
    df_5m = bot.load_stock_data(symbol, timeframe='5m')
    if df_5m is None or len(df_5m) < 50:
        print(f"  ❌ No data for {symbol}")
        continue
    
    # Calculate indicators (including ADX)
    df_5m = bot.calculate_indicators(df_5m)
    
    # Check last 3 candles
    for i in range(max(0, len(df_5m)-3), len(df_5m)):
        row = df_5m.iloc[i]
        adx = row.get('adx', 0)
        rsi = row.get('rsi', 0)
        atr = row.get('atr', 0)
        
        status = "✅ OK" if adx > 0 else "❌ ZERO"
        print(f"  [{i}] ADX: {adx:.2f} | RSI: {rsi:.2f} | ATR: {atr:.2f} {status}")
    
    # Test 15-minute data (for MTF)
    print(f"\nTesting {symbol} - 15min (MTF)...")
    df_15m = bot.load_stock_data(symbol, timeframe='15m')
    if df_15m is None or len(df_15m) < 50:
        print(f"  ❌ No 15min data for {symbol}")
        continue
    
    df_15m = bot.calculate_indicators(df_15m)
    
    # Check last candle
    latest = df_15m.iloc[-1]
    adx_15m = latest.get('adx', 0)
    rsi_15m = latest.get('rsi', 0)
    
    status = "✅ OK" if adx_15m > 0 else "❌ ZERO"
    print(f"  15min ADX: {adx_15m:.2f} | RSI: {rsi_15m:.2f} {status}")
    
    # Check if ADX meets MTF requirement
    if adx_15m >= config.MTF_MIN_HTF_ADX:
        print(f"  ✅ ADX {adx_15m:.2f} >= {config.MTF_MIN_HTF_ADX} (MTF requirement MET)")
    elif adx_15m > 0:
        print(f"  ⚠️ ADX {adx_15m:.2f} < {config.MTF_MIN_HTF_ADX} (Trending requirement NOT met - will be filtered)")
    else:
        print(f"  ❌ ADX is ZERO - BROKEN CALCULATION!")

print("\n" + "="*80)
print("TEST COMPLETE")
print("="*80)
print("\nExpected Results:")
print("  ✅ ADX values should be > 0 (typically 10-50)")
print("  ✅ ADX >= 20 means trending market (good for trading)")
print("  ❌ ADX < 20 means ranging/choppy (should reduce position size)")
print("  ❌ ADX = 0 means calculation is BROKEN")
