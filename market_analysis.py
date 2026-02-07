"""
Market Trend Analysis Module
Implements Decision Matrix for broader market trend analysis before taking trades
"""

import yfinance as yf
import pandas as pd
import numpy as np
import logging
import config
import os
from datetime import datetime

logger = logging.getLogger(__name__)


def calculate_vwap(df):
    """Calculate VWAP (Volume Weighted Average Price) for the given dataframe"""
    try:
        if df is None or len(df) < 2:
            return None
        
        # Make a copy to avoid modifying original dataframe
        df_copy = df.copy()
        
        # Normalize column names to title case
        df_copy.columns = [col.capitalize() for col in df_copy.columns]
        
        # Check required columns
        required_cols = ['High', 'Low', 'Close', 'Volume']
        missing_cols = [col for col in required_cols if col not in df_copy.columns]
        if missing_cols:
            logger.warning(f"Missing columns for VWAP: {missing_cols}. Available: {df_copy.columns.tolist()}")
            return None
        
        # Log volume info for debugging
        logger.info(f"📊 Volume stats - Min: {df_copy['Volume'].min()}, Max: {df_copy['Volume'].max()}, Sum: {df_copy['Volume'].sum()}")
        
        # Check if volume is all zeros (common for index data)
        if df_copy['Volume'].sum() == 0:
            logger.info("📊 Volume is all zeros (Index data) - VWAP cannot be calculated")
            return None
        
        logger.info(f"📊 Volume has NaN: {df_copy['Volume'].isna().any()}")
        
        # Calculate typical price
        df_copy['typical_price'] = (df_copy['High'] + df_copy['Low'] + df_copy['Close']) / 3
        
        # Calculate VWAP
        df_copy['vwap'] = (df_copy['typical_price'] * df_copy['Volume']).cumsum() / df_copy['Volume'].cumsum()
        
        vwap_value = df_copy['vwap'].iloc[-1]
        
        # Check if VWAP is valid
        if pd.isna(vwap_value) or np.isnan(vwap_value):
            logger.warning("VWAP calculation resulted in NaN")
            logger.info(f"📊 Last typical_price: {df_copy['typical_price'].iloc[-1]}")
            logger.info(f"📊 Last Volume: {df_copy['Volume'].iloc[-1]}")
            logger.info(f"📊 Cumsum Volume last value: {df_copy['Volume'].cumsum().iloc[-1]}")
            return None
            
        return vwap_value
    except Exception as e:
        logger.warning(f"VWAP calculation error: {e}")
        return None


def calculate_adx(df, period=14):
    """Calculate ADX (Average Directional Index) for trend strength"""
    try:
        if df is None or len(df) < period + 1:
            return None
        
        # Make a copy and normalize column names
        df_copy = df.copy()
        df_copy.columns = [col.capitalize() for col in df_copy.columns]
        
        # Check required columns
        required_cols = ['High', 'Low', 'Close']
        missing_cols = [col for col in required_cols if col not in df_copy.columns]
        if missing_cols:
            logger.warning(f"Missing columns for ADX: {missing_cols}")
            return None
        
        # Calculate True Range (TR)
        df_copy['h-l'] = df_copy['High'] - df_copy['Low']
        df_copy['h-pc'] = abs(df_copy['High'] - df_copy['Close'].shift(1))
        df_copy['l-pc'] = abs(df_copy['Low'] - df_copy['Close'].shift(1))
        df_copy['tr'] = df_copy[['h-l', 'h-pc', 'l-pc']].max(axis=1)
        
        # Calculate +DM and -DM
        df_copy['h-ph'] = df_copy['High'] - df_copy['High'].shift(1)
        df_copy['pl-l'] = df_copy['Low'].shift(1) - df_copy['Low']
        
        df_copy['+dm'] = np.where((df_copy['h-ph'] > df_copy['pl-l']) & (df_copy['h-ph'] > 0), df_copy['h-ph'], 0)
        df_copy['-dm'] = np.where((df_copy['pl-l'] > df_copy['h-ph']) & (df_copy['pl-l'] > 0), df_copy['pl-l'], 0)
        
        # Calculate smoothed +DM, -DM, and TR
        df_copy['+dm_smooth'] = df_copy['+dm'].rolling(window=period).sum()
        df_copy['-dm_smooth'] = df_copy['-dm'].rolling(window=period).sum()
        df_copy['tr_smooth'] = df_copy['tr'].rolling(window=period).sum()
        
        # Calculate +DI and -DI
        df_copy['+di'] = 100 * (df_copy['+dm_smooth'] / df_copy['tr_smooth'])
        df_copy['-di'] = 100 * (df_copy['-dm_smooth'] / df_copy['tr_smooth'])
        
        # Calculate DX
        df_copy['dx'] = 100 * abs(df_copy['+di'] - df_copy['-di']) / (df_copy['+di'] + df_copy['-di'])
        
        # Calculate ADX
        df_copy['adx'] = df_copy['dx'].rolling(window=period).mean()
        
        adx_value = df_copy['adx'].iloc[-1]
        
        # Check if ADX is valid
        if pd.isna(adx_value) or np.isnan(adx_value):
            logger.warning("ADX calculation resulted in NaN")
            return None
            
        return adx_value
    except Exception as e:
        logger.warning(f"ADX calculation error: {e}")
        return None


