"""
Multi-Symbol Scanner for Best Performance Bot
Scans multiple stocks and identifies high-probability setups
Enhanced with Position Management & Paper Trading Execution
"""

from best_performance_bot import BestPerformanceBot
from datetime import datetime
import config
import logging
import os
import json
from collections import defaultdict
import threading
import yfinance as yf
from email_report import send_daily_report
import pandas as pd
import numpy as np
from market_analysis import get_cached_market_decision

# Import Redis subscriber for tick data
redis_subscriber = None
try:
    from redis_subscriber import get_redis_subscriber
    redis_subscriber = get_redis_subscriber()
    if redis_subscriber:
        logger_temp = logging.getLogger(__name__)
        logger_temp.info("✅ Redis tick subscriber initialized for position monitoring")
except ImportError:
    pass
except Exception as e:
    logger_temp = logging.getLogger(__name__)
    logger_temp.warning(f"⚠️ Redis subscriber initialization failed: {e}")

# Import Kite Connect if not in paper trading mode
kite_broker = None
if not config.PAPER_TRADING:
    try:
        from kite_broker import authenticate_kite
        logger = logging.getLogger(__name__)
        logger.info("🔌 Kite Connect module loaded")
    except ImportError:
        logger = logging.getLogger(__name__)
        logger.error("❌ kite_broker module not found. Install with: pip install kiteconnect")
        logger.warning("⚠️ Falling back to paper trading mode")
        config.PAPER_TRADING = True


def setup_logging():
    """Setup daily logging configuration"""
    # Create logs directory if it doesn't exist
    log_dir = os.path.join(os.path.dirname(__file__), 'logs')
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # Create log filename with today's date
    today = datetime.now().strftime('%d-%m-%Y')
    log_file = os.path.join(log_dir, f'bot_log_{today}.log')
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()  # Also print to console
        ]
    )
    
    # Set UTF-8 encoding for StreamHandler to handle emojis
    for handler in logging.root.handlers:
        if isinstance(handler, logging.StreamHandler) and handler.stream is not None:
            try:
                import sys
                if handler.stream in (sys.stdout, sys.stderr):
                    # Reconfigure stream handler with UTF-8 encoding
                    handler.stream.reconfigure(encoding='utf-8')
            except (AttributeError, OSError):
                # Fallback: If reconfigure is not available or fails, we'll handle it
                pass
    
    return logging.getLogger(__name__)

logger = setup_logging()

# Global position tracking
active_positions = {}  # Track active paper trades
signal_history = {}    # Track when signals were last triggered
executed_signals = set()  # Track executed signals to prevent duplicates
total_pnl = 0.0
trade_count = 0
winning_trades = 0
losing_trades = 0
current_trading_date = None  # Track current trading date
email_sent_today = False  # Track if email report was sent today
last_trade_time = None  # Track when last trade was taken for cooldown

# Positions file for persistence
POSITIONS_FILE = os.path.join(os.path.dirname(__file__), 'positions.json')
TRADES_FILE = os.path.join(os.path.dirname(__file__), 'trades_history.json')

# Date-based log files
def get_trade_log_filename():
    """Get today's trade log filename in Trade_Log_DDMMYY.csv format"""
    today = datetime.now().strftime('%d%m%y')
    return os.path.join(os.path.dirname(__file__), 'logs', f'Trade_Log_{today}.csv')

def get_position_log_filename():
    """Get today's position monitoring log filename in Positions_Log_DDMMYY.csv format"""
    today = datetime.now().strftime('%d%m%y')
    return os.path.join(os.path.dirname(__file__), 'logs', f'Positions_Log_{today}.csv')


def load_positions():
    """Load positions from file"""
    global active_positions, total_pnl, trade_count, winning_trades, losing_trades, current_trading_date
    
    today = datetime.now().date()
    
    if os.path.exists(POSITIONS_FILE):
        try:
            with open(POSITIONS_FILE, 'r') as f:
                data = json.load(f)
                saved_date_str = data.get('trading_date')
                
                # Check if this is a new trading day
                if saved_date_str:
                    saved_date = datetime.fromisoformat(saved_date_str).date()
                    if saved_date != today:
                        # New trading day - reset daily counters
                        logger.info(f"🔄 New trading day detected. Resetting daily counters.")
                        trade_count = 0
                        winning_trades = 0
                        losing_trades = 0
                        total_pnl = 0.0
                        # Keep active positions that need to be carried forward
                        active_positions = data.get('active_positions', {})
                        current_trading_date = today
                    else:
                        # Same day - load all data
                        active_positions = data.get('active_positions', {})
                        total_pnl = data.get('total_pnl', 0.0)
                        trade_count = data.get('trade_count', 0)
                        winning_trades = data.get('winning_trades', 0)
                        losing_trades = data.get('losing_trades', 0)
                        current_trading_date = saved_date
                else:
                    # No date info - assume new day
                    active_positions = data.get('active_positions', {})
                    trade_count = 0
                    winning_trades = 0
                    losing_trades = 0
                    total_pnl = 0.0
                    current_trading_date = today
                    
                logger.info(f"📂 Loaded {len(active_positions)} active positions from file")
                logger.info(f"📊 Today's stats: {trade_count} trades, {winning_trades}W/{losing_trades}L, P&L: ₹{total_pnl:+.2f}")
        except Exception as e:
            logger.error(f"Error loading positions: {e}")
            current_trading_date = today
    else:
        current_trading_date = today


def save_positions():
    """Save positions to file"""
    try:
        data = {
            'active_positions': active_positions,
            'total_pnl': total_pnl,
            'trade_count': trade_count,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'trading_date': datetime.now().date().isoformat(),
            'last_updated': datetime.now().isoformat()
        }
        with open(POSITIONS_FILE, 'w') as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        logger.error(f"Error saving positions: {e}")


def save_trade_history(trade):
    """Save completed trade to history (both JSON and CSV)"""
    try:
        # Save to JSON (backward compatibility)
        trades = []
        if os.path.exists(TRADES_FILE):
            with open(TRADES_FILE, 'r') as f:
                trades = json.load(f)
        
        trades.append(trade)
        
        with open(TRADES_FILE, 'w') as f:
            json.dump(trades, f, indent=2)
        
        # Save to daily CSV log
        save_trade_to_csv(trade)
        
    except Exception as e:
        logger.error(f"Error saving trade history: {e}")


def save_trade_to_csv(trade):
    """Save trade to today's CSV log file"""
    try:
        import csv
        
        trade_log_file = get_trade_log_filename()
        
        # Ensure logs directory exists
        os.makedirs(os.path.dirname(trade_log_file), exist_ok=True)
        
        # Check if file exists to determine if we need to write headers
        file_exists = os.path.exists(trade_log_file)
        
        with open(trade_log_file, 'a', newline='', encoding='utf-8') as f:
            fieldnames = ['entry_time', 'exit_time', 'symbol', 'type', 'entry_price', 
                         'exit_price', 'quantity', 'pnl', 'pnl_percent', 'exit_reason', 
                         'confluence_score']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            
            if not file_exists:
                writer.writeheader()
            
            writer.writerow({
                'entry_time': trade.get('entry_time', ''),
                'exit_time': trade.get('exit_time', ''),
                'symbol': trade.get('symbol', ''),
                'type': trade.get('type', ''),
                'entry_price': f"{trade.get('entry_price', 0):.2f}",
                'exit_price': f"{trade.get('exit_price', 0):.2f}",
                'quantity': trade.get('quantity', 0),
                'pnl': f"{trade.get('pnl', 0):.2f}",
                'pnl_percent': f"{trade.get('pnl_percent', 0):.2f}",
                'exit_reason': trade.get('exit_reason', ''),
                'confluence_score': f"{trade.get('confluence_score', 0):.2f}"
            })
    except Exception as e:
        logger.error(f"Error saving trade to CSV: {e}")


