"""
Configuration file for Best Performance Bot
Adjust these parameters based on your trading preferences
"""

# Data Configuration
DATA_BASE_PATH = r"C:\Users\prash\Copilot Bots\Data"

# Live Data Configuration (Redis Stream)
LIVE_DATA_PATH = r"C:\Users\prash\Copilot Bots\Data\zerodha_live"  # Path to CSV files from Redis stream
USE_LIVE_CSV_DATA = True  # Use live CSV data from Redis stream for analysis

# Redis Configuration for Position Monitoring (Tick Data)
REDIS_HOST = 'localhost'
REDIS_PORT = 6379
REDIS_DB = 0
REDIS_PASSWORD = None  # Set to 'mySecretPassword123' if your Redis requires password
USE_REDIS_TICK_DATA = True  # Use Redis for real-time position monitoring

# Capital Management
INITIAL_CAPITAL = 100000  # Starting capital
RISK_PER_TRADE = 1.0      # Risk percentage per trade (1% recommended)

# Position Management
MAX_CONCURRENT_POSITIONS = 10  # Maximum number of simultaneous positions
MAX_TRADES_PER_DAY = 50       # Maximum trades allowed in a single day (focus on quality)
SIGNAL_COOLDOWN_MINUTES = 10  # Minutes before same signal can trigger again (avoid overtrading)
TRADE_COOLDOWN_SECONDS = 1   # Seconds to wait after taking a new trade before taking the next one (5 minutes)
MAX_DATA_AGE_MINUTES = 20     # Maximum age of data before considered stale

# Trading Mode
PAPER_TRADING = True      # True for paper trading, False for live (requires broker API)

# Primary Scanning Timeframe Configuration
PRIMARY_SCANNING_TIMEFRAME = '5m'  # Change to '15m' for more stable signals (less whipsaws)
                                    # Options: '5m' (more trades, higher risk), '15m' (stable, recommended)

# Data Source Priority
# 1. Live CSV data from Redis stream (for analysis and signals)
# 2. Redis tick data (for position monitoring only)
# 3. Fallback to yfinance (if live data unavailable)
DATA_SOURCE_PRIORITY = ['live_csv', 'redis_tick', 'yfinance']

# Zerodha Kite Connect Configuration
# Get your API credentials from: https://developers.kite.trade/
KITE_API_KEY = ""         # Your Kite Connect API key
KITE_API_SECRET = ""      # Your Kite Connect API secret
KITE_USER_ID = ""         # Your Zerodha client ID (optional)

# Risk-Reward Configuration
RISK_REWARD_RATIO = 2.0   # Minimum 1:2 risk-reward ratio

# Technical Indicators Parameters
INDICATORS = {
    'rsi_period': 14,
    'rsi_oversold': 40,  # RSI below this indicates oversold (buy opportunity)
    'rsi_overbought': 60,  # RSI above this indicates overbought (sell opportunity)
    
    'macd_fast': 12,
    'macd_slow': 26,
    'macd_signal': 9,
    'macd_hist_threshold': 0.3,  # LOWERED from 0.5 to 0.1 - MACD histogram threshold for bullish/bearish momentum
    
    'ema_short': 9,
    'ema_medium': 21,
    'ema_long': 50,
    
    'atr_period': 14,
    'volume_ma_period': 20,
    'adx_period': 14,  # ADX for trend strength detection
}

# Entry Filter Configuration
MIN_CONFLUENCE_SCORE = 73  # Minimum score out of 100 (Jan 9 analysis - 75 score had best results)
MAX_CONFLUENCE_SCORE = 100  # Maximum score - allowing all high quality signals
MIN_VOLUME_RATIO = 0.8     # LOWERED from 1.5 to 0.8 - Minimum volume compared to average (80% of average)
# Market Regime Filter Configuration
ENABLE_MARKET_REGIME_FILTER = False  # Enable market regime detection
ADX_TRENDING_THRESHOLD = 25         # ADX > 25 indicates trending market
ADX_STRONG_TREND_THRESHOLD = 40     # ADX > 40 indicates strong trend
ADX_RANGING_THRESHOLD = 20          # ADX < 20 indicates ranging/choppy market
ADX_MINIMUM_FOR_SIGNALS = 15        # Minimum ADX threshold to generate signals (LOWERED from 20 to allow more signals)

