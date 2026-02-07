"""
Redis Tick Data Subscriber
Connects to Redis to receive real-time tick-by-tick data for position monitoring
"""

import redis
import json
import logging
from datetime import datetime
import config

logger = logging.getLogger(__name__)


class TickDataSubscriber:
    """Subscribe to Redis for real-time tick data"""
    
    def __init__(self, redis_host='localhost', redis_port=6379, redis_db=0, redis_password=None):
        """
        Initialize Redis subscriber for tick data
        
        Parameters:
        - redis_host: Redis server host
        - redis_port: Redis server port (default: 6379)
        - redis_db: Redis database number (default: 0)
        - redis_password: Redis password (optional)
        """
        self.redis_host = redis_host
        self.redis_port = redis_port
        self.redis_db = redis_db
        self.redis_password = redis_password
        self.redis_client = None
        self.pubsub = None
        self.connected = False
        
        try:
            self._connect()
        except Exception as e:
            logger.warning(f"⚠️ Failed to connect to Redis: {e}")
            logger.info("📊 Will fallback to CSV data for position monitoring")
    
    def _connect(self):
        """Connect to Redis server"""
        try:
            self.redis_client = redis.Redis(
                host=self.redis_host,
                port=self.redis_port,
                db=self.redis_db,
                password=self.redis_password,
                decode_responses=True,
                socket_connect_timeout=5
            )
            
            # Test connection
            self.redis_client.ping()
            self.connected = True
            logger.info(f"✅ Connected to Redis at {self.redis_host}:{self.redis_port}")
            
            # Initialize pubsub
            self.pubsub = self.redis_client.pubsub()
            
        except redis.ConnectionError as e:
            logger.error(f"❌ Redis connection failed: {e}")
            self.connected = False
            raise
        except Exception as e:
            logger.error(f"❌ Redis initialization error: {e}")
            self.connected = False
            raise
    
    def subscribe_to_symbol(self, symbol):
        """Subscribe to tick data for a specific symbol"""
        if not self.connected or self.pubsub is None:
            logger.warning(f"⚠️ Not connected to Redis, cannot subscribe to {symbol}")
            return False
        
        try:
            channel = f"tick:{symbol}"
            self.pubsub.subscribe(channel)
            logger.debug(f"📡 Subscribed to channel: {channel}")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to subscribe to {symbol}: {e}")
            return False
    
    def get_latest_tick(self, symbol):
        """Get latest tick data for a symbol from Redis"""
        if not self.connected:
            return None
        
        try:
            # Try to get latest tick from Redis key
            key = f"latest_tick:{symbol}"
            tick_data = self.redis_client.get(key)
            
            if tick_data:
                tick = json.loads(tick_data)
                # Redis uses 'price', 'last_price', or 'ltp' field
                ltp = tick.get('price', tick.get('last_price', tick.get('ltp', 0)))
                return {
                    'symbol': symbol,
                    'ltp': ltp,
                    'timestamp': tick.get('timestamp', datetime.now().isoformat()),
                    'volume': tick.get('volume', 0),
                    'oi': tick.get('oi', 0)
                }
            
            return None
            
        except json.JSONDecodeError as e:
            logger.error(f"❌ Failed to parse tick data for {symbol}: {e}")
            return None
        except Exception as e:
            logger.error(f"❌ Failed to get tick for {symbol}: {e}")
            return None
    
    def get_current_price(self, symbol):
        """Get current price for a symbol (LTP)"""
        tick = self.get_latest_tick(symbol)
        if tick:
            return tick.get('ltp', 0)
        return None
    
    def listen_to_ticks(self, callback=None, timeout=1):
        """
        Listen to tick messages (blocking call)
        
        Parameters:
        - callback: Function to call when tick received callback(symbol, tick_data)
        - timeout: Timeout in seconds for each message
        """
        if not self.connected or self.pubsub is None:
            logger.warning("⚠️ Not connected to Redis")
            return
        
        try:
            for message in self.pubsub.listen():
                if message['type'] == 'message':
                    try:
                        # Parse channel name to get symbol
                        channel = message['channel']
                        if channel.startswith('tick:'):
                            symbol = channel.replace('tick:', '')
                            
                            # Parse tick data
                            tick_data = json.loads(message['data'])
                            
                            if callback:
                                callback(symbol, tick_data)
                    except json.JSONDecodeError as e:
                        logger.error(f"❌ Failed to parse tick message: {e}")
                    except Exception as e:
                        logger.error(f"❌ Error processing tick: {e}")
                        
        except KeyboardInterrupt:
            logger.info("⏹️ Stopped listening to ticks")
        except Exception as e:
            logger.error(f"❌ Error listening to ticks: {e}")
    
    def close(self):
        """Close Redis connection"""
        try:
            if self.pubsub:
                self.pubsub.close()
            if self.redis_client:
                self.redis_client.close()
            self.connected = False
            logger.info("🔌 Redis connection closed")
        except Exception as e:
            logger.error(f"❌ Error closing Redis connection: {e}")
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()


def get_redis_subscriber():
    """
    Factory function to get Redis subscriber instance
    Returns None if Redis is not configured or connection fails
    """
    if not config.USE_REDIS_TICK_DATA:
        logger.info("📊 Redis tick data disabled in config")
        return None
    
    try:
        subscriber = TickDataSubscriber(
            redis_host=config.REDIS_HOST,
            redis_port=config.REDIS_PORT,
            redis_db=config.REDIS_DB,
            redis_password=config.REDIS_PASSWORD
        )
        
        if subscriber.connected:
            return subscriber
        else:
            return None
            
    except Exception as e:
        logger.warning(f"⚠️ Could not initialize Redis subscriber: {e}")
        return None