def log_position_monitoring(positions_data):
    """Log position monitoring to today's CSV file"""
    try:
        import csv
        
        if not positions_data:
            return
        
        position_log_file = get_position_log_filename()
        
        # Ensure logs directory exists
        os.makedirs(os.path.dirname(position_log_file), exist_ok=True)
        
        # Check if file exists to determine if we need to write headers
        file_exists = os.path.exists(position_log_file)
        
        with open(position_log_file, 'a', newline='', encoding='utf-8') as f:
            fieldnames = ['timestamp', 'symbol', 'type', 'entry_price', 'current_price', 
                         'stop_loss', 'target', 'quantity', 'pnl', 'pnl_percent', 
                         'trailing_active', 'peak_price']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            
            if not file_exists:
                writer.writeheader()
            
            for pos_data in positions_data:
                writer.writerow(pos_data)
    except Exception as e:
        logger.error(f"Error logging position monitoring to CSV: {e}")


def get_live_price(symbol):
    """
    Fetch live price using Redis (priority), then fallback to yfinance
    
    Priority:
    1. Redis tick data (real-time, low latency)
    2. Live CSV data (recent candle close)
    3. yfinance (fallback)
    """
    
    # Priority 1: Try Redis tick data first (fastest, real-time)
    if redis_subscriber and redis_subscriber.connected:
        try:
            current_price = redis_subscriber.get_current_price(symbol)
            if current_price and current_price > 0:
                logger.debug(f"✅ Redis tick data for {symbol}: ₹{current_price:.2f}")
                return current_price, datetime.now()
            else:
                logger.debug(f"⚠️ Redis returned no price for {symbol}")
        except Exception as e:
            logger.debug(f"❌ Redis tick fetch failed for {symbol}: {e}")
    
    # Priority 2: Try live CSV data (last closed candle)
    if config.USE_LIVE_CSV_DATA and hasattr(config, 'LIVE_DATA_PATH'):
        try:
            # Try 1m timeframe for most recent price
            csv_path = os.path.join(config.LIVE_DATA_PATH, '1m', f"{symbol}.csv")
            if os.path.exists(csv_path):
                df = pd.read_csv(csv_path)
                if len(df) > 0:
                    # Get last row
                    last_row = df.iloc[-1]
                    current_price = last_row['close']
                    timestamp_str = last_row['datetime'] if 'datetime' in df.columns else last_row.get('timestamp', '')
                    
                    if current_price > 0:
                        try:
                            timestamp = pd.to_datetime(timestamp_str).to_pydatetime()
                            if timestamp.tzinfo is not None:
                                timestamp = timestamp.replace(tzinfo=None)
                        except:
                            timestamp = datetime.now()
                        
                        logger.debug(f"📊 Live CSV (1m) for {symbol}: ₹{current_price:.2f} @ {timestamp_str}")
                        return current_price, timestamp
        except Exception as e:
            logger.debug(f"❌ Live CSV fetch failed for {symbol}: {e}")
    
    # Priority 3: Fallback to yfinance
    try:
        # NSE symbols need .NS suffix for yfinance
        ticker_symbol = f"{symbol}.NS"
        ticker = yf.Ticker(ticker_symbol)
        
        # Try to get real-time price from info first (faster)
        try:
            info = ticker.info
            current_price = info.get('currentPrice') or info.get('regularMarketPrice')
            if current_price:
                return current_price, datetime.now()
        except:
            pass
        
        # Fallback: get latest from history (last 1 day, 1 minute interval)
        hist = ticker.history(period='1d', interval='1m')
        if not hist.empty:
            current_price = hist['Close'].iloc[-1]
            timestamp = hist.index[-1].to_pydatetime().replace(tzinfo=None)
            return current_price, timestamp
        
        return None, None
    except Exception as e:
        logger.debug(f"Error fetching live price for {symbol}: {e}")
        return None, None


def execute_paper_trade(signal):
    """Execute a paper trade based on signal"""
    global active_positions, trade_count, last_trade_time
    
    symbol = signal['symbol']
    signal_type = signal['signal']
    
    # Create unique position ID
    position_id = f"{symbol}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # Calculate position size based on risk
    capital_allocated = config.INITIAL_CAPITAL * (config.RISK_PER_TRADE / 100)
    risk_per_share = abs(signal['entry_price'] - signal['stop_loss'])
    quantity = int(capital_allocated / risk_per_share) if risk_per_share > 0 else 0
    
    if quantity <= 0:
        logger.warning(f"⚠️ Cannot calculate quantity for {symbol}. Skipping trade.")
        return None
    
    position = {
        'position_id': position_id,
        'symbol': symbol,
        'type': signal_type,
        'entry_price': signal['entry_price'],
        'entry_time': datetime.now().isoformat(),
        'stop_loss': signal['stop_loss'],
        'initial_stop_loss': signal['stop_loss'],  # Track original stop loss
        'target': signal['target'],
        'quantity': quantity,
        'original_quantity': quantity,  # Track original quantity before partial exits
        'confluence_score': signal['confluence_score'],
        'entry_rsi': signal['rsi'],
        'entry_macd': signal['macd'],
        'trend': signal['trend'],
        'peak_price': signal['entry_price'],  # Track highest/lowest price for trailing
        'trailing_active': False  # Track if trailing stop is activated
    }
    
    active_positions[position_id] = position
    trade_count += 1
    last_trade_time = datetime.now()  # Update last trade time for cooldown
    
    logger.info("")
    logger.info("🎯 " + "="*78)
    logger.info(f"📈 POSITION OPENED - {signal_type} {symbol}")
    logger.info("="*80)
    logger.info(f"Position ID:      {position_id}")
    logger.info(f"Entry Price:      ₹{signal['entry_price']:.2f}")
    logger.info(f"Quantity:         {quantity}")
    logger.info(f"Stop Loss:        ₹{signal['stop_loss']:.2f}")
    logger.info(f"Target:           ₹{signal['target']:.2f}")
    logger.info(f"Investment:       ₹{signal['entry_price'] * quantity:.2f}")
    logger.info(f"Confluence Score: {signal['confluence_score']:.0f}/100")
    logger.info("="*80)
    logger.info("")
    
    save_positions()
    return position_id


def execute_live_trade(signal, broker):
    """
    Execute a live trade through Zerodha Kite Connect
    
    Parameters:
    - signal: Trading signal dictionary
    - broker: KiteBroker instance
    
    Returns:
    - position_id if successful, None otherwise
    """
    global active_positions, trade_count, last_trade_time
    
    symbol = signal['symbol']
    signal_type = signal['signal']
    
    # Calculate position size based on risk
    try:
        # Get available margin
        margins = broker.get_margins()
        if not margins:
            logger.error(f"❌ Cannot fetch margins for {symbol}")
            return None
        
        equity_margin = margins.get('equity', {})
        available_cash = equity_margin.get('available', {}).get('cash', 0)
        
        # Use configured risk percentage of available capital
        capital_allocated = available_cash * (config.RISK_PER_TRADE / 100)
        risk_per_share = abs(signal['entry_price'] - signal['stop_loss'])
        quantity = int(capital_allocated / risk_per_share) if risk_per_share > 0 else 0
        
        if quantity <= 0:
            logger.warning(f"⚠️ Cannot calculate quantity for {symbol}. Skipping trade.")
            return None
        
        # Check if we have enough margin
        required_margin = signal['entry_price'] * quantity
        if required_margin > available_cash:
            logger.warning(f"⚠️ Insufficient margin for {symbol}. Required: ₹{required_margin:.2f}, Available: ₹{available_cash:.2f}")
            return None
        
        # Place market order
        transaction_type = 'BUY' if signal_type == 'BUY' else 'SELL'
        order_id = broker.place_order(
            symbol=symbol,
            transaction_type=transaction_type,
            quantity=quantity,
            order_type='MARKET',
            product='MIS',  # Intraday
            stop_loss=signal['stop_loss'],
            target=signal['target']
        )
        
        if not order_id:
            logger.error(f"❌ Failed to place order for {symbol}")
            return None
        
        # Create position tracking
        position_id = f"{symbol}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        position = {
            'position_id': position_id,
            'symbol': symbol,
            'type': signal_type,
            'entry_price': signal['entry_price'],
            'entry_time': datetime.now().isoformat(),
            'stop_loss': signal['stop_loss'],
            'initial_stop_loss': signal['stop_loss'],
            'target': signal['target'],
            'quantity': quantity,
            'original_quantity': quantity,  # Track original quantity before partial exits
            'confluence_score': signal['confluence_score'],
            'entry_rsi': signal['rsi'],
            'entry_macd': signal['macd'],
            'trend': signal['trend'],
            'peak_price': signal['entry_price'],
            'trailing_active': False,
            'order_id': order_id,  # Track Kite order ID
            'is_live': True  # Flag to indicate this is a live trade
        }
        
        active_positions[position_id] = position
        trade_count += 1
        last_trade_time = datetime.now()  # Update last trade time for cooldown
        
        logger.info("")
        logger.info("🎯 " + "="*78)
        logger.info(f"📈 LIVE POSITION OPENED - {signal_type} {symbol}")
        logger.info("="*80)
        logger.info(f"Position ID:      {position_id}")
        logger.info(f"Order ID:         {order_id}")
        logger.info(f"Entry Price:      ₹{signal['entry_price']:.2f}")
        logger.info(f"Quantity:         {quantity}")
        logger.info(f"Stop Loss:        ₹{signal['stop_loss']:.2f}")
        logger.info(f"Target:           ₹{signal['target']:.2f}")
        logger.info(f"Investment:       ₹{signal['entry_price'] * quantity:.2f}")
        logger.info(f"Confluence Score: {signal['confluence_score']:.0f}/100")
        logger.info("="*80)
        logger.info("")
        
        save_positions()
        return position_id
        
    except Exception as e:
        logger.error(f"❌ Error executing live trade for {symbol}: {e}")
        return None


