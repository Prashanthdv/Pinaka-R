"""
Zerodha Kite Connect Integration Module
Handles authentication, order placement, and position management
"""

from kiteconnect import KiteConnect
from kiteconnect import KiteTicker
import logging
import os
import json
from datetime import datetime
import config

logger = logging.getLogger(__name__)


class KiteBroker:
    """Wrapper class for Zerodha Kite Connect API"""
    
    def __init__(self, api_key, api_secret, user_id=None):
        """
        Initialize Kite Connect
        
        Parameters:
        - api_key: Your Zerodha API key
        - api_secret: Your Zerodha API secret
        - user_id: Your Zerodha client ID (optional, for logging)
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.user_id = user_id
        self.kite = None
        self.access_token = None
        self.ticker = None
        
        # Token storage file
        self.token_file = os.path.join(os.path.dirname(__file__), 'kite_access_token.json')
        
    def initialize(self):
        """Initialize Kite Connect instance"""
        self.kite = KiteConnect(api_key=self.api_key)
        logger.info("🔌 Kite Connect initialized")
        
    def get_login_url(self):
        """Get login URL for authentication"""
        if not self.kite:
            self.initialize()
        login_url = self.kite.login_url()
        logger.info(f"🔗 Login URL: {login_url}")
        return login_url
    
    def set_access_token_from_request(self, request_token):
        """
        Generate and set access token from request token
        
        Parameters:
        - request_token: Request token from login callback
        """
        try:
            data = self.kite.generate_session(request_token, api_secret=self.api_secret)
            self.access_token = data["access_token"]
            self.kite.set_access_token(self.access_token)
            
            # Save token to file
            self._save_access_token(self.access_token, data.get("user_id"))
            
            logger.info(f"✅ Access token generated and saved for user: {data.get('user_name')}")
            return True
        except Exception as e:
            logger.error(f"❌ Error generating access token: {e}")
            return False
    
    def load_access_token(self):
        """Load saved access token from file"""
        try:
            if os.path.exists(self.token_file):
                with open(self.token_file, 'r') as f:
                    data = json.load(f)
                    
                # Check if token is from today
                token_date = datetime.fromisoformat(data.get('timestamp', ''))
                if token_date.date() == datetime.now().date():
                    self.access_token = data['access_token']
                    if not self.kite:
                        self.initialize()
                    self.kite.set_access_token(self.access_token)
                    logger.info(f"✅ Loaded access token for user: {data.get('user_id')}")
                    return True
                else:
                    logger.warning("⚠️ Access token expired. Please login again.")
                    return False
            else:
                logger.warning("⚠️ No saved access token found")
                return False
        except Exception as e:
            logger.error(f"❌ Error loading access token: {e}")
            return False
    
    def _save_access_token(self, access_token, user_id=None):
        """Save access token to file"""
        try:
            data = {
                'access_token': access_token,
                'user_id': user_id or self.user_id,
                'timestamp': datetime.now().isoformat()
            }
            with open(self.token_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"❌ Error saving access token: {e}")
    
    def get_profile(self):
        """Get user profile"""
        try:
            profile = self.kite.profile()
            logger.info(f"👤 Profile: {profile['user_name']} ({profile['email']})")
            return profile
        except Exception as e:
            logger.error(f"❌ Error fetching profile: {e}")
            return None
    
    def get_margins(self):
        """Get account margins"""
        try:
            margins = self.kite.margins()
            equity_margin = margins.get('equity', {})
            available = equity_margin.get('available', {}).get('cash', 0)
            logger.info(f"💰 Available margin: ₹{available:,.2f}")
            return margins
        except Exception as e:
            logger.error(f"❌ Error fetching margins: {e}")
            return None
    
    def place_order(self, symbol, transaction_type, quantity, order_type='MARKET', 
                    product='MIS', price=None, trigger_price=None, 
                    stop_loss=None, target=None):
        """
        Place an order on Zerodha
        
        Parameters:
        - symbol: Trading symbol (e.g., 'RELIANCE')
        - transaction_type: 'BUY' or 'SELL'
        - quantity: Number of shares
        - order_type: 'MARKET', 'LIMIT', 'SL', 'SL-M'
        - product: 'MIS' (intraday) or 'CNC' (delivery)
        - price: Limit price (for LIMIT orders)
        - trigger_price: Trigger price (for SL orders)
        - stop_loss: Stop loss price (optional, for bracket orders)
        - target: Target price (optional, for bracket orders)
        
        Returns:
        - order_id if successful, None otherwise
        """
        try:
            # Build order parameters
            order_params = {
                'tradingsymbol': symbol,
                'exchange': 'NSE',
                'transaction_type': transaction_type,
                'quantity': quantity,
                'order_type': order_type,
                'product': product,
                'variety': 'regular'
            }
            
            if price:
                order_params['price'] = price
            
            if trigger_price:
                order_params['trigger_price'] = trigger_price
            
            # Place order
            order_id = self.kite.place_order(**order_params)
            
            logger.info(f"✅ Order placed: {transaction_type} {quantity} {symbol} | Order ID: {order_id}")
            
            # Place stop loss and target as separate orders if provided
            if stop_loss and order_type == 'MARKET':
                self._place_sl_order(symbol, 'SELL' if transaction_type == 'BUY' else 'BUY', 
                                    quantity, stop_loss, product)
            
            if target and order_type == 'MARKET':
                self._place_target_order(symbol, 'SELL' if transaction_type == 'BUY' else 'BUY',
                                        quantity, target, product)
            
            return order_id
            
        except Exception as e:
            logger.error(f"❌ Error placing order for {symbol}: {e}")
            return None
    
    def _place_sl_order(self, symbol, transaction_type, quantity, trigger_price, product):
        """Place stop loss order"""
        try:
            order_id = self.kite.place_order(
                tradingsymbol=symbol,
                exchange='NSE',
                transaction_type=transaction_type,
                quantity=quantity,
                order_type='SL-M',
                product=product,
                variety='regular',
                trigger_price=trigger_price
            )
            logger.info(f"🛡️ Stop Loss placed at ₹{trigger_price:.2f} | Order ID: {order_id}")
            return order_id
        except Exception as e:
            logger.error(f"❌ Error placing SL order: {e}")
            return None
    
    def _place_target_order(self, symbol, transaction_type, quantity, price, product):
        """Place target order"""
        try:
            order_id = self.kite.place_order(
                tradingsymbol=symbol,
                exchange='NSE',
                transaction_type=transaction_type,
                quantity=quantity,
                order_type='LIMIT',
                product=product,
                variety='regular',
                price=price
            )
            logger.info(f"🎯 Target placed at ₹{price:.2f} | Order ID: {order_id}")
            return order_id
        except Exception as e:
            logger.error(f"❌ Error placing target order: {e}")
            return None
    
    def modify_order(self, order_id, quantity=None, price=None, trigger_price=None):
        """Modify an existing order"""
        try:
            params = {'variety': 'regular', 'order_id': order_id}
            if quantity:
                params['quantity'] = quantity
            if price:
                params['price'] = price
            if trigger_price:
                params['trigger_price'] = trigger_price
            
            self.kite.modify_order(**params)
            logger.info(f"✏️ Order modified: {order_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Error modifying order {order_id}: {e}")
            return False
    
    def cancel_order(self, order_id, variety='regular'):
        """Cancel an order"""
        try:
            self.kite.cancel_order(variety=variety, order_id=order_id)
            logger.info(f"🚫 Order cancelled: {order_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Error cancelling order {order_id}: {e}")
            return False
    
    def get_positions(self):
        """Get current positions"""
        try:
            positions = self.kite.positions()
            return positions
        except Exception as e:
            logger.error(f"❌ Error fetching positions: {e}")
            return None
    
    def get_orders(self):
        """Get order history"""
        try:
            orders = self.kite.orders()
            return orders
        except Exception as e:
            logger.error(f"❌ Error fetching orders: {e}")
            return None
    
    def get_ltp(self, symbols):
        """
        Get last traded price for symbols
        
        Parameters:
        - symbols: List of symbols (e.g., ['NSE:RELIANCE', 'NSE:TCS'])
        
        Returns:
        - Dictionary with symbol as key and LTP data
        """
        try:
            # Format symbols with exchange
            formatted_symbols = [f"NSE:{symbol}" if ':' not in symbol else symbol 
                               for symbol in symbols]
            ltp_data = self.kite.ltp(formatted_symbols)
            return ltp_data
        except Exception as e:
            logger.error(f"❌ Error fetching LTP: {e}")
            return None
    
    def square_off_all_positions(self):
        """Square off all open positions"""
        try:
            positions = self.get_positions()
            if not positions:
                return
            
            net_positions = positions.get('net', [])
            for position in net_positions:
                if position['quantity'] != 0:
                    symbol = position['tradingsymbol']
                    quantity = abs(position['quantity'])
                    transaction_type = 'SELL' if position['quantity'] > 0 else 'BUY'
                    
                    order_id = self.place_order(
                        symbol=symbol,
                        transaction_type=transaction_type,
                        quantity=quantity,
                        order_type='MARKET',
                        product=position['product']
                    )
                    
                    if order_id:
                        logger.info(f"📤 Squared off position: {symbol}")
            
            logger.info("✅ All positions squared off")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error squaring off positions: {e}")
            return False
    
    def is_authenticated(self):
        """Check if authenticated"""
        return self.kite is not None and self.access_token is not None


def authenticate_kite():
    """
    Helper function to authenticate Kite Connect
    Returns authenticated KiteBroker instance or None
    """
    if not config.KITE_API_KEY or not config.KITE_API_SECRET:
        logger.error("❌ Kite API credentials not configured in config.py")
        return None
    
    broker = KiteBroker(
        api_key=config.KITE_API_KEY,
        api_secret=config.KITE_API_SECRET,
        user_id=config.KITE_USER_ID
    )
    
    # Try to load saved token first
    if broker.load_access_token():
        # Verify token is valid
        try:
            profile = broker.get_profile()
            if profile:
                logger.info(f"✅ Authenticated as {profile['user_name']}")
                return broker
        except:
            logger.warning("⚠️ Saved token is invalid")
    
    # Need fresh authentication
    logger.info("🔐 Authentication required")
    logger.info("="*80)
    logger.info("ZERODHA KITE AUTHENTICATION STEPS:")
    logger.info("1. Open the login URL below in your browser")
    logger.info("2. Login to your Zerodha account")
    logger.info("3. Copy the 'request_token' from the redirected URL")
    logger.info("4. Paste it in the terminal when prompted")
    logger.info("="*80)
    
    broker.initialize()
    login_url = broker.get_login_url()
    print(f"\n🔗 Login URL:\n{login_url}\n")
    
    request_token = input("Enter request_token: ").strip()
    
    if broker.set_access_token_from_request(request_token):
        profile = broker.get_profile()
        if profile:
            logger.info(f"✅ Successfully authenticated as {profile['user_name']}")
            return broker
    
    logger.error("❌ Authentication failed")
    return None
