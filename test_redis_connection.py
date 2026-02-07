"""
Quick Redis Connection Test
"""

import redis
import config

def test_redis_connection():
    """Test Redis connection and show server info"""
    
    print("="*70)
    print("TESTING REDIS CONNECTION")
    print("="*70)
    print()
    
    print(f"Attempting to connect to:")
    print(f"  Host:     {config.REDIS_HOST}")
    print(f"  Port:     {config.REDIS_PORT}")
    print(f"  Database: {config.REDIS_DB}")
    print(f"  Password: {'***' if config.REDIS_PASSWORD else 'None'}")
    print()
    
    try:
        # Create Redis connection
        r = redis.Redis(
            host=config.REDIS_HOST,
            port=config.REDIS_PORT,
            db=config.REDIS_DB,
            password=config.REDIS_PASSWORD,
            decode_responses=True,
            socket_connect_timeout=5
        )
        
        # Test connection
        r.ping()
        
        # Get server info
        info = r.info()
        
        print("✅ CONNECTION SUCCESSFUL!")
        print("="*70)
        print()
        print("📊 REDIS SERVER INFORMATION:")
        print("-"*70)
        print(f"Redis Version:      {info.get('redis_version', 'N/A')}")
        print(f"OS:                 {info.get('os', 'N/A')}")
        print(f"Architecture:       {info.get('arch_bits', 'N/A')}-bit")
        print(f"Process ID:         {info.get('process_id', 'N/A')}")
        print(f"Uptime (days):      {info.get('uptime_in_days', 'N/A')}")
        print(f"Connected Clients:  {info.get('connected_clients', 'N/A')}")
        print(f"Used Memory:        {info.get('used_memory_human', 'N/A')}")
        print(f"Max Memory Policy:  {info.get('maxmemory_policy', 'N/A')}")
        print()
        
        # Database info
        print("💾 DATABASE INFORMATION:")
        print("-"*70)
        print(f"Current Database:   {config.REDIS_DB}")
        print(f"Total Keys:         {r.dbsize()}")
        print()
        
        # Check for any keys
        keys = r.keys('*')
        if keys:
            print(f"📋 FOUND {len(keys)} KEYS:")
            print("-"*70)
            for i, key in enumerate(keys[:10], 1):
                key_type = r.type(key)
                print(f"{i}. {key} ({key_type})")
            
            if len(keys) > 10:
                print(f"... and {len(keys) - 10} more")
        else:
            print("⚠️  NO KEYS FOUND")
            print("-"*70)
            print("The Redis database is empty (no data published yet)")
        
        print()
        print("="*70)
        print("✅ REDIS IS READY TO USE")
        print("="*70)
        print()
        print("Next steps:")
        print("1. Bot will connect to Redis for tick data (when available)")
        print("2. CSV files are working perfectly for analysis")
        print("3. You can start the bot: python scanner.py")
        print()
        
        return True
        
    except redis.ConnectionError as e:
        print("❌ CONNECTION FAILED!")
        print("="*70)
        print(f"Error: {e}")
        print()
        print("Troubleshooting:")
        print("1. Check if Docker container is running: docker ps")
        print("2. Verify port 6379 is accessible")
        print("3. Check password configuration in config.py")
        print()
        return False
        
    except redis.AuthenticationError as e:
        print("❌ AUTHENTICATION FAILED!")
        print("="*70)
        print(f"Error: {e}")
        print()
        print("Fix:")
        print("1. Check REDIS_PASSWORD in config.py")
        print("2. Verify Docker container password setting")
        print()
        return False
        
    except Exception as e:
        print("❌ ERROR!")
        print("="*70)
        print(f"Error: {e}")
        print()
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    test_redis_connection()