def monitor_positions(bot, broker=None):
    """
    Monitor active positions for stop loss or target hit
    
    Parameters:
    - bot: BestPerformanceBot instance
    - broker: KiteBroker instance (optional, for live trading)
    """
    global active_positions, total_pnl, winning_trades, losing_trades
    
    if not active_positions:
        return
    
    logger.info("")
    logger.info("📊 " + "="*78)
    logger.info(f"MONITORING {len(active_positions)} ACTIVE POSITIONS")
    logger.info("="*80)
    
    positions_to_close = []
    positions_log_data = []  # Collect data for CSV logging
    
    # Create a copy to avoid "dictionary changed size during iteration" error
    for position_id, position in list(active_positions.items()):
        symbol = position['symbol']
        is_live = position.get('is_live', False)
        
        try:
            # Get current price - prioritize Kite for live trades
            current_price, current_time = None, None
            
            if is_live and broker:
                # Get LTP from Kite for live trades
                ltp_data = broker.get_ltp([symbol])
                if ltp_data and f"NSE:{symbol}" in ltp_data:
                    current_price = ltp_data[f"NSE:{symbol}"]['last_price']
                    current_time = datetime.now()
                    logger.debug(f"Live price from Kite for {symbol}: ₹{current_price:.2f}")
            
            # Fallback to yfinance if Kite fails or paper trading
            if current_price is None:
                current_price, current_time = get_live_price(symbol)
            
            # Fallback to CSV data if both fail
            if current_price is None:
                logger.debug(f"Using CSV data for {symbol} (live price unavailable)")
                signal = bot.get_live_signals(symbol)
                
                if not signal:
                    # Try to get just the latest price
                    df = bot.load_stock_data(symbol)
                    if df is None or len(df) == 0:
                        logger.warning(f"⚠️ No data for {symbol}")
                        continue
                    current_price = df.iloc[-1]['close']
                    current_time = df.iloc[-1]['timestamp']
                else:
                    current_price = signal['entry_price']  # Latest close price
                    current_time = signal['timestamp']
            
            # Calculate current P&L
            if position['type'] == 'BUY':
                pnl = (current_price - position['entry_price']) * position['quantity']
                pnl_percent = ((current_price - position['entry_price']) / position['entry_price']) * 100
                
                # Update peak price for trailing stop
                if current_price > position.get('peak_price', position['entry_price']):
                    position['peak_price'] = current_price
                
                # NEW TRAILING STOP LOGIC
                target_progress = ((current_price - position['entry_price']) / 
                                  (position['target'] - position['entry_price'])) * 100
                
                # STAGE 1: At 50% of target - Close 50% quantity and move SL to entry
                if (config.ENABLE_TRAILING_STOP and 
                    not position.get('partial_50_booked', False) and 
                    target_progress >= getattr(config, 'TRAILING_ACTIVATION_PERCENT_50', 50)):
                    
                    # Book 50% of quantity
                    partial_qty = int(position['quantity'] * 0.5)
                    remaining_qty = position['quantity'] - partial_qty
                    
                    if partial_qty > 0:
                        partial_pnl = (current_price - position['entry_price']) * partial_qty
                        partial_pnl_percent = ((current_price - position['entry_price']) / position['entry_price']) * 100
                        
                        # Update global stats for partial exit
                        total_pnl += partial_pnl
                        if partial_pnl > 0:
                            winning_trades += 1
                        
                        # Save partial exit as a completed trade
                        partial_trade = {
                            'position_id': position_id + '_PARTIAL_50',
                            'symbol': symbol,
                            'type': position['type'],
                            'entry_price': position['entry_price'],
                            'exit_price': current_price,
                            'entry_time': position['entry_time'],
                            'exit_time': current_time.isoformat() if hasattr(current_time, 'isoformat') else str(current_time),
                            'quantity': partial_qty,
                            'pnl': partial_pnl,
                            'pnl_percent': partial_pnl_percent,
                            'exit_reason': 'PARTIAL_50_TARGET',
                            'confluence_score': position['confluence_score']
                        }
                        save_trade_history(partial_trade)
                        
                        position['partial_50_booked'] = True
                        position['partial_exit_price'] = current_price
                        position['partial_qty'] = partial_qty
                        position['partial_pnl'] = partial_pnl  # Store for reference
                        position['quantity'] = remaining_qty  # Update to remaining quantity
                        
                        # Move stop loss to entry price (breakeven)
                        position['stop_loss'] = position['entry_price']
                        logger.info(f"🎯 💰 {symbol} 50% TARGET HIT - PARTIAL EXIT: {partial_qty} qty @ ₹{current_price:.2f} | P&L: ₹{partial_pnl:+.2f}")
                        logger.info(f"🔒 {symbol} Stop Loss moved to ENTRY (₹{position['entry_price']:.2f}) for remaining {remaining_qty} qty")
                        
                        # Save updated positions
                        save_positions()
                
                # STAGE 2: At 80% of target - Book 50% of remaining quantity and move SL to entry + 50%
                if (config.ENABLE_TRAILING_STOP and 
                    not position.get('trailing_80_active', False) and 
                    target_progress >= getattr(config, 'TRAILING_ACTIVATION_PERCENT_80', 80)):
                    
                    # Book 50% of remaining quantity (which is 25% of original)
                    partial_80_qty = int(position['quantity'] * 0.5)
                    remaining_qty_80 = position['quantity'] - partial_80_qty
                    
                    if partial_80_qty > 0:
                        partial_80_pnl = (current_price - position['entry_price']) * partial_80_qty
                        partial_80_pnl_percent = ((current_price - position['entry_price']) / position['entry_price']) * 100
                        
                        # Update global stats for partial exit
                        total_pnl += partial_80_pnl
                        if partial_80_pnl > 0:
                            winning_trades += 1
                        
                        # Save partial exit as a completed trade
                        partial_80_trade = {
                            'position_id': position_id + '_PARTIAL_80',
                            'symbol': symbol,
                            'type': position['type'],
                            'entry_price': position['entry_price'],
                            'exit_price': current_price,
                            'entry_time': position['entry_time'],
                            'exit_time': current_time.isoformat() if hasattr(current_time, 'isoformat') else str(current_time),
                            'quantity': partial_80_qty,
                            'pnl': partial_80_pnl,
                            'pnl_percent': partial_80_pnl_percent,
                            'exit_reason': 'PARTIAL_80_TARGET',
                            'confluence_score': position['confluence_score']
                        }
                        save_trade_history(partial_80_trade)
                        
                        position['trailing_80_active'] = True
                        position['partial_80_exit_price'] = current_price
                        position['partial_80_qty'] = partial_80_qty
                        position['partial_80_pnl'] = partial_80_pnl
                        position['quantity'] = remaining_qty_80  # Update to remaining quantity
                        
                        # Move stop loss to entry + 50% of target distance
                        target_move = position['target'] - position['entry_price']
                        new_stop_loss = position['entry_price'] + (target_move * 0.5)
                        position['stop_loss'] = new_stop_loss
                        logger.info(f"🌟 💰 {symbol} 80% TARGET HIT - PARTIAL EXIT: {partial_80_qty} qty @ ₹{current_price:.2f} | P&L: ₹{partial_80_pnl:+.2f}")
                        logger.info(f"🔒 {symbol} Stop Loss moved to ENTRY + 50% TARGET (₹{new_stop_loss:.2f}) for remaining {remaining_qty_80} qty")
                        
                        # Save updated positions
                        save_positions()
                
                # Check exit conditions
                if current_price >= position['target']:
                    exit_reason = 'TARGET_HIT'
                    exit_price = position['target']
                    positions_to_close.append((position_id, exit_price, exit_reason, current_time))
                elif current_price <= position['stop_loss']:
                    # Check if trailing stop is active (either 50% or 80% stage)
                    if position.get('partial_50_booked', False) or position.get('trailing_80_active', False):
                        exit_reason = 'TRAILING_STOP_HIT'
                    else:
                        exit_reason = 'STOP_LOSS_HIT'
                    exit_price = position['stop_loss']
                    positions_to_close.append((position_id, exit_price, exit_reason, current_time))
            else:  # SELL
                pnl = (position['entry_price'] - current_price) * position['quantity']
                pnl_percent = ((position['entry_price'] - current_price) / position['entry_price']) * 100
                
                # Update peak price (lowest for SELL) for trailing stop
                if current_price < position.get('peak_price', position['entry_price']):
                    position['peak_price'] = current_price
                
                # NEW TRAILING STOP LOGIC
                target_progress = ((position['entry_price'] - current_price) / 
                                  (position['entry_price'] - position['target'])) * 100
                
                # STAGE 1: At 50% of target - Close 50% quantity and move SL to entry
                if (config.ENABLE_TRAILING_STOP and 
                    not position.get('partial_50_booked', False) and 
                    target_progress >= getattr(config, 'TRAILING_ACTIVATION_PERCENT_50', 50)):
                    
                    # Book 50% of quantity
                    partial_qty = int(position['quantity'] * 0.5)
                    remaining_qty = position['quantity'] - partial_qty
                    
                    if partial_qty > 0:
                        partial_pnl = (position['entry_price'] - current_price) * partial_qty
                        partial_pnl_percent = ((position['entry_price'] - current_price) / position['entry_price']) * 100
                        
                        # Update global stats for partial exit
                        total_pnl += partial_pnl
                        if partial_pnl > 0:
                            winning_trades += 1
                        
                        # Save partial exit as a completed trade
                        partial_trade = {
                            'position_id': position_id + '_PARTIAL_50',
                            'symbol': symbol,
                            'type': position['type'],
                            'entry_price': position['entry_price'],
                            'exit_price': current_price,
                            'entry_time': position['entry_time'],
                            'exit_time': current_time.isoformat() if hasattr(current_time, 'isoformat') else str(current_time),
                            'quantity': partial_qty,
                            'pnl': partial_pnl,
                            'pnl_percent': partial_pnl_percent,
                            'exit_reason': 'PARTIAL_50_TARGET',
                            'confluence_score': position['confluence_score']
                        }
                        save_trade_history(partial_trade)
                        
                        position['partial_50_booked'] = True
                        position['partial_exit_price'] = current_price
                        position['partial_qty'] = partial_qty
                        position['partial_pnl'] = partial_pnl  # Store for reference
                        position['quantity'] = remaining_qty  # Update to remaining quantity
                        
                        # Move stop loss to entry price (breakeven)
                        position['stop_loss'] = position['entry_price']
                        logger.info(f"🎯 💰 {symbol} 50% TARGET HIT - PARTIAL EXIT: {partial_qty} qty @ ₹{current_price:.2f} | P&L: ₹{partial_pnl:+.2f}")
                        logger.info(f"🔒 {symbol} Stop Loss moved to ENTRY (₹{position['entry_price']:.2f}) for remaining {remaining_qty} qty")
                        
                        # Save updated positions
                        save_positions()
                
                # STAGE 2: At 80% of target - Book 50% of remaining quantity and move SL to entry - 50%
                if (config.ENABLE_TRAILING_STOP and 
                    not position.get('trailing_80_active', False) and 
                    target_progress >= getattr(config, 'TRAILING_ACTIVATION_PERCENT_80', 80)):
                    
                    # Book 50% of remaining quantity (which is 25% of original)
                    partial_80_qty = int(position['quantity'] * 0.5)
                    remaining_qty_80 = position['quantity'] - partial_80_qty
                    
                    if partial_80_qty > 0:
                        partial_80_pnl = (position['entry_price'] - current_price) * partial_80_qty
                        partial_80_pnl_percent = ((position['entry_price'] - current_price) / position['entry_price']) * 100
                        
                        # Update global stats for partial exit
                        total_pnl += partial_80_pnl
                        if partial_80_pnl > 0:
                            winning_trades += 1
                        
                        # Save partial exit as a completed trade
                        partial_80_trade = {
                            'position_id': position_id + '_PARTIAL_80',
                            'symbol': symbol,
                            'type': position['type'],
                            'entry_price': position['entry_price'],
                            'exit_price': current_price,
                            'entry_time': position['entry_time'],
                            'exit_time': current_time.isoformat() if hasattr(current_time, 'isoformat') else str(current_time),
                            'quantity': partial_80_qty,
                            'pnl': partial_80_pnl,
                            'pnl_percent': partial_80_pnl_percent,
                            'exit_reason': 'PARTIAL_80_TARGET',
                            'confluence_score': position['confluence_score']
                        }
                        save_trade_history(partial_80_trade)
                        
                        position['trailing_80_active'] = True
                        position['partial_80_exit_price'] = current_price
                        position['partial_80_qty'] = partial_80_qty
                        position['partial_80_pnl'] = partial_80_pnl
                        position['quantity'] = remaining_qty_80  # Update to remaining quantity
                        
                        # Move stop loss to entry - 50% of target distance
                        target_move = position['entry_price'] - position['target']
                        new_stop_loss = position['entry_price'] - (target_move * 0.5)
                        position['stop_loss'] = new_stop_loss
                        logger.info(f"🌟 💰 {symbol} 80% TARGET HIT - PARTIAL EXIT: {partial_80_qty} qty @ ₹{current_price:.2f} | P&L: ₹{partial_80_pnl:+.2f}")
                        logger.info(f"🔒 {symbol} Stop Loss moved to ENTRY - 50% TARGET (₹{new_stop_loss:.2f}) for remaining {remaining_qty_80} qty")
                        
                        # Save updated positions
                        save_positions()
                
                # Check exit conditions
                if current_price <= position['target']:
                    exit_reason = 'TARGET_HIT'
                    exit_price = position['target']
                    positions_to_close.append((position_id, exit_price, exit_reason, current_time))
                elif current_price >= position['stop_loss']:
                    # Check if trailing stop is active (either 50% or 80% stage)
                    if position.get('partial_50_booked', False) or position.get('trailing_80_active', False):
                        exit_reason = 'TRAILING_STOP_HIT'
                    else:
                        exit_reason = 'STOP_LOSS_HIT'
                    exit_price = position['stop_loss']
                    positions_to_close.append((position_id, exit_price, exit_reason, current_time))
            
            # Log position status with milestone indicators
            status_icon = "🟢" if pnl > 0 else "🔴" if pnl < 0 else "⚪"
            milestone_status = ""
            if position.get('partial_50_booked', False):
                milestone_status += " 📊50%"
            if position.get('trailing_80_active', False):
                milestone_status += " 🎯80%"
            logger.info(f"{status_icon} {symbol:12} | {position['type']:4} | Entry: ₹{position['entry_price']:.2f} | "
                       f"Current: ₹{current_price:.2f} | SL: ₹{position['stop_loss']:.2f} | Target: ₹{position['target']:.2f} | "
                       f"P&L: ₹{pnl:+.2f} ({pnl_percent:+.2f}%){milestone_status}")
            
            # Collect data for CSV logging
            positions_log_data.append({
                'timestamp': datetime.now().isoformat(),
                'symbol': symbol,
                'type': position['type'],
                'entry_price': position['entry_price'],
                'current_price': current_price,
                'stop_loss': position['stop_loss'],
                'target': position['target'],
                'quantity': position['quantity'],
                'pnl': pnl,
                'pnl_percent': pnl_percent,
                'trailing_active': position.get('trailing_active', False),
                'peak_price': position.get('peak_price', position['entry_price'])
            })
            
        except Exception as e:
            logger.error(f"❌ Error monitoring {symbol}: {str(e)}")
    
    # Save updated positions (with trailing stop changes)
    if active_positions:
        save_positions()
    
    # Log position monitoring to CSV
    if positions_log_data:
        log_position_monitoring(positions_log_data)
    
    logger.info("="*80)
    logger.info("")
    
    # Close positions that hit target or stop loss
    for position_id, exit_price, exit_reason, exit_time in positions_to_close:
        close_position(position_id, exit_price, exit_reason, exit_time)


