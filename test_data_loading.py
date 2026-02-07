"""
Diagnostic script to test data loading from live CSV path
"""

import config
from best_performance_bot import BestPerformanceBot
import os

def test_data_loading():
    """Test if bot can load data from live CSV path"""
    
    print("="*80)
    print("DATA LOADING DIAGNOSTIC")
    print("="*80)
    print()
    
    print("Configuration:")
    print(f"  USE_LIVE_CSV_DATA: {config.USE_LIVE_CSV_DATA}")
    print(f"  LIVE_DATA_PATH: {config.LIVE_DATA_PATH}")
    print(f"  DATA_BASE_PATH: {config.DATA_BASE_PATH}")
    print()
    
    # Initialize bot with live data path
    if config.USE_LIVE_CSV_DATA and hasattr(config, 'LIVE_DATA_PATH'):
        data_path = config.LIVE_DATA_PATH
        print(f"✅ Using Live CSV Data Path: {data_path}")
    else:
        from datetime import datetime
        today = datetime.now().strftime('%d%m%Y')
        data_path = f"{config.DATA_BASE_PATH}\\{today}"
        print(f"⚠️  Using Legacy Date Path: {data_path}")
    
    print()
    print("="*80)
    print("TESTING BOT INITIALIZATION")
    print("="*80)
    
    bot = BestPerformanceBot(
        data_path=data_path,
        risk_reward_ratio=config.RISK_REWARD_RATIO,
        risk_per_trade=config.RISK_PER_TRADE
    )
    
    print(f"✅ Bot initialized with data_path: {bot.data_path}")
    print()
    
    # Test loading data for a few symbols
    test_symbols = ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'ICICIBANK']
    test_timeframes = ['5m', '15m', '1h']
    
    print("="*80)
    print("TESTING DATA LOADING FOR SYMBOLS")
    print("="*80)
    print()
    
    successful_loads = 0
    failed_loads = 0
    
    for symbol in test_symbols:
        print(f"Testing {symbol}:")
        for tf in test_timeframes:
            try:
                df = bot.load_stock_data(symbol, timeframe=tf)
                
                if df is not None and len(df) > 0:
                    latest = df.iloc[-1]
                    print(f"  ✅ {tf:3} - {len(df):3} rows | Latest: {latest['timestamp']} | Close: ₹{latest['close']:.2f}")
                    successful_loads += 1
                else:
                    print(f"  ❌ {tf:3} - No data loaded")
                    failed_loads += 1
                    
            except Exception as e:
                print(f"  ❌ {tf:3} - Error: {e}")
                failed_loads += 1
        
        print()
    
    print("="*80)
    print("SUMMARY")
    print("="*80)
    print(f"Successful loads: {successful_loads}")
    print(f"Failed loads: {failed_loads}")
    print()
    
    if successful_loads > 0:
        print("✅ DATA LOADING IS WORKING!")
        print("   Bot can load data from the configured path.")
        print()
        print("Next steps:")
        print("1. Run: python scanner.py")
        print("2. Bot should now generate signals from live CSV data")
    else:
        print("❌ DATA LOADING FAILED!")
        print()
        print("Troubleshooting:")
        print("1. Check if CSV files exist in:")
        print(f"   {config.LIVE_DATA_PATH}")
        print("2. Verify file naming: {SYMBOL}.csv")
        print("3. Check folder structure: {timeframe}/{SYMBOL}.csv")
    
    print("="*80)


if __name__ == "__main__":
    test_data_loading()