# Debug Mode (Set to True to see detailed signal generation logs)
DEBUG_SIGNAL_GENERATION = True   # Show why each symbol generates or doesn't generate signals
DEBUG_SIGNAL_FILTERING = True    # Show why signals are accepted or rejected

# Position Sizing Based on Market Regime
RANGING_MARKET_POSITION_MULTIPLIER = 0.5  # Reduce position size by 50% in ranging markets
WEAK_TREND_POSITION_MULTIPLIER = 0.75      # Reduce position size by 25% in weak trends (ADX 20-25)
STRONG_TREND_POSITION_MULTIPLIER = 1.0     # Full position size in strong trends (ADX > 25)
# Stop Loss and Target Configuration
ATR_MULTIPLIER_SL = 2.0   # ATR multiplier for stop loss (increased from 2.5 to reduce premature exits)
ATR_MULTIPLIER_TARGET = 5.0  # ATR multiplier for target (maintains 2:1 RR)

# Trailing Stop Configuration - NEW METHOD
ENABLE_TRAILING_STOP = True  # Enable trailing stop after partial target achievement
TRAILING_ACTIVATION_PERCENT_50 = 50  # At 50% of target - close 50% qty and move SL to entry (breakeven)
TRAILING_ACTIVATION_PERCENT_80 = 80  # At 80% of target - close 50% of remaining qty and move SL to entry + 50% target distance
TRAILING_STOP_PERCENT = 1.5  # Trail stop by 1.5% from peak price (legacy - kept for reference)

# Partial Profit Booking Configuration
ENABLE_PARTIAL_PROFIT = True  # Enable partial profit booking
PARTIAL_EXIT_PERCENT = 50  # Book 50% of quantity at partial target
PARTIAL_TARGET_PERCENT = 50  # Take partial profit at 50% of full target
MOVE_SL_TO_ENTRY = True  # Move stop loss to entry price (breakeven) after partial exit

# Symbols to Trade - Nifty 100 Stocks
SYMBOLS = [
    # Nifty 50 Stocks
    'RELIANCE', 'TCS', 'HDFCBANK', 'INFY', 'ICICIBANK', 'HINDUNILVR', 'ITC', 'SBIN',
    'BHARTIARTL', 'KOTAKBANK', 'LT', 'HCLTECH', 'AXISBANK', 'ASIANPAINT', 'MARUTI',
    'SUNPHARMA', 'TITAN', 'BAJFINANCE', 'ULTRACEMCO', 'NESTLEIND', 'WIPRO', 'ADANIENT',
    'ONGC', 'NTPC', 'JSWSTEEL', 'POWERGRID', 'M&M', 'TMPV', 'BAJAJFINSV', 'TECHM',
    'INDUSINDBK', 'COALINDIA', 'TATASTEEL', 'HDFCLIFE', 'DIVISLAB', 'GRASIM', 'CIPLA',
    'EICHERMOT', 'SBILIFE', 'BPCL', 'HINDALCO', 'TATACONSUM', 'APOLLOHOSP', 'ADANIPORTS',
    'BRITANNIA', 'BAJAJ-AUTO', 'DRREDDY', 'HEROMOTOCO', 'LTIM', 'SHRIRAMFIN',
    
    # Additional Nifty Next 50 Stocks (to complete Nifty 100)
    # Note: TATAMOTORS removed (delisted/symbol issues), MCDOWELL-N removed (hyphen causes yfinance errors)
    # ZOMATO temporarily removed (not in Nifty 100 as of Jan 2026)
    'ADANIGREEN', 'ADANIPOWER', 'ATGL', 'AMBUJACEM', 'BAJAJHLDNG', 'BANKBARODA', 'BEL',
    'BOSCHLTD', 'CHOLAFIN', 'COLPAL', 'DLF', 'DABUR', 'DMART', 'GODREJCP', 'GAIL',
    'HAVELLS', 'HDFCAMC', 'ICICIGI', 'ICICIPRULI', 'INDIGO', 'INDUSTOWER', 'JINDALSTEL',
    'JIOFIN', 'LICI', 'LTTS', 'MARICO', 'PIDILITIND', 'PNB', 'PAGEIND',
    'PFC', 'RECLTD', 'SBICARD', 'SHREECEM', 'SIEMENS', 'TORNTPHARM', 'TRENT', 'TVSMOTOR',
    'UPL', 'VBL', 'VEDL', 'ZYDUSLIFE', 'ABB', 'ACC', 'ALKEM', 'AUBANK',
    'BERGEPAINT', 'CANBK', 'CUMMINSIND', 'TATAPOWER', 'SAIL', 'MOTHERSON'
]