def close_position(position_id, exit_price, exit_reason, exit_time):
    """Close a position and record the trade"""
    global active_positions, total_pnl, winning_trades, losing_trades
    
    position = active_positions[position_id]
    
    # Calculate final P&L for remaining quantity only
    # (partial profit was already booked and saved separately)
    if position['type'] == 'BUY':
        pnl = (exit_price - position['entry_price']) * position['quantity']
    else:
        pnl = (position['entry_price'] - exit_price) * position['quantity']
    
    # Use current quantity for percentage calculation (not original)
    pnl_percent = (pnl / (position['entry_price'] * position['quantity'])) * 100
    
    # Update global stats
    total_pnl += pnl
    if pnl > 0:
        winning_trades += 1
    else:
        losing_trades += 1
    
    # Log trade closure
    partial_info = ""
    if position.get('partial_50_booked', False):
        partial_info = f" (50% already booked @ ₹{position['partial_exit_price']:.2f})"
    
    logger.info("")
    logger.info("🏁 " + "="*78)
    logger.info(f"{'✅ POSITION CLOSED - PROFIT' if pnl > 0 else '❌ POSITION CLOSED - LOSS'}")
    logger.info("="*80)
    logger.info(f"Symbol:           {position['symbol']}{partial_info}")
    logger.info(f"Type:             {position['type']}")
    logger.info(f"Entry Price:      ₹{position['entry_price']:.2f}")
    logger.info(f"Exit Price:       ₹{exit_price:.2f}")
    logger.info(f"Quantity:         {position['quantity']}")
    logger.info(f"Exit Reason:      {exit_reason}")
    logger.info(f"P&L:              ₹{pnl:+.2f} ({pnl_percent:+.2f}%)")
    logger.info(f"Cumulative P&L:   ₹{total_pnl:+.2f}")
    logger.info(f"Win Rate:         {(winning_trades/(winning_trades+losing_trades)*100):.1f}% ({winning_trades}W/{losing_trades}L)")
    logger.info("="*80)
    logger.info("")
    
    # Save trade to history (remaining quantity only)
    trade = {
        'position_id': position_id,
        'symbol': position['symbol'],
        'type': position['type'],
        'entry_price': position['entry_price'],
        'exit_price': exit_price,
        'entry_time': position['entry_time'],
        'exit_time': exit_time.isoformat() if hasattr(exit_time, 'isoformat') else str(exit_time),
        'quantity': position['quantity'],
        'pnl': pnl,
        'pnl_percent': pnl_percent,
        'exit_reason': exit_reason,
        'confluence_score': position['confluence_score']
    }
    save_trade_history(trade)
    
    # Remove from active positions
    del active_positions[position_id]
    save_positions()


