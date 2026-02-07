"""
Test script to verify live CSV data format and Redis connection
"""

import pandas as pd
import os
import config
from redis_subscriber import get_redis_subscriber

def test_csv_format():
    """Test if CSV files are in correct format"""
    print("="*80)
    print("TESTING LIVE CSV DATA FORMAT")
    print("="*80)
    
    test_symbols = ['RELIANCE', 'TCS', 'INFY']
    timeframes = ['1m', '5m', '15m', '1h', '1d']
    
    for symbol in test_symbols:
        print(f"\nTesting {symbol}:")
        for tf in timeframes:
            csv_path = os.path.join(config.LIVE_DATA_PATH, tf, f"{symbol}.csv")
            
            if os.path.exists(csv_path):
                try:
                    df = pd.read_csv(csv_path)
                    
                    # Check columns
                    required_cols = ['datetime', 'open', 'high', 'low', 'close', 'volume']
                    missing_cols = [col for col in required_cols if col not in df.columns]
                    
                    if missing_cols:
                        print(f"  ❌ {tf:3} - Missing columns: {missing_cols}")
                    else:
                        # Parse timestamp
                        try:
                            df['timestamp'] = pd.to_datetime(df['datetime'], format='mixed')
                            latest = df.iloc[-1]
                            
                            print(f"  ✅ {tf:3} - {len(df)} rows | Latest: {latest['datetime']} | "
                                  f"Close: ₹{latest['close']:.2f} | Vol: {latest['volume']}")
                        except Exception as e:
                            print(f"  ⚠️  {tf:3} - Timestamp parsing error: {e}")
                            
                except Exception as e:
                    print(f"  ❌ {tf:3} - Error reading file: {e}")
            else:
                print(f"  ⚠️  {tf:3} - File not found")
    
    print("\n" + "="*80)


def test_redis_connection():
    """Test Redis connection and tick data"""
    print("\n" + "="*80)
    print("TESTING REDIS CONNECTION")
    print("="*80)
    
    try:
        subscriber = get_redis_subscriber()
        
        if subscriber and subscriber.connected:
            print("✅ Redis connection successful!")
            print(f"   Host: {subscriber.redis_host}")
            print(f"   Port: {subscriber.redis_port}")
            print(f"   DB:   {subscriber.redis_db}")
            
            # Test getting tick data for a symbol
            test_symbols = ['RELIANCE', 'TCS', 'INFY']
            print(f"\nTesting tick data retrieval:")
            
            for symbol in test_symbols:
                tick = subscriber.get_latest_tick(symbol)
                if tick:
                    print(f"  ✅ {symbol:10} - LTP: ₹{tick.get('ltp', 0):.2f}")
                else:
                    print(f"  ⚠️  {symbol:10} - No tick data available")
            
            subscriber.close()
        else:
            print("❌ Redis connection failed!")
            print("   Ensure Docker container is running on port 6379")
            
    except Exception as e:
        print(f"❌ Redis test failed: {e}")
    
    print("="*80)


def test_data_loading():
    """Test data loading through BestPerformanceBot"""
    print("\n" + "="*80)
    print("TESTING DATA LOADING IN BOT")
    print("="*80)
    
    from best_performance_bot import BestPerformanceBot
    
    # Create bot instance
    bot = BestPerformanceBot(
        data_path=config.DATA_BASE_PATH,
        risk_reward_ratio=config.RISK_REWARD_RATIO,
        risk_per_trade=config.RISK_PER_TRADE
    )
    
    test_symbols = ['RELIANCE', 'TCS', 'INFY']
    
    for symbol in test_symbols:
        print(f"\nTesting {symbol}:")
        
        # Test different timeframes
        for tf in ['5m', '15m', '1h']:
            df = bot.load_stock_data(symbol, timeframe=tf)
            
            if df is not None:
                latest = df.iloc[-1]
                print(f"  ✅ {tf:3} - {len(df)} rows | Latest: {latest['timestamp']} | "
                      f"Close: ₹{latest['close']:.2f}")
            else:
                print(f"  ❌ {tf:3} - Failed to load data")
    
    print("\n" + "="*80)


def main():
    """Run all tests"""
    print("\n" + "="*80)
    print("LIVE DATA INTEGRATION TEST")
    print("="*80)
    print(f"Live Data Path: {config.LIVE_DATA_PATH}")
    print(f"Use Live CSV:   {config.USE_LIVE_CSV_DATA}")
    print(f"Use Redis Tick: {config.USE_REDIS_TICK_DATA}")
    print("="*80)
    
    # Test 1: CSV Format
    test_csv_format()
    
    # Test 2: Redis Connection
    test_redis_connection()
    
    # Test 3: Data Loading in Bot
    test_data_loading()
    
    print("\n" + "="*80)
    print("ALL TESTS COMPLETED")
    print("="*80)


if __name__ == "__main__":
    main()