def get_market_breadth():
    """
    Calculate market breadth using Advance-Decline ratio from local stock data
    Returns percentage of stocks advancing (positive change from previous candle)
    """
    try:
        advancing = 0
        declining = 0
        unchanged = 0
        
        # Use stocks from config
        stocks_to_check = config.SYMBOLS[:min(100, len(config.SYMBOLS))]
        
        # Get today's date for data path
        today_date = datetime.now().strftime('%d%m%Y')
        data_base_path = getattr(config, 'DATA_BASE_PATH', r'C:\Users\prash\Copilot Bots\Data')
        
        logger.debug(f"Calculating market breadth for {len(stocks_to_check)} stocks from local data...")
        
        for symbol in stocks_to_check:
            try:
                # Try to read local 5m.csv file
                stock_data_path = os.path.join(data_base_path, today_date, symbol, '5m.csv')
                
                if not os.path.exists(stock_data_path):
                    continue
                
                # Read the CSV file
                df = pd.read_csv(stock_data_path)
                
                if len(df) < 2:
                    continue
                
                # Normalize column names
                df.columns = [col.capitalize() for col in df.columns]
                
                if 'Close' not in df.columns:
                    continue
                
                # Get last 2 closes
                prev_close = df['Close'].iloc[-2]
                current_close = df['Close'].iloc[-1]
                
                change = current_close - prev_close
                
                if change > 0:
                    advancing += 1
                elif change < 0:
                    declining += 1
                else:
                    unchanged += 1
                    
            except Exception as e:
                logger.debug(f"Error reading breadth data for {symbol}: {e}")
                continue
        
        total_stocks = advancing + declining + unchanged
        
        if total_stocks == 0:
            logger.warning("⚠️ No market breadth data available")
            return None
        
        advance_percent = (advancing / total_stocks) * 100
        
        logger.info(f"📊 Market Breadth: {advancing} advancing, {declining} declining, {unchanged} unchanged (from {total_stocks} stocks)")
        logger.info(f"📊 Advance %: {advance_percent:.1f}%")
        
        return advance_percent
        
    except Exception as e:
        logger.error(f"Market breadth calculation error: {e}")
        return None