def close_all_positions_eod(bot):
    """Close all positions at end of day"""
    global active_positions
    
    if not active_positions:
        return
    
    logger.info("")
    logger.info("🕐 END OF DAY - CLOSING ALL POSITIONS")
    logger.info("="*80)
    
    for position_id, position in list(active_positions.items()):
        try:
            # Get current price
            df = bot.load_stock_data(position['symbol'])
            if df is not None and len(df) > 0:
                current_price = df.iloc[-1]['close']
                current_time = df.iloc[-1]['timestamp']
                close_position(position_id, current_price, 'EOD_SQUARE_OFF', current_time)
        except Exception as e:
            logger.error(f"Error closing position {position_id}: {e}")
    
    logger.info("="*80)


def should_execute_signal(signal):
    """Check if we should execute this signal (avoid duplicates)"""
    global signal_history, executed_signals, last_trade_time
    
    symbol = signal['symbol']
    signal_key = f"{symbol}_{signal['signal']}"
    current_time_now = datetime.now()
    
    # ========== MARKET TREND FILTER - DECISION MATRIX ==========
    if getattr(config, 'ENABLE_MARKET_TREND_FILTER', True):
        market_decision = get_cached_market_decision()
        
        decision = market_decision.get('decision', 'NEUTRAL')
        
        # If market says NO_TRADE or SIT_OUT, block all trades
        if decision in ['NO_TRADE', 'SIT_OUT']:
            logger.warning(f"🚫 Market Decision: {decision} - Blocking {signal['signal']} signal for {symbol}")
            logger.warning(f"   Reason: {market_decision.get('message', 'N/A')}")
            return False
        
        # If market says BUY, only allow BUY signals
        if decision == 'BUY' and signal['signal'] != 'BUY':
            logger.warning(f"🚫 Market Decision: BUY Day - Blocking {signal['signal']} signal for {symbol}")
            logger.warning(f"   Only BUY signals allowed today")
            return False
        
        # If market says SELL, only allow SELL signals
        if decision == 'SELL' and signal['signal'] != 'SELL':
            logger.warning(f"🚫 Market Decision: SELL Day - Blocking {signal['signal']} signal for {symbol}")
            logger.warning(f"   Only SELL signals allowed today")
            return False
        
        # If passed, log approval
        if decision in ['BUY', 'SELL']:
            logger.info(f"✅ Market Decision: {decision} Day - Allowing {signal['signal']} signal for {symbol}")
    # ========== END MARKET TREND FILTER ==========
    
    # Check trade cooldown - wait 360 seconds after last trade
    if last_trade_time is not None:
        trade_cooldown = getattr(config, 'TRADE_COOLDOWN_SECONDS', 360)
        seconds_since_last_trade = (current_time_now - last_trade_time).total_seconds()
        if seconds_since_last_trade < trade_cooldown:
            remaining = int(trade_cooldown - seconds_since_last_trade)
            logger.info(f"⏳ Trade cooldown active. Wait {remaining}s before next trade.")
            return False
    
    # Check if we already have a position in this symbol
    for position in list(active_positions.values()):
        if position['symbol'] == symbol:
            return False  # Already have position in this symbol
    
    # Check if signal was executed in last 5 minutes (prevent duplicates)
    if signal_key in signal_history:
        last_time = signal_history[signal_key]
        if (current_time_now - last_time).seconds < 300:  # 5 minutes cooldown
            return False
    
    # Debug logging for signal filtering
    if getattr(config, 'DEBUG_SIGNAL_FILTERING', False):
        logger.info(f"🔍 Checking signal for {symbol}: {signal['signal']} | Score: {signal['confluence_score']:.0f}")
    
    # Check data freshness - signal timestamp should be recent
    try:
        signal_time = signal['timestamp']
        
        # Convert to datetime object if needed
        if hasattr(signal_time, 'to_pydatetime'):
            signal_time = signal_time.to_pydatetime()
        elif isinstance(signal_time, str):
            try:
                from dateutil import parser
                signal_time = parser.parse(signal_time)
            except:
                import pandas as pd
                signal_time = pd.to_datetime(signal_time, utc=False)
                if hasattr(signal_time, 'tz_localize'):
                    signal_time = signal_time.tz_localize(None)
                if hasattr(signal_time, 'to_pydatetime'):
                    signal_time = signal_time.to_pydatetime()
        
        # Convert to naive datetime - strip all timezone info
        if signal_time is not None:
            # If it's a pandas Timestamp
            if hasattr(signal_time, 'tz_localize'):
                if signal_time.tzinfo is not None:
                    signal_time = signal_time.tz_localize(None)
                signal_time = signal_time.to_pydatetime()
            # If it's a regular datetime with tzinfo
            elif hasattr(signal_time, 'tzinfo') and signal_time.tzinfo is not None:
                signal_time = signal_time.replace(tzinfo=None)
        
        # Current time is always naive from datetime.now()
        current_time_naive = current_time_now
        if hasattr(current_time_naive, 'tzinfo') and current_time_naive.tzinfo is not None:
            current_time_naive = current_time_naive.replace(tzinfo=None)
        
        # Only execute if signal is from configured data age limit
        time_diff = (current_time_naive - signal_time).total_seconds()
        max_age_seconds = config.MAX_DATA_AGE_MINUTES * 60
        if time_diff > max_age_seconds:
            logger.warning(f"⚠️ REJECTED: Stale data for {symbol}: {time_diff/60:.1f} minutes old (limit: {config.MAX_DATA_AGE_MINUTES} min)")
            return False
        if time_diff < 0:  # Future timestamp (clock sync issue)
            logger.warning(f"⚠️ REJECTED: Future timestamp for {symbol}: {abs(time_diff)/60:.1f} minutes ahead")
            return False
        
        if getattr(config, 'DEBUG_SIGNAL_FILTERING', False):
            logger.info(f"✅ Data freshness OK: {time_diff/60:.1f} minutes old")
    except Exception as e:
        # Don't reject signal just because of timestamp validation failure
        logger.debug(f"Timestamp validation skipped for {symbol}: {e}")
        pass
    
    # Max positions limit
    if len(active_positions) >= config.MAX_CONCURRENT_POSITIONS:
        logger.info(f"⚠️ REJECTED: Max concurrent positions ({config.MAX_CONCURRENT_POSITIONS}) reached. Skipping {symbol} signal.")
        return False
    
    # Max trades per day limit
    if trade_count >= config.MAX_TRADES_PER_DAY:
        logger.warning(f"⚠️ REJECTED: Max trades per day ({config.MAX_TRADES_PER_DAY}) reached. No more trades today.")
        return False
    
    if getattr(config, 'DEBUG_SIGNAL_FILTERING', False):
        logger.info(f"✅ ALL CHECKS PASSED - Signal approved for execution")
    
    return True


