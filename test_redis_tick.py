"""
Test Redis tick data retrieval for position monitoring
"""

import config
from redis_subscriber import get_redis_subscriber
import json

def test_redis_tick_retrieval():
    """Test if we can get tick data from Redis"""
    
    print("="*80)
    print("TESTING REDIS TICK DATA RETRIEVAL")
    print("="*80)
    print()
    
    subscriber = get_redis_subscriber()
    
    if not subscriber or not subscriber.connected:
        print("❌ Redis subscriber not connected!")
        return
    
    print("✅ Redis subscriber connected")
    print()
    
    # Test symbols
    test_symbols = ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'ICICIBANK']
    
    print("Testing tick data retrieval:")
    print("-"*80)
    
    for symbol in test_symbols:
        # Method 1: get_current_price
        price = subscriber.get_current_price(symbol)
        
        # Method 2: get_latest_tick
        tick = subscriber.get_latest_tick(symbol)
        
        # Method 3: Direct Redis key access
        try:
            key = f"latest_tick:{symbol}"
            raw_data = subscriber.redis_client.get(key)
            
            print(f"\n{symbol}:")
            print(f"  get_current_price(): {price if price else 'None'}")
            print(f"  get_latest_tick(): {tick if tick else 'None'}")
            print(f"  Raw Redis key '{key}': {raw_data[:100] if raw_data else 'None'}")
            
            if raw_data:
                try:
                    data = json.loads(raw_data)
                    print(f"  Parsed data: {json.dumps(data, indent=4)}")
                except:
                    print(f"  Raw (not JSON): {raw_data}")
                    
        except Exception as e:
            print(f"  Error: {e}")
    
    print()
    print("="*80)
    print("CHECKING ALL AVAILABLE TICK KEYS")
    print("="*80)
    
    # Get all tick keys
    all_keys = subscriber.redis_client.keys('latest_tick:*')
    print(f"\nFound {len(all_keys)} tick keys in Redis:")
    
    if all_keys:
        print("\nSample keys (first 10):")
        for key in all_keys[:10]:
            try:
                raw_data = subscriber.redis_client.get(key)
                if raw_data:
                    data = json.loads(raw_data)
                    ltp = data.get('last_price', data.get('ltp', 0))
                    print(f"  {key:30} → LTP: ₹{ltp:.2f}")
            except:
                print(f"  {key:30} → Error parsing")
    
    subscriber.close()
    print()
    print("="*80)


if __name__ == "__main__":
    test_redis_tick_retrieval()