# Trading Time Configuration (for intraday)
TRADING_START_TIME = "09:36"
TRADING_END_TIME = "14:20"  # Stop taking new entries (changed from 14:19 to avoid late EOD exits)
SQUARE_OFF_TIME = "15:10"  # Close all positions before market close

# Multi-Timeframe Confirmation Configuration
ENABLE_MTF_VALIDATION = True  # Enable multi-timeframe validation
MTF_HIGHER_TIMEFRAMES = ['15m', '1h']  # Higher timeframes to validate against (15m, 1h)
MTF_REQUIRE_ALL_ALIGN = False  # If True, all timeframes must align; If False, majority must align (recommended: False for balance)
MTF_MIN_HTF_ADX = 25  # Minimum ADX in higher timeframe for trend confirmation (20-30 range, 25 balanced)

# Email Report Configuration
EMAIL_ENABLED = True  # Enable/disable email reports
EMAIL_REPORT_TIME = "15:34"  # Time to send daily report (HH:MM format in 24-hour - 3:34 PM)
EMAIL_SUBJECT = "Pinaka(R) Bot Report: {date}"  # Email subject with date format (ddmmyyyy will replace {date})
EMAIL_WEEKDAYS_ONLY = True  # Send reports Monday to Friday only
SMTP_SERVER = "smtp.gmail.com"  # Gmail SMTP server
SMTP_PORT = 587  # TLS port
SENDER_EMAIL = "prashanthkumar.dv@gmail.com"  # Your email address (e.g., youremail@gmail.com)
SENDER_PASSWORD = "vxaeqvdpvyljxfgq"  # App password (NOT your regular password - generate from Google Account settings)
RECIPIENT_EMAIL = ["dv.prashanthkumar@gmail.com"]  # Primary recipient (shown in To field)
BCC_EMAIL = ["bcrags@gmail.com", "sha4ver@gmail.com"]  # BCC recipients (hidden from other recipients)

# Market Trend Analysis Decision Matrix Configuration
ENABLE_MARKET_TREND_FILTER = False  # Enable market trend analysis before taking trades
MARKET_ANALYSIS_TIMEFRAME = '15m'  # Timeframe for market analysis (15 minute candles)
MARKET_INDEX_SYMBOL = '^NSEI'  # Nifty 50 index symbol for yfinance

# Market Breadth Configuration (Advance-Decline Ratio)
MARKET_BREADTH_STOCKS = 100  # Number of Nifty 100 stocks to use for breadth calculation
BREATH_POSITIVE_THRESHOLD = 55  # % of stocks advancing for positive breadth (55% or more)
BREATH_NEGATIVE_THRESHOLD = 45  # % of stocks advancing for negative breadth (45% or less)

# Index Technical Thresholds
ADX_STRONG_THRESHOLD = 20  # ADX > 20 indicates strong directional move
ADX_WEAK_THRESHOLD = 15   # ADX < 15 indicates choppy/no-trade conditions

# Decision Matrix Rules
# Rule: If 2 out of 3 conditions agree, take trades. Otherwise, sit out.
# Condition 1: Index above VWAP + ADX > 20 + Breadth Positive = BUY Day
# Condition 2: Index below VWAP + ADX > 20 + Breadth Negative = SELL Day
# Condition 3: VWAP Chop + ADX < 15 = NO TRADE Day
DECISION_MATRIX_MIN_AGREEMENT = 2  # Minimum conditions that must agree (2 out of 3)