def scan_all_symbols():
    """Scan all configured symbols for trading opportunities"""
    global signal_history
    
    # Get today's date for data path
    today = datetime.now().strftime('%d%m%Y')
    
    # Use live data path if enabled, otherwise use date-based path
    if config.USE_LIVE_CSV_DATA and hasattr(config, 'LIVE_DATA_PATH'):
        data_path = config.LIVE_DATA_PATH
        data_source = "Live CSV Data (Redis Stream)"
    else:
        data_path = f"{config.DATA_BASE_PATH}\\{today}"
        data_source = "Historical Data"
    
    logger.info("="*80)
    logger.info("BEST PERFORMANCE BOT - MULTI-SYMBOL SCANNER")
    logger.info(f"Date: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}")
    logger.info(f"Data Path: {data_path}")
    logger.info(f"Data Source: {data_source}")
    logger.info("="*80)
    
    # Get market trend decision (cached, refreshes every 15 minutes)
    if getattr(config, 'ENABLE_MARKET_TREND_FILTER', True):
        market_decision = get_cached_market_decision()
        logger.info("")
        logger.info("🎯 TODAY'S MARKET DECISION: " + market_decision.get('decision', 'UNKNOWN'))
        logger.info(f"📝 {market_decision.get('message', 'N/A')}")
        
        if market_decision.get('decision') == 'BUY':
            logger.info("✅ Taking ONLY BUY signals today")
        elif market_decision.get('decision') == 'SELL':
            logger.info("✅ Taking ONLY SELL signals today")
        elif market_decision.get('decision') in ['NO_TRADE', 'SIT_OUT']:
            logger.info("🚫 NO TRADES today - Capital protection mode")
        
        logger.info("="*80)
        logger.info("")
    
    # Initialize bot
    bot = BestPerformanceBot(
        data_path=data_path,
        risk_reward_ratio=config.RISK_REWARD_RATIO,
        risk_per_trade=config.RISK_PER_TRADE
    )
    
    # Store all signals
    all_signals = []
    
    # Position monitoring is now handled by background thread
    # Scan each symbol
    logger.info(f"Scanning {len(config.SYMBOLS)} symbols...")
    logger.info(f"📍 Current Time: {datetime.now().strftime('%H:%M:%S')}")
    logger.info(f"⏰ Trading Hours: {config.TRADING_START_TIME} - {config.TRADING_END_TIME}")
    logger.info(f"🔧 ADX Min: {getattr(config, 'ADX_MINIMUM_FOR_SIGNALS', 20)} | Confluence Min: {config.MIN_CONFLUENCE_SCORE}")
    if getattr(config, 'DEBUG_SIGNAL_GENERATION', False) or getattr(config, 'DEBUG_SIGNAL_FILTERING', False):
        logger.info(f"🐛 DEBUG MODE ENABLED")
    logger.info("─"*80)
    
    new_signals_executed = 0
    
    for symbol in config.SYMBOLS:
        try:
            # Use MTF validation if enabled, otherwise use regular signals
            if getattr(config, 'ENABLE_MTF_VALIDATION', True):
                signal = bot.get_live_signals_with_mtf(symbol)
            else:
                signal = bot.get_live_signals(symbol)
            
            # Debug: Log why no signal was found
            if not signal and getattr(config, 'DEBUG_SIGNAL_GENERATION', False):
                logger.debug(f"❌ {symbol}: No signal generated (check ADX, RSI, MACD conditions)")
            
            if signal:
                all_signals.append(signal)
                
                # Attempt to execute the signal
                try:
                    if should_execute_signal(signal):
                        if config.PAPER_TRADING:
                            position_id = execute_paper_trade(signal)
                        else:
                            position_id = execute_live_trade(signal, kite_broker)
                        
                        if position_id:
                            new_signals_executed += 1
                            signal_history[f"{symbol}_{signal['signal']}"] = datetime.now()
                except Exception as exec_error:
                    logger.debug(f"Signal execution check failed for {symbol}: {exec_error}")
                    # Continue to display signal even if execution check fails
                    pass
                
                # Log signal details
                logger.info("─"*80)
                logger.info(f"📊 {signal['symbol']} - {signal['signal']} SIGNAL")
                logger.info("─"*80)
                
                # Determine quality level
                quality = "EXCELLENT" if signal['confluence_score'] >= 85 else "GOOD" if signal['confluence_score'] >= 75 else "MODERATE"
                logger.info(f"Confluence Score: {signal['confluence_score']:.0f}/100 - {quality}")
                
                logger.info(f"Entry Price:      ₹{signal['entry_price']:.2f}")
                logger.info(f"Stop Loss:        ₹{signal['stop_loss']:.2f}")
                logger.info(f"Target:           ₹{signal['target']:.2f}")
                
                # Calculate risk and reward
                if signal['signal'] == 'BUY':
                    risk = signal['entry_price'] - signal['stop_loss']
                    reward = signal['target'] - signal['entry_price']
                else:
                    risk = signal['stop_loss'] - signal['entry_price']
                    reward = signal['entry_price'] - signal['target']
                
                rr_ratio = reward / risk if risk > 0 else 0
                
                logger.info(f"Risk:             ₹{risk:.2f}")
                logger.info(f"Reward:           ₹{reward:.2f}")
                logger.info(f"R:R Ratio:        1:{rr_ratio:.2f}")
                logger.info("Technical Details:")
                logger.info(f"  RSI:            {signal['rsi']:.2f}")
                logger.info(f"  MACD:           {signal['macd']:.4f}")
                logger.info(f"  Trend:          {signal['trend']}")
                logger.info(f"  Time:           {signal['timestamp']}")
                
                # Display MTF validation details if available
                if signal.get('mtf_validated') is not None:
                    mtf_details = signal.get('mtf_details', {})
                    aligned = mtf_details.get('aligned_count', 0)
                    total = mtf_details.get('total_count', 0)
                    if total > 0:
                        mtf_status = "✅ CONFIRMED" if signal.get('mtf_validated') else "❌ REJECTED"
                        logger.info(f"  MTF Status:     {mtf_status} ({aligned}/{total} timeframes)")
                        
                        # Show details for each timeframe
                        for tf, details in mtf_details.get('details', {}).items():
                            align_icon = "✓" if details.get('aligned') else "✗"
                            score = details.get('alignment_score', 0)
                            logger.info(f"    {tf:5} {align_icon}  Score: {score}/4 | RSI: {details.get('rsi', 0):.1f} | ADX: {details.get('adx', 0):.1f}")
                
                logger.info("─"*80)
            
        except Exception as e:
            logger.error(f"❌ Error scanning {symbol}: {str(e)}")
    
    # Summary
    logger.info("="*80)
    logger.info("SCAN SUMMARY")
    logger.info("="*80)
    logger.info(f"Total Symbols Scanned: {len(config.SYMBOLS)}")
    logger.info(f"Signals Found:         {len(all_signals)}")
    
    logger.info(f"New Trades Executed:   {new_signals_executed}")
    logger.info(f"Active Positions:      {len(active_positions)}")
    logger.info(f"Total Trades Today:    {trade_count}")
    logger.info(f"Cumulative P&L:        ₹{total_pnl:+.2f}")
    if trade_count > 0:
        win_rate = (winning_trades / (winning_trades + losing_trades)) * 100 if (winning_trades + losing_trades) > 0 else 0
        logger.info(f"Win Rate:              {win_rate:.1f}% ({winning_trades}W/{losing_trades}L)")
    
    if all_signals:
        buy_signals = [s for s in all_signals if s['signal'] == 'BUY']
        sell_signals = [s for s in all_signals if s['signal'] == 'SELL']
        
        logger.info(f"BUY Signals Found:     {len(buy_signals)}")
        logger.info(f"SELL Signals Found:    {len(sell_signals)}")
        
        # Top signals by confluence score
        all_signals.sort(key=lambda x: x['confluence_score'], reverse=True)
        
        logger.info("🎯 TOP 5 SETUPS BY CONFLUENCE SCORE:")
        logger.info("─"*80)
        for i, signal in enumerate(all_signals[:5], 1):
            logger.info(f"{i}. {signal['symbol']:12} | {signal['signal']:4} | "
                  f"Score: {signal['confluence_score']:.0f}/100 | "
                  f"Entry: ₹{signal['entry_price']:.2f}")
    else:
        logger.info("⏳ No trading signals found. Waiting for better setups...")
    
    logger.info("="*80)
    
    return all_signals