def get_market_trend_decision():
    """
    Implement Decision Matrix for Market Trend Analysis
    
    Decision Matrix:
    1) Index above VWAP + ADX > 20 + Breadth Positive (>55%) --> BUY Day
    2) Index below VWAP + ADX > 20 + Breadth Negative (<45%) --> SELL Day
    3) VWAP CHOP + ADX < 15 --> NO TRADE Day
    
    Rule: If 2 out of 3 conditions agree, take trades. Otherwise sit out.
    
    Returns:
        dict: {
            'decision': 'BUY' | 'SELL' | 'NO_TRADE' | 'SIT_OUT',
            'conditions': {...},
            'agreement_count': int
        }
    """
    try:
        if not getattr(config, 'ENABLE_MARKET_TREND_FILTER', True):
            return {
                'decision': 'NEUTRAL',
                'message': 'Market trend filter disabled',
                'conditions': {}
            }
        
        logger.info("="*80)
        logger.info("🔍 MARKET TREND ANALYSIS - DECISION MATRIX")
        logger.info("="*80)
        
        # Get market index data (Nifty 50) from local files
        timeframe = getattr(config, 'MARKET_ANALYSIS_TIMEFRAME', '15m')
        
        # Construct path to local INDEX_NSEI data
        today_date = datetime.now().strftime('%d%m%Y')
        data_base_path = getattr(config, 'DATA_BASE_PATH', r'C:\Users\prash\Copilot Bots\Data')
        index_data_path = os.path.join(data_base_path, today_date, 'INDEX_NSEI', f'{timeframe}.csv')
        
        logger.info(f"Loading INDEX_NSEI data from {index_data_path}...")
        
        # Load index data from local CSV
        try:
            index_data = pd.read_csv(index_data_path)
            logger.info(f"📋 Loaded INDEX data columns: {index_data.columns.tolist()}")
            logger.info(f"📋 Data shape: {index_data.shape}")
            logger.info(f"📋 First row sample: {index_data.head(1).to_dict('records')}")
            
            # Normalize column names to title case for consistency
            index_data.columns = [col.capitalize() for col in index_data.columns]
            logger.info(f"📋 Normalized columns: {index_data.columns.tolist()}")
            
            # Convert datetime column if present (after normalization it will be 'Datetime')
            if 'Datetime' in index_data.columns:
                index_data['Datetime'] = pd.to_datetime(index_data['Datetime'])
                index_data.set_index('Datetime', inplace=True)
        except FileNotFoundError:
            logger.warning(f"⚠️ INDEX_NSEI data file not found at {index_data_path}. Allowing trades.")
            return {
                'decision': 'NEUTRAL',
                'message': 'INDEX data file not found',
                'conditions': {}
            }
        except Exception as e:
            logger.error(f"❌ Error loading INDEX_NSEI data: {e}")
            return {
                'decision': 'NEUTRAL',
                'message': f'Error loading data: {str(e)}',
                'conditions': {}
            }
        
        if index_data is None or len(index_data) < 20:
            logger.warning("⚠️ Insufficient index data for analysis. Allowing trades.")
            return {
                'decision': 'NEUTRAL',
                'message': 'Insufficient data',
                'conditions': {}
            }
        
        # Calculate indicators
        current_price = index_data['Close'].iloc[-1]
        vwap = calculate_vwap(index_data)  # Will be None for index data (no volume)
        adx = calculate_adx(index_data, period=14)
        breadth_percent = get_market_breadth()
        
        logger.info(f"📈 Nifty Current Price: {current_price:.2f}")
        logger.info(f"📊 VWAP: {vwap:.2f}" if vwap else "📊 VWAP: N/A (Index data has no volume)")
        logger.info(f"📊 ADX: {adx:.2f}" if adx else "📊 ADX: N/A")
        logger.info(f"📊 Breadth: {breadth_percent:.1f}% advancing" if breadth_percent else "📊 Breadth: N/A")
        
        # For index data without volume, use simple moving average instead of VWAP
        sma_20 = None
        if vwap is None:
            logger.info("🔄 Using SMA(20) instead of VWAP for price reference")
            sma_20 = index_data['Close'].rolling(window=20).mean().iloc[-1]
            logger.info(f"📊 SMA(20): {sma_20:.2f}")
        
        # Check if we have minimum required data (ADX is essential)
        if adx is None:
            logger.warning("⚠️ ADX not available. Allowing trades.")
            return {
                'decision': 'NEUTRAL',
                'message': 'ADX not available',
                'conditions': {}
            }
        
        # Use VWAP if available, otherwise use SMA
        price_reference = vwap if vwap is not None else sma_20
        reference_name = "VWAP" if vwap is not None else "SMA(20)"
        
        # Evaluate conditions with improved voting logic
        conditions = {}
        
        # Calculate individual components
        index_above_reference = current_price > price_reference
        index_below_reference = current_price < price_reference
        adx_strong = adx > config.ADX_STRONG_THRESHOLD
        adx_weak = adx < config.ADX_WEAK_THRESHOLD
        
        # Handle breadth (may be None)
        if breadth_percent is not None:
            breadth_positive = breadth_percent >= config.BREATH_POSITIVE_THRESHOLD
            breadth_negative = breadth_percent <= config.BREATH_NEGATIVE_THRESHOLD
        else:
            breadth_positive = None
            breadth_negative = None
            
        reference_chop = abs(current_price - price_reference) / price_reference < 0.002  # Within 0.2%
        
        # Condition evaluation (store for logging)
        # If breadth is available, use full 3-condition logic
        if breadth_percent is not None:
            condition_1_buy = index_above_reference and adx_strong and breadth_positive
            condition_2_sell = index_below_reference and adx_strong and breadth_negative
        else:
            # Without breadth, use 2-condition logic
            condition_1_buy = index_above_reference and adx_strong
            condition_2_sell = index_below_reference and adx_strong
            
        condition_3_no_trade = reference_chop and adx_weak
        
        conditions['condition_1'] = {
            'name': 'BUY Condition',
            f'index_above_{reference_name.lower()}': index_above_reference,
            'adx_strong': adx_strong,
            'breadth_positive': breadth_positive if breadth_percent is not None else 'N/A',
            'result': condition_1_buy
        }
        
        conditions['condition_2'] = {
            'name': 'SELL Condition',
            f'index_below_{reference_name.lower()}': index_below_reference,
            'adx_strong': adx_strong,
            'breadth_negative': breadth_negative if breadth_percent is not None else 'N/A',
            'result': condition_2_sell
        }
        
        conditions['condition_3'] = {
            'name': 'NO TRADE Condition',
            f'{reference_name.lower()}_chop': reference_chop,
            'adx_weak': adx_weak,
            'result': condition_3_no_trade
        }
        
        # Enhanced voting: Count confirmations for each direction
        buy_confirmations = 0
        sell_confirmations = 0
        no_trade_confirmations = 0
        
        # For BUY: Count supporting factors
        if index_above_reference:
            buy_confirmations += 1
        if breadth_positive:
            buy_confirmations += 1
        if adx_strong and index_above_reference:  # ADX confirms the uptrend
            buy_confirmations += 1
            
        # For SELL: Count supporting factors
        if index_below_reference:
            sell_confirmations += 1
        if breadth_negative:
            sell_confirmations += 1
        if adx_strong and index_below_reference:  # ADX confirms the downtrend
            sell_confirmations += 1
            
        # For NO_TRADE: Count supporting factors
        if adx_weak:
            no_trade_confirmations += 1
        if reference_chop:
            no_trade_confirmations += 1
        # Mixed breadth (between 45-55%) suggests uncertainty
        if breadth_percent is not None and breadth_percent > 45 and breadth_percent < 55:
            no_trade_confirmations += 1
        
        logger.info("✅ Condition 1: BUY Day" if condition_1_buy else f"❌ Condition 1: Not BUY ({reference_name}:{index_above_reference}, ADX:{adx_strong}, Breadth:{breadth_positive})")
        logger.info("✅ Condition 2: SELL Day" if condition_2_sell else f"❌ Condition 2: Not SELL ({reference_name}:{index_below_reference}, ADX:{adx_strong}, Breadth:{breadth_negative})")
        logger.info("✅ Condition 3: NO TRADE Day" if condition_3_no_trade else f"❌ Condition 3: Trade allowed (Chop:{reference_chop}, ADX Weak:{adx_weak})")
        
        # Decision Matrix: Choose direction with most confirmations
        logger.info("─"*80)
        logger.info(f"📊 Confirmation Count: BUY={buy_confirmations}, SELL={sell_confirmations}, NO_TRADE={no_trade_confirmations}")
        
        min_confirmations = 2  # Need at least 2 confirmations
        decision = 'SIT_OUT'
        message = ''
        
        # Determine winner
        max_confirmations = max(buy_confirmations, sell_confirmations, no_trade_confirmations)
        
        if max_confirmations >= min_confirmations:
            if buy_confirmations == max_confirmations and buy_confirmations > sell_confirmations:
                decision = 'BUY'
                message = f"{buy_confirmations} factors support BUY direction"
            elif sell_confirmations == max_confirmations and sell_confirmations > buy_confirmations:
                decision = 'SELL'
                message = f"{sell_confirmations} factors support SELL direction"
            elif no_trade_confirmations >= min_confirmations:
                decision = 'NO_TRADE'
                message = f"{no_trade_confirmations} factors suggest choppy market"
            else:
                decision = 'SIT_OUT'
                message = f"Conflicting signals (BUY:{buy_confirmations}, SELL:{sell_confirmations}) - capital protection"
        else:
            message = f"Insufficient confirmations (max {max_confirmations}, need {min_confirmations}) - capital protection"
        
        logger.info(f"🎯 FINAL DECISION: {decision}")
        logger.info(f"📝 Reason: {message}")
        logger.info("="*80)
        
        return {
            'decision': decision,
            'message': message,
            'conditions': conditions,
            'buy_confirmations': buy_confirmations,
            'sell_confirmations': sell_confirmations,
            'no_trade_confirmations': no_trade_confirmations,
            'index_price': current_price,
            'vwap': vwap,
            'adx': adx,
            'breadth_percent': breadth_percent
        }
        
    except Exception as e:
        logger.error(f"❌ Market trend analysis error: {e}")
        logger.exception(e)
        # On error, allow trading (fail-safe)
        return {
            'decision': 'NEUTRAL',
            'message': f'Analysis error: {str(e)}',
            'conditions': {}
        }


# Global variable to cache market decision (refresh every 5 minutes)
last_market_decision = None
last_market_decision_time = None


def get_cached_market_decision():
    """Get market decision with 5-minute caching to avoid repeated API calls"""
    global last_market_decision, last_market_decision_time
    
    current_time = datetime.now()
    
    # Check if we need to refresh (first call or > 5 minutes old)
    if (last_market_decision is None or 
        last_market_decision_time is None or 
        (current_time - last_market_decision_time).total_seconds() > 300):  # 5 minutes
        
        last_market_decision = get_market_trend_decision()
        last_market_decision_time = current_time
        
        return last_market_decision
    else:
        # Return cached decision
        time_since_update = (current_time - last_market_decision_time).total_seconds() / 60
        logger.info(f"📋 Using cached market decision ({time_since_update:.1f} min old): {last_market_decision['decision']}")
        return last_market_decision
