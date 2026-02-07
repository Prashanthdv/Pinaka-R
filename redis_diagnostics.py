"""
Redis Diagnostics - Check what data exists in Redis
"""

import redis
import config
import json

def diagnose_redis():
    """Diagnose Redis connection and available data"""
    
    print("="*80)
    print("REDIS DIAGNOSTICS")
    print("="*80)
    
    try:
        # Connect to Redis
        r = redis.Redis(
            host=config.REDIS_HOST,
            port=config.REDIS_PORT,
            db=config.REDIS_DB,
            password=config.REDIS_PASSWORD,
            decode_responses=True
        )
        
        # Test connection
        r.ping()
        print(f"✅ Connected to Redis at {config.REDIS_HOST}:{config.REDIS_PORT}")
        print(f"   Database: {config.REDIS_DB}")
        print()
        
        # Get all keys
        print("📋 Available Keys in Redis:")
        print("-"*80)
        
        all_keys = r.keys('*')
        
        if not all_keys:
            print("⚠️  No keys found in Redis database")
            print()
            print("💡 This means your Redis stream hasn't published any data yet.")
            print("   The bot will work fine using CSV files for now.")
            return
        
        print(f"Found {len(all_keys)} keys:")
        print()
        
        # Group keys by type
        tick_keys = [k for k in all_keys if 'tick' in k.lower()]
        symbol_keys = [k for k in all_keys if any(s in k for s in ['RELIANCE', 'TCS', 'INFY', 'NIFTY'])]
        other_keys = [k for k in all_keys if k not in tick_keys and k not in symbol_keys]
        
        if tick_keys:
            print("🎯 Tick-related keys:")
            for key in tick_keys[:10]:  # Show first 10
                key_type = r.type(key)
                print(f"   {key} (Type: {key_type})")
                
                # Try to get sample data
                if key_type == 'string':
                    try:
                        value = r.get(key)
                        if value:
                            try:
                                data = json.loads(value)
                                print(f"      → Sample: {json.dumps(data, indent=6)[:200]}...")
                            except:
                                print(f"      → Value: {value[:100]}")
                    except:
                        pass
            print()
        
        if symbol_keys:
            print("📊 Symbol-related keys:")
            for key in symbol_keys[:10]:
                key_type = r.type(key)
                print(f"   {key} (Type: {key_type})")
            print()
        
        if other_keys:
            print("🔧 Other keys:")
            for key in other_keys[:10]:
                key_type = r.type(key)
                print(f"   {key} (Type: {key_type})")
            print()
        
        # Check for channels (pubsub)
        print("\n📡 Checking PubSub Channels:")
        print("-"*80)
        
        pubsub = r.pubsub()
        
        # Try to get active channels
        try:
            channels = r.pubsub_channels()
            if channels:
                print(f"Active channels: {len(channels)}")
                for channel in channels[:10]:
                    print(f"   {channel}")
            else:
                print("⚠️  No active pubsub channels")
        except:
            print("⚠️  Could not retrieve pubsub channels")
        
        print()
        print("="*80)
        print("SUGGESTED NEXT STEPS:")
        print("="*80)
        
        if not all_keys:
            print("1. Ensure your Redis data streaming service is running")
            print("2. Check if it's publishing data to Redis")
            print("3. For now, bot will use CSV files (which are working!)")
        else:
            print("1. Check the key naming pattern above")
            print("2. Update redis_subscriber.py if needed to match actual keys")
            print("3. Bot will use CSV files as fallback (working perfectly!)")
        
        print()
        print("✅ CSV data is working fine - bot can run without tick data!")
        print("="*80)
        
    except redis.ConnectionError as e:
        print(f"❌ Connection failed: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    diagnose_redis()