def run_backtest_all_symbols():
    """Run backtest on all symbols"""
    
    today = datetime.now().strftime('%d%m%Y')
    
    # Use live data path if enabled
    if config.USE_LIVE_CSV_DATA and hasattr(config, 'LIVE_DATA_PATH'):
        data_path = config.LIVE_DATA_PATH
    else:
        data_path = f"{config.DATA_BASE_PATH}\\{today}"
    
    logger.info("="*80)
    logger.info("BACKTESTING ALL SYMBOLS")
    logger.info("="*80)
    
    bot = BestPerformanceBot(
        data_path=data_path,
        risk_reward_ratio=config.RISK_REWARD_RATIO,
        risk_per_trade=config.RISK_PER_TRADE
    )
    
    results_summary = []
    
    for symbol in config.SYMBOLS:
        try:
            results = bot.run(symbol, initial_capital=config.INITIAL_CAPITAL)
            
            if results:
                results_summary.append({
                    'symbol': symbol,
                    'total_trades': results['metrics']['total_trades'],
                    'win_rate': results['metrics']['win_rate'],
                    'total_pnl': results['metrics']['total_pnl'],
                    'roi': results['metrics']['roi'],
                    'profit_factor': results['metrics']['profit_factor']
                })
        except Exception as e:
            logger.error(f"Error backtesting {symbol}: {str(e)}")
    
    # Overall summary
    if results_summary:
        logger.info("="*80)
        logger.info("OVERALL BACKTEST SUMMARY")
        logger.info("="*80)
        
        total_trades = sum(r['total_trades'] for r in results_summary)
        avg_win_rate = sum(r['win_rate'] for r in results_summary) / len(results_summary)
        total_pnl = sum(r['total_pnl'] for r in results_summary)
        avg_roi = sum(r['roi'] for r in results_summary) / len(results_summary)
        
        logger.info(f"Total Symbols Tested:  {len(results_summary)}")
        logger.info(f"Total Trades:          {total_trades}")
        logger.info(f"Average Win Rate:      {avg_win_rate:.2f}%")
        logger.info(f"Total P&L:             ₹{total_pnl:,.2f}")
        logger.info(f"Average ROI:           {avg_roi:.2f}%")
        
        # Top performers
        results_summary.sort(key=lambda x: x['roi'], reverse=True)
        
        logger.info("🏆 TOP 5 PERFORMERS BY ROI:")
        logger.info("─"*80)
        for i, result in enumerate(results_summary[:5], 1):
            logger.info(f"{i}. {result['symbol']:12} | "
                  f"ROI: {result['roi']:6.2f}% | "
                  f"Win Rate: {result['win_rate']:5.2f}% | "
                  f"Trades: {result['total_trades']:3}")
        
        logger.info("="*80)



def get_next_scan_time():
    """Calculate the next scheduled scan time (every 5 minutes at :35:30, :40:30, :45:30, etc.)"""
    now = datetime.now()
    current_minute = now.minute
    current_second = now.second
    
    # Scan times are at minutes ending in 5 or 0 (e.g., 35, 40, 45, 50, 55, 00, 05, etc.) at 30 seconds
    # Calculate next scan minute
    if current_minute % 5 == 0:
        # We're at a 5-minute mark
        if current_second < 30:
            # Next scan is at current_minute:30
            next_scan = now.replace(second=30, microsecond=0)
        else:
            # Next scan is 5 minutes later at :30
            next_scan = now.replace(second=30, microsecond=0) + pd.Timedelta(minutes=5)
    else:
        # Round up to next 5-minute mark
        next_minute = ((current_minute // 5) + 1) * 5
        if next_minute >= 60:
            next_scan = (now + pd.Timedelta(hours=1)).replace(minute=0, second=30, microsecond=0)
        else:
            next_scan = now.replace(minute=next_minute, second=30, microsecond=0)
    
    return next_scan


def wait_for_next_scan():
    """Wait until the next scheduled scan time"""
    next_scan = get_next_scan_time()
    now = datetime.now()
    wait_seconds = (next_scan - now).total_seconds()
    
    if wait_seconds > 0:
        logger.info(f"⏰ Next scan at {next_scan.strftime('%H:%M:%S')} (in {int(wait_seconds)}s)")
        time.sleep(wait_seconds)


import time

# Global flag for position monitoring thread
position_monitoring_active = True
position_monitor_thread = None

def is_trading_hours():
    """Check if we're in trading hours for TAKING NEW TRADES"""
    now = datetime.now().time()
    start = datetime.strptime(config.TRADING_START_TIME, "%H:%M").time()
    end = datetime.strptime(config.TRADING_END_TIME, "%H:%M").time()
    return start <= now <= end

def is_square_off_time():
    """Check if it's time to square off all positions"""
    now = datetime.now().time()
    square_off = datetime.strptime(config.SQUARE_OFF_TIME, "%H:%M").time()
    return now >= square_off

def is_email_report_time():
    """Check if it's time to send the daily email report"""
    now = datetime.now().time()
    report_time = datetime.strptime(config.EMAIL_REPORT_TIME, "%H:%M").time()
    # Check if current time is within 1 minute of report time
    return abs((datetime.combine(datetime.today(), now) - 
                datetime.combine(datetime.today(), report_time)).total_seconds()) < 60

def is_market_open():
    """Check if market is open (between market start and square-off time)"""
    now = datetime.now().time()
    start = datetime.strptime(config.TRADING_START_TIME, "%H:%M").time()
    square_off = datetime.strptime(config.SQUARE_OFF_TIME, "%H:%M").time()
    return start <= now <= square_off

def continuous_position_monitor():
    """Background thread to monitor positions every 10 seconds"""
    global position_monitoring_active
    
    logger.info("🔄 Position monitoring thread started (10-second intervals)")
    
    # Initialize bot for position monitoring
    current_time = datetime.now()
    today = current_time.strftime('%d%m%Y')
    
    # Use live data path if enabled
    if config.USE_LIVE_CSV_DATA and hasattr(config, 'LIVE_DATA_PATH'):
        data_path = config.LIVE_DATA_PATH
    else:
        data_path = f"{config.DATA_BASE_PATH}\\{today}"
    
    bot = BestPerformanceBot(
        data_path=data_path,
        risk_reward_ratio=config.RISK_REWARD_RATIO,
        risk_per_trade=config.RISK_PER_TRADE
    )
    
    while position_monitoring_active:
        try:
            # Monitor positions while market is open (until square-off time)
            if active_positions and is_market_open():
                # Update bot data path if date changed
                current_time = datetime.now()
                new_today = current_time.strftime('%d%m%Y')
                if new_today != today:
                    today = new_today
                    # Use live data path if enabled
                    if config.USE_LIVE_CSV_DATA and hasattr(config, 'LIVE_DATA_PATH'):
                        data_path = config.LIVE_DATA_PATH
                    else:
                        data_path = f"{config.DATA_BASE_PATH}\\{today}"
                    bot = BestPerformanceBot(
                        data_path=data_path,
                        risk_reward_ratio=config.RISK_REWARD_RATIO,
                        risk_per_trade=config.RISK_PER_TRADE
                    )
                
                monitor_positions(bot, kite_broker)
            
            time.sleep(10)  # Monitor every 10 seconds
        except Exception as e:
            logger.error(f"Error in position monitoring thread: {str(e)}")
            time.sleep(10)  # Continue monitoring even after error
    
    logger.info("🛑 Position monitoring thread stopped")

if __name__ == "__main__":
    # Initialize broker if live trading
    if not config.PAPER_TRADING:
        logger.info("="*80)
        logger.info("🔴 LIVE TRADING MODE - ZERODHA KITE CONNECT")
        logger.info("="*80)
        
        # Authenticate with Kite
        kite_broker = authenticate_kite()
        
        if not kite_broker or not kite_broker.is_authenticated():
            logger.error("❌ Failed to authenticate with Kite Connect")
            logger.info("⚠️ Falling back to PAPER TRADING mode")
            config.PAPER_TRADING = True
            kite_broker = None
        else:
            # Display account info
            margins = kite_broker.get_margins()
            if margins:
                equity = margins.get('equity', {})
                available = equity.get('available', {}).get('cash', 0)
                logger.info(f"💰 Available Margin: ₹{available:,.2f}")
    
    if config.PAPER_TRADING:
        logger.info("="*80)
        logger.info("🤖 BEST PERFORMANCE BOT - PAPER TRADING MODE")
        logger.info("="*80)
    
    logger.info("Continuous scanning started. Press Ctrl+C to stop.")
    logger.info(f"Scan Interval: Every 5 minutes at :35:30, :40:30, :45:30, :50:30, :55:30, :00:30, etc.")
    logger.info(f"New Trades: {config.TRADING_START_TIME} - {config.TRADING_END_TIME}")
    logger.info(f"Square-Off Time: {config.SQUARE_OFF_TIME}")
    logger.info(f"Max Concurrent Positions: {config.MAX_CONCURRENT_POSITIONS}")
    logger.info(f"Risk Per Trade: {config.RISK_PER_TRADE}%")
    logger.info("="*80)
    
    # Load existing positions from previous session
    load_positions()
    
    # Subscribe to Redis for tick data (position monitoring)
    if redis_subscriber and redis_subscriber.connected:
        logger.info("📡 Subscribing to Redis channels for tick data...")
        subscribed_count = 0
        for symbol in config.SYMBOLS:
            if redis_subscriber.subscribe_to_symbol(symbol):
                subscribed_count += 1
        logger.info(f"✅ Subscribed to {subscribed_count}/{len(config.SYMBOLS)} symbols on Redis")
        logger.info("📊 Redis tick data will be used for position monitoring")
    else:
        logger.info("📊 Redis not available - using CSV/yfinance for price data")
    
    # Start position monitoring thread
    position_monitor_thread = threading.Thread(target=continuous_position_monitor, daemon=True)
    position_monitor_thread.start()
    
    try:
        last_eod_check = None
        positions_squared_off = False
        
        while True:
            current_time = datetime.now()
            
            # Check if it's time to send email report
            if is_email_report_time() and not email_sent_today:
                logger.info("📧 Email report time reached. Sending daily report...")
                
                # Prepare summary statistics
                summary_stats = {
                    'total_trades': trade_count,
                    'winning_trades': winning_trades,
                    'losing_trades': losing_trades,
                    'win_rate': (winning_trades / (winning_trades + losing_trades)) * 100 if (winning_trades + losing_trades) > 0 else 0,
                    'total_pnl': total_pnl,
                    'active_positions': len(active_positions)
                }
                
                # Get trade log file path
                trade_log_file = get_trade_log_filename()
                position_log_file = get_position_log_filename()
                
                # Send email report
                send_daily_report(
                    trade_log_file=trade_log_file,
                    positions_log_file=position_log_file,
                    summary_stats=summary_stats
                )
                
                email_sent_today = True
            
            # Check if it's time to square off positions
            if is_square_off_time() and active_positions and not positions_squared_off:
                logger.info("⏰ Square-off time reached. Closing all positions...")
                today = current_time.strftime('%d%m%Y')
                # Use live data path if enabled
                if config.USE_LIVE_CSV_DATA and hasattr(config, 'LIVE_DATA_PATH'):
                    data_path = config.LIVE_DATA_PATH
                else:
                    data_path = f"{config.DATA_BASE_PATH}\\{today}"
                bot = BestPerformanceBot(
                    data_path=data_path,
                    risk_reward_ratio=config.RISK_REWARD_RATIO,
                    risk_per_trade=config.RISK_PER_TRADE
                )
                close_all_positions_eod(bot)
                positions_squared_off = True
                
                # Log daily summary
                logger.info("")
                logger.info("📊 " + "="*78)
                logger.info("DAILY TRADING SUMMARY")
                logger.info("="*80)
                logger.info(f"Total Trades:     {trade_count}")
                logger.info(f"Winning Trades:   {winning_trades}")
                logger.info(f"Losing Trades:    {losing_trades}")
                if trade_count > 0:
                    win_rate = (winning_trades / (winning_trades + losing_trades)) * 100 if (winning_trades + losing_trades) > 0 else 0
                    logger.info(f"Win Rate:         {win_rate:.1f}%")
                logger.info(f"Total P&L:        ₹{total_pnl:+.2f}")
                logger.info("="*80)
                logger.info("")
            
            # Reset flags for new trading day
            if last_eod_check != current_time.date():
                positions_squared_off = False
                email_sent_today = False
                last_eod_check = current_time.date()
            
            # Scan for new trades only during trading hours
            if is_trading_hours():
                scan_all_symbols()
                wait_for_next_scan()  # Wait until next 5-minute interval
            elif is_market_open():
                # After trading hours but before square-off: just monitor positions
                logger.info(f"No new trades after {config.TRADING_END_TIME}. Monitoring positions until {config.SQUARE_OFF_TIME}...")
                time.sleep(60)
            else:
                # Market closed
                logger.info("Market closed. Waiting 60 seconds...")
                time.sleep(60)
                
    except KeyboardInterrupt:
        logger.info("")
        logger.info("="*80)
        logger.info("Bot stopped by user.")
        
        # Stop position monitoring thread
        position_monitoring_active = False
        if position_monitor_thread and position_monitor_thread.is_alive():
            position_monitor_thread.join(timeout=2)
        
        # Close Redis connection
        if redis_subscriber:
            redis_subscriber.close()
        
        # Final summary before exit
        if trade_count > 0 or active_positions:
            logger.info("")
            logger.info("📊 SESSION SUMMARY")
            logger.info("="*80)
            logger.info(f"Total Trades:     {trade_count}")
            logger.info(f"Active Positions: {len(active_positions)}")
            logger.info(f"Winning Trades:   {winning_trades}")
            logger.info(f"Losing Trades:    {losing_trades}")
            if (winning_trades + losing_trades) > 0:
                win_rate = (winning_trades / (winning_trades + losing_trades)) * 100
                logger.info(f"Win Rate:         {win_rate:.1f}%")
            logger.info(f"Total P&L:        ₹{total_pnl:+.2f}")
            logger.info("="*80)
        
        logger.info("Exiting gracefully...")
        logger.info("="*80)
        
    except Exception as e:
        logger.error(f"Critical error: {str(e)}", exc_info=True)
        save_positions()  # Save positions before crash
