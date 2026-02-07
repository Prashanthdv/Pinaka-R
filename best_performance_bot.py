"""
Best Performance Intraday Trading Bot
Strategy: Multi-Indicator Confluence with Volume Confirmation
Focus: High Precision, High Win Rate (Quality over Quantity)
"""

import pandas as pd
import numpy as np
from datetime import datetime
import os
import glob
import config


class BestPerformanceBot:
    def __init__(self, data_path, risk_reward_ratio=2.0, risk_per_trade=1.0):
        """
        Initialize the Best Performance Trading Bot
        
        Parameters:
        - data_path: Path to stock data folder
        - risk_reward_ratio: Minimum risk:reward ratio for trades (default 2:1)
        - risk_per_trade: Risk percentage per trade (default 1%)
        """
        self.data_path = data_path
        self.risk_reward_ratio = risk_reward_ratio
        self.risk_per_trade = risk_per_trade
        
        # Strategy Parameters - Read from config file
        self.rsi_period = config.INDICATORS.get('rsi_period', 14)
        self.rsi_oversold = config.INDICATORS.get('rsi_oversold', 40)  # Mean-reversion approach
        self.rsi_overbought = config.INDICATORS.get('rsi_overbought', 60)  # Mean-reversion approach
        
        self.macd_fast = config.INDICATORS.get('macd_fast', 12)
        self.macd_slow = config.INDICATORS.get('macd_slow', 26)
        self.macd_signal = config.INDICATORS.get('macd_signal', 9)
        self.macd_hist_threshold = config.INDICATORS.get('macd_hist_threshold', 0.5)
        
        self.ema_short = config.INDICATORS.get('ema_short', 9)
        self.ema_medium = config.INDICATORS.get('ema_medium', 21)
        self.ema_long = config.INDICATORS.get('ema_long', 50)
        
        self.atr_period = config.INDICATORS.get('atr_period', 14)
        self.volume_ma_period = config.INDICATORS.get('volume_ma_period', 20)
        
        # Confluence score thresholds - Read from config file
        self.min_confluence_score = config.MIN_CONFLUENCE_SCORE
        self.max_confluence_score = getattr(config, 'MAX_CONFLUENCE_SCORE', 100)
        self.min_volume_ratio = config.MIN_VOLUME_RATIO
        
        # Primary scanning timeframe - configurable for testing
        self.primary_timeframe = getattr(config, 'PRIMARY_SCANNING_TIMEFRAME', '5m')
        
    def load_stock_data(self, symbol, timeframe=None):
        """Load stock data from CSV file (live Redis stream or historical data)"""
        
        # Use default timeframe from config if not specified
        if timeframe is None:
            timeframe = self.primary_timeframe
        
        # Priority 1: Try loading from live CSV data (Redis stream)
        if config.USE_LIVE_CSV_DATA and hasattr(config, 'LIVE_DATA_PATH'):
            live_csv_path = os.path.join(config.LIVE_DATA_PATH, timeframe, f"{symbol}.csv")
            if os.path.exists(live_csv_path):
                try:
                    df = pd.read_csv(live_csv_path)
                    import logging
                    logging.debug(f"📊 Loaded live data for {symbol} ({timeframe}) from Redis stream")
                    # Continue to standardization below
                    return self._standardize_dataframe(df, symbol, timeframe)
                except Exception as e:
                    import logging
                    logging.warning(f"⚠️ Failed to load live CSV for {symbol}: {e}")
            else:
                # Fallback: If higher timeframe file is missing, resample from 1m
                if timeframe != '1m':
                    one_min_path = os.path.join(config.LIVE_DATA_PATH, '1m', f"{symbol}.csv")
                    if os.path.exists(one_min_path):
                        try:
                            df_1m = pd.read_csv(one_min_path)
                            import logging
                            logging.debug(f"📊 Resampling 1m data for {symbol} to {timeframe}")
                            df_1m = self._standardize_dataframe(df_1m, symbol, '1m')
                            if df_1m is not None and len(df_1m) > 0:
                                return self._resample_ohlcv(df_1m, timeframe)
                        except Exception as e:
                            import logging
                            logging.warning(f"⚠️ Failed to resample 1m CSV for {symbol} to {timeframe}: {e}")
        
        # Priority 2: Try legacy folder structure (e.g., Data/31122025/RELIANCE/5m.csv)
        folder_path = os.path.join(self.data_path, symbol, f"{timeframe}.csv")
        
        if os.path.exists(folder_path):
            files = [folder_path]
        else:
            # Priority 3: Direct file pattern (e.g., Data/31122025/*RELIANCE*.csv)
            file_pattern = os.path.join(self.data_path, f"*{symbol}*.csv")
            files = glob.glob(file_pattern)
        
        if not files:
            # print(f"No data file found for {symbol}")
            return None
            
        df = pd.read_csv(files[0])
        return self._standardize_dataframe(df, symbol, timeframe)
    
    def _standardize_dataframe(self, df, symbol, timeframe):
        """Standardize dataframe columns and validate data"""
        
    def _standardize_dataframe(self, df, symbol, timeframe):
        """Standardize dataframe columns and validate data"""
        
        # Standardize column names
        df.columns = df.columns.str.lower().str.strip()
        
        # Handle different column name formats
        if 'datetime' in df.columns:
            df.rename(columns={'datetime': 'timestamp'}, inplace=True)
        elif 'date' in df.columns:
            df.rename(columns={'date': 'timestamp'}, inplace=True)
        elif 'time' in df.columns:
            df.rename(columns={'time': 'timestamp'}, inplace=True)
        
        # Ensure required columns exist
        required_cols = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        if not all(col in df.columns for col in required_cols):
            # print(f"Missing required columns in {symbol}. Found: {list(df.columns)}")
            return None
            
        # Parse timestamps with proper handling of timezones
        try:
            # Try parsing with timezone info first (Redis stream format)
            df['timestamp'] = pd.to_datetime(df['timestamp'], format='mixed')
            # Remove timezone info for consistency
            if df['timestamp'].dt.tz is not None:
                df['timestamp'] = df['timestamp'].dt.tz_localize(None)
        except Exception:
            # Fallback: Parse as UTC and remove timezone
            try:
                df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True).dt.tz_localize(None)
            except Exception as e:
                import logging
                logging.error(f"❌ Failed to parse timestamps for {symbol}: {e}")
                return None
        
        df = df.sort_values('timestamp').reset_index(drop=True)
        
        # Validate data freshness - warn if latest data is old
        if len(df) > 0:
            latest_time = df.iloc[-1]['timestamp']
            current_time = pd.Timestamp.now(tz=None)
            time_diff = (current_time - latest_time).total_seconds() / 60  # minutes
            
            # Use configured max data age from config
            max_age = getattr(config, 'MAX_DATA_AGE_MINUTES', 600)
            if time_diff > max_age:
                import logging
                logging.debug(f"Data for {symbol} is {time_diff:.1f} minutes old. Latest: {latest_time}")
        
        return df

    def _resample_ohlcv(self, df, timeframe):
        """Resample 1m OHLCV data to a higher timeframe."""
        timeframe_map = {
            '5m': '5T',
            '15m': '15T',
            '30m': '30T',
            '1h': '1H',
            '2h': '2H',
            '4h': '4H',
            '1d': '1D'
        }
        rule = timeframe_map.get(timeframe)
        if not rule:
            return df

        df_resampled = df.copy()
        df_resampled = df_resampled.set_index('timestamp')
        df_resampled = df_resampled.resample(rule).agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum'
        })
        df_resampled = df_resampled.dropna().reset_index()

        return df_resampled
        
        return df
    
    def calculate_indicators(self, df):
        """Calculate all technical indicators"""
        df = df.copy()
        
        # RSI
        df['rsi'] = self.calculate_rsi(df['close'], self.rsi_period)
        
        # MACD
        macd_data = self.calculate_macd(df['close'])
        df['macd'] = macd_data['macd']
        df['macd_signal'] = macd_data['signal']
        df['macd_hist'] = macd_data['histogram']
        
        # EMAs
        df['ema_9'] = df['close'].ewm(span=self.ema_short, adjust=False).mean()
        df['ema_21'] = df['close'].ewm(span=self.ema_medium, adjust=False).mean()
        df['ema_50'] = df['close'].ewm(span=self.ema_long, adjust=False).mean()
        
        # ATR for volatility
        df['atr'] = self.calculate_atr(df, self.atr_period)
        
        # ADX for trend strength (CRITICAL for market regime detection)
        df['adx'] = self.calculate_adx(df, self.atr_period)
        
        # Volume Analysis
        df['volume_ma'] = df['volume'].rolling(window=self.volume_ma_period).mean()
        # Handle NaN and zero volume_ma to prevent division errors
        # Set volume_ratio to 1.0 if volume_ma is NaN or 0 (assume normal volume)
        df['volume_ratio'] = df.apply(
            lambda row: row['volume'] / row['volume_ma'] if pd.notna(row['volume_ma']) and row['volume_ma'] > 0 else 1.0,
            axis=1
        )
        
        # Price Action
        df['body'] = abs(df['close'] - df['open'])
        df['upper_wick'] = df['high'] - df[['open', 'close']].max(axis=1)
        df['lower_wick'] = df[['open', 'close']].min(axis=1) - df['low']
        df['candle_range'] = df['high'] - df['low']
        
        # Trend Strength
        df['trend_strength'] = ((df['ema_9'] - df['ema_50']) / df['ema_50']) * 100
        
        # Support and Resistance (using pivot points)
        df = self.calculate_pivot_points(df)
        
        return df
    
    def calculate_rsi(self, prices, period):
        """Calculate RSI indicator"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        # Validate RSI values - should be between 0 and 100
        # Extreme values (>95 or <5) often indicate data issues
        rsi = rsi.clip(0, 100)
        
        return rsi
    
    def calculate_macd(self, prices):
        """Calculate MACD indicator"""
        ema_fast = prices.ewm(span=self.macd_fast, adjust=False).mean()
        ema_slow = prices.ewm(span=self.macd_slow, adjust=False).mean()
        macd = ema_fast - ema_slow
        signal = macd.ewm(span=self.macd_signal, adjust=False).mean()
        histogram = macd - signal
        
        return {
            'macd': macd,
            'signal': signal,
            'histogram': histogram
        }
    
    def calculate_atr(self, df, period):
        """Calculate Average True Range"""
        high_low = df['high'] - df['low']
        high_close = abs(df['high'] - df['close'].shift())
        low_close = abs(df['low'] - df['close'].shift())
        
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()
        
        return atr
    
    def calculate_adx(self, df, period=14):
        """Calculate Average Directional Index (ADX) for trend strength"""
        high = df['high']
        low = df['low']
        close = df['close']
        
        # Calculate +DM and -DM
        high_diff = high.diff()
        low_diff = -low.diff()
        
        plus_dm = high_diff.copy()
        minus_dm = low_diff.copy()
        
        plus_dm[((high_diff < low_diff) | (high_diff < 0))] = 0
        minus_dm[((low_diff < high_diff) | (low_diff < 0))] = 0
        
        # Calculate True Range
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # Smooth the directional movements and true range
        atr = tr.rolling(window=period).mean()
        plus_di = 100 * (plus_dm.rolling(window=period).mean() / atr)
        minus_di = 100 * (minus_dm.rolling(window=period).mean() / atr)
        
        # Calculate DX and ADX
        dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
        adx = dx.rolling(window=period).mean()
        
        # Fill NaN values with 0 and ensure non-negative
        adx = adx.fillna(0).clip(lower=0)
        
        return adx
    
    def calculate_pivot_points(self, df):
        """Calculate pivot points for support/resistance"""
        # Using previous candle's high, low, close
        df['pivot'] = (df['high'].shift(1) + df['low'].shift(1) + df['close'].shift(1)) / 3
        df['r1'] = 2 * df['pivot'] - df['low'].shift(1)
        df['s1'] = 2 * df['pivot'] - df['high'].shift(1)
        df['r2'] = df['pivot'] + (df['high'].shift(1) - df['low'].shift(1))
        df['s2'] = df['pivot'] - (df['high'].shift(1) - df['low'].shift(1))
        
        return df
    
    def calculate_confluence_score(self, row, signal_type):
        """
        Calculate confluence score (0-100) based on multiple factors
        Higher score = Higher probability trade
        """
        score = 0
        max_score = 100
        
        if signal_type == 'BUY':
            # RSI Condition (15 points) - Mean-reversion approach
            if row['rsi'] < self.rsi_oversold:
                score += 15
            elif row['rsi'] < 50:
                score += 8
            
            # MACD Condition (20 points)
            if row['macd'] > row['macd_signal'] and row['macd_hist'] > self.macd_hist_threshold:
                score += 20
                # Extra points for increasing histogram
                if row['macd_hist'] > row.get('prev_macd_hist', 0):
                    score += 5
            
            # EMA Trend (20 points)
            if row['ema_9'] > row['ema_21'] > row['ema_50']:
                score += 20
            elif row['ema_9'] > row['ema_21']:
                score += 10
            
            # Volume Confirmation (15 points)
            if row['volume_ratio'] > 1.5:
                score += 15
            elif row['volume_ratio'] > 1.2:
                score += 8
            
            # Price near support (10 points)
            if row['close'] <= row['s1'] * 1.01:
                score += 10
            elif row['close'] <= row['pivot'] * 1.01:
                score += 5
            
            # Bullish candlestick pattern (10 points)
            if row['close'] > row['open'] and row['body'] > row['candle_range'] * 0.6:
                score += 10
            
            # Trend strength (10 points)
            if row['trend_strength'] > 0:
                score += 10
            elif row['trend_strength'] > -1:
                score += 5
                
        elif signal_type == 'SELL':
            # RSI Condition (15 points) - Mean-reversion approach
            if row['rsi'] > self.rsi_overbought:
                score += 15
            elif row['rsi'] > 50:
                score += 8
            
            # MACD Condition (20 points)
            if row['macd'] < row['macd_signal'] and row['macd_hist'] < -self.macd_hist_threshold:
                score += 20
                # Extra points for decreasing histogram
                if row['macd_hist'] < row.get('prev_macd_hist', 0):
                    score += 5
            
            # EMA Trend (20 points)
            if row['ema_9'] < row['ema_21'] < row['ema_50']:
                score += 20
            elif row['ema_9'] < row['ema_21']:
                score += 10
            
            # Volume Confirmation (15 points)
            if row['volume_ratio'] > 1.5:
                score += 15
            elif row['volume_ratio'] > 1.2:
                score += 8
            
            # Price near resistance (10 points)
            if row['close'] >= row['r1'] * 0.99:
                score += 10
            elif row['close'] >= row['pivot'] * 0.99:
                score += 5
            
            # Bearish candlestick pattern (10 points)
            if row['close'] < row['open'] and row['body'] > row['candle_range'] * 0.6:
                score += 10
            
            # Trend strength (10 points)
            if row['trend_strength'] < 0:
                score += 10
            elif row['trend_strength'] < 1:
                score += 5
        
        return min(score, max_score)
    
    def validate_multi_timeframe(self, symbol, signal_type, current_price):
        """
        Validate signal against higher timeframes (15min, 1hr)
        Returns: (is_valid, htf_details)
        
        Parameters:
        - symbol: Stock symbol
        - signal_type: 'BUY' or 'SELL'
        - current_price: Current price for reference
        
        Returns:
        - is_valid: Boolean indicating if HTF confirms the signal
        - htf_details: Dictionary with details for logging
        """
        import logging
        logger = logging.getLogger(__name__)
        
        htf_details = {
            'timeframes_checked': [],
            'aligned_count': 0,
            'total_count': 0,
            'details': {}
        }
        
        # Get higher timeframes from config
        higher_timeframes = getattr(config, 'MTF_HIGHER_TIMEFRAMES', ['15m'])
        require_all = getattr(config, 'MTF_REQUIRE_ALL_ALIGN', False)
        min_htf_adx = getattr(config, 'MTF_MIN_HTF_ADX', 20)
        
        for timeframe in higher_timeframes:
            try:
                # Load higher timeframe data
                df_htf = self.load_stock_data(symbol, timeframe=timeframe)
                
                # Require at least 30 rows for higher timeframes (relaxed from 50 for 1h data)
                if df_htf is None or len(df_htf) < 30:
                    logger.debug(f"MTF: No {timeframe} data for {symbol}, skipping validation")
                    continue
                
                # Calculate indicators for higher timeframe
                df_htf = self.calculate_indicators(df_htf)
                
                if len(df_htf) == 0:
                    continue
                
                latest = df_htf.iloc[-1]
                
                # Skip if indicators not ready
                if pd.isna(latest['rsi']) or pd.isna(latest['macd']) or pd.isna(latest['ema_9']):
                    continue
                
                # CRITICAL: Reject if ADX is 0 or not calculated properly
                current_adx = latest.get('adx', 0)
                if current_adx <= 0 or pd.isna(current_adx):
                    logger.warning(f"MTF: {symbol} {timeframe} - ADX not calculated or zero ({current_adx}), skipping validation")
                    continue
                
                htf_details['total_count'] += 1
                htf_details['timeframes_checked'].append(timeframe)
                
                # Check alignment based on signal type
                is_aligned = False
                alignment_score = 0
                
                if signal_type == 'BUY':
                    # Bullish alignment checks
                    checks = {
                        'ema_bullish': latest['ema_9'] > latest['ema_21'],
                        'macd_bullish': latest['macd_hist'] > self.macd_hist_threshold,
                        'rsi_favorable': 30 < latest['rsi'] < 65,
                        'trend_strong': latest.get('adx', 0) >= min_htf_adx,
                        'candle_strong': (latest['close'] > latest['open']) and (latest['body'] > latest['candle_range'] * 0.6)
                    }
                    
                    # Count aligned factors
                    alignment_score = sum(checks.values())
                    # Require at least 4 out of 5 checks to pass
                    is_aligned = alignment_score >= 4
                    
                elif signal_type == 'SELL':
                    # Bearish alignment checks
                    checks = {
                        'ema_bearish': latest['ema_9'] < latest['ema_21'],
                        'macd_bearish': latest['macd_hist'] < -self.macd_hist_threshold,
                        'rsi_favorable': 35 < latest['rsi'] < 70,
                        'trend_strong': latest.get('adx', 0) >= min_htf_adx,
                        'candle_strong': (latest['close'] < latest['open']) and (latest['body'] > latest['candle_range'] * 0.6)
                    }
                    
                    # Count aligned factors
                    alignment_score = sum(checks.values())
                    # Require at least 4 out of 5 checks to pass
                    is_aligned = alignment_score >= 4
                
                if is_aligned:
                    htf_details['aligned_count'] += 1
                
                # Store details for this timeframe
                htf_details['details'][timeframe] = {
                    'aligned': is_aligned,
                    'alignment_score': alignment_score,
                    'rsi': float(latest['rsi']),
                    'macd_hist': float(latest['macd_hist']),
                    'ema_9': float(latest['ema_9']),
                    'ema_21': float(latest['ema_21']),
                    'adx': float(latest.get('adx', 0)),
                    'body': float(latest.get('body', 0)),
                    'candle_range': float(latest.get('candle_range', 0)),
                    'body_percent': float(latest.get('body', 0) / latest.get('candle_range', 1) * 100) if latest.get('candle_range', 0) > 0 else 0,
                    'checks': checks
                }
                
                logger.debug(f"MTF {timeframe}: {'✓ ALIGNED' if is_aligned else '✗ NOT ALIGNED'} ({alignment_score}/5 checks)")
                
            except Exception as e:
                logger.debug(f"MTF validation error for {symbol} on {timeframe}: {e}")
                continue
        
        # Determine if signal is valid based on HTF alignment
        if htf_details['total_count'] == 0:
            # No higher timeframe data available, allow signal (backward compatible)
            logger.debug(f"MTF: No HTF data available for {symbol}, allowing signal")
            return True, htf_details
        
        if require_all:
            # All timeframes must align
            is_valid = htf_details['aligned_count'] == htf_details['total_count']
        else:
            # Majority must align (at least 50%)
            is_valid = htf_details['aligned_count'] >= (htf_details['total_count'] / 2)
        
        logger.debug(f"MTF Result: {htf_details['aligned_count']}/{htf_details['total_count']} timeframes aligned - {'VALID' if is_valid else 'REJECTED'}")
        
        return is_valid, htf_details
    
    def generate_signals(self, df):
        """Generate BUY/SELL signals with confluence scoring"""
        df = df.copy()
        df['signal'] = 'HOLD'
        df['confluence_score'] = 0.0
        df['entry_price'] = 0.0
        df['stop_loss'] = 0.0
        df['target'] = 0.0
        
        # Store previous histogram for momentum check
        df['prev_macd_hist'] = df['macd_hist'].shift(1)
        
        for i in range(self.ema_long + 1, len(df)):
            row = df.iloc[i]
            
            # Skip if indicators not ready
            if pd.isna(row['rsi']) or pd.isna(row['macd']) or pd.isna(row['atr']):
                continue
            
            # CRITICAL: Check ADX is calculated properly
            current_adx = row.get('adx', 0)
            if pd.isna(current_adx):
                continue
            
            # Skip signals with extreme RSI values (likely data issues)
            # RSI > 85 or RSI < 15 often indicates poor data quality
            if row['rsi'] > 85 or row['rsi'] < 15:
                continue
            
            # Data Quality Check: Reject if RSI or MACD are 0 (data corruption)
            if row['rsi'] == 0 or row['macd'] == 0 or row['macd_hist'] == 0:
                continue
            
            # Minimum ADX Threshold: Reject if market is not trending (configurable)
            # ADX < threshold indicates ranging/choppy market - too risky for signal generation
            min_adx_threshold = getattr(config, 'ADX_MINIMUM_FOR_SIGNALS', 20)
            if current_adx < min_adx_threshold:
                continue
            
            # Initialize validity flags
            buy_valid = True
            sell_valid = True
            
            # Reject overbought BUY signals and oversold SELL signals (Mean-reversion approach)
            if row['rsi'] > 70:  # Too overbought for BUY
                buy_valid = False
            if row['rsi'] < 30:  # Too oversold for SELL
                sell_valid = False
            
            # BUY Signal Conditions (Mean-reversion approach)
            buy_conditions = [
                row['rsi'] < 55,  # Not overbought
                row['rsi'] > 25,  # Not in extreme oversold zone (data issue)
                row['macd_hist'] > self.macd_hist_threshold,  # MACD histogram positive
                row['ema_9'] > row['ema_21'],  # Short-term uptrend
                row['volume_ratio'] > self.min_volume_ratio,  # Volume confirmation from config
            ]
            
            # SELL Signal Conditions (Mean-reversion approach)
            sell_conditions = [
                row['rsi'] > 45,  # Not oversold
                row['rsi'] < 75,  # Not in extreme overbought zone (data issue)
                row['macd_hist'] < -self.macd_hist_threshold,  # MACD histogram negative
                row['ema_9'] < row['ema_21'],  # Short-term downtrend
                row['volume_ratio'] > self.min_volume_ratio,  # Volume confirmation from config
            ]
            
            # Check BUY - RELAXED to 3 out of 5 conditions (was 4)
            if buy_valid and sum(buy_conditions) >= 3:
                buy_score = self.calculate_confluence_score(row, 'BUY')
                
                # Check confluence score is within acceptable range
                if self.min_confluence_score <= buy_score <= self.max_confluence_score:
                    df.at[i, 'signal'] = 'BUY'
                    df.at[i, 'confluence_score'] = buy_score
                    df.at[i, 'entry_price'] = row['close']
                    
                    # Calculate stop loss and target using ATR (from config)
                    atr_multiplier_sl = getattr(config, 'ATR_MULTIPLIER_SL', 1.5)
                    atr_multiplier_target = getattr(config, 'ATR_MULTIPLIER_TARGET', 3.0)
                    df.at[i, 'stop_loss'] = row['close'] - (row['atr'] * atr_multiplier_sl)
                    df.at[i, 'target'] = row['close'] + (row['atr'] * atr_multiplier_target)
            
            # Check SELL - RELAXED to 3 out of 5 conditions (was 4)
            elif sell_valid and sum(sell_conditions) >= 3:
                sell_score = self.calculate_confluence_score(row, 'SELL')
                
                # Check confluence score is within acceptable range
                if self.min_confluence_score <= sell_score <= self.max_confluence_score:
                    df.at[i, 'signal'] = 'SELL'
                    df.at[i, 'confluence_score'] = sell_score
                    df.at[i, 'entry_price'] = row['close']
                    
                    # Calculate stop loss and target using ATR (from config)
                    atr_multiplier_sl = getattr(config, 'ATR_MULTIPLIER_SL', 1.5)
                    atr_multiplier_target = getattr(config, 'ATR_MULTIPLIER_TARGET', 3.0)
                    df.at[i, 'stop_loss'] = row['close'] + (row['atr'] * atr_multiplier_sl)
                    df.at[i, 'target'] = row['close'] - (row['atr'] * atr_multiplier_target)
        
        return df
    
    def backtest(self, df, initial_capital=100000):
        """Backtest the strategy"""
        capital = initial_capital
        position = None
        trades = []
        
        for i, row in df.iterrows():
            # Entry
            if position is None and row['signal'] in ['BUY', 'SELL']:
                position = {
                    'type': row['signal'],
                    'entry_price': row['entry_price'],
                    'entry_time': row['timestamp'],
                    'stop_loss': row['stop_loss'],
                    'target': row['target'],
                    'confluence_score': row['confluence_score'],
                    'quantity': int((capital * self.risk_per_trade / 100) / 
                                  abs(row['entry_price'] - row['stop_loss']))
                }
                continue
            
            # Exit
            if position is not None:
                exit_price = None
                exit_reason = None
                
                if position['type'] == 'BUY':
                    # Check target hit
                    if row['high'] >= position['target']:
                        exit_price = position['target']
                        exit_reason = 'TARGET'
                    # Check stop loss hit
                    elif row['low'] <= position['stop_loss']:
                        exit_price = position['stop_loss']
                        exit_reason = 'STOP_LOSS'
                    # End of day exit
                    elif i == len(df) - 1:
                        exit_price = row['close']
                        exit_reason = 'EOD'
                
                elif position['type'] == 'SELL':
                    # Check target hit
                    if row['low'] <= position['target']:
                        exit_price = position['target']
                        exit_reason = 'TARGET'
                    # Check stop loss hit
                    elif row['high'] >= position['stop_loss']:
                        exit_price = position['stop_loss']
                        exit_reason = 'STOP_LOSS'
                    # End of day exit
                    elif i == len(df) - 1:
                        exit_price = row['close']
                        exit_reason = 'EOD'
                
                if exit_price is not None:
                    # Calculate P&L
                    if position['type'] == 'BUY':
                        pnl = (exit_price - position['entry_price']) * position['quantity']
                    else:
                        pnl = (position['entry_price'] - exit_price) * position['quantity']
                    
                    capital += pnl
                    
                    trades.append({
                        'entry_time': position['entry_time'],
                        'exit_time': row['timestamp'],
                        'type': position['type'],
                        'entry_price': position['entry_price'],
                        'exit_price': exit_price,
                        'quantity': position['quantity'],
                        'pnl': pnl,
                        'pnl_percent': (pnl / (position['entry_price'] * position['quantity'])) * 100,
                        'exit_reason': exit_reason,
                        'confluence_score': position['confluence_score']
                    })
                    
                    position = None
        
        return trades, capital
    
    def calculate_performance_metrics(self, trades, initial_capital, final_capital):
        """Calculate performance metrics"""
        if not trades:
            return {
                'total_trades': 0,
                'win_rate': 0,
                'total_pnl': 0,
                'roi': 0
            }
        
        trades_df = pd.DataFrame(trades)
        
        winning_trades = trades_df[trades_df['pnl'] > 0]
        losing_trades = trades_df[trades_df['pnl'] < 0]
        
        metrics = {
            'total_trades': len(trades),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate': (len(winning_trades) / len(trades)) * 100 if trades else 0,
            'total_pnl': trades_df['pnl'].sum(),
            'avg_win': winning_trades['pnl'].mean() if len(winning_trades) > 0 else 0,
            'avg_loss': losing_trades['pnl'].mean() if len(losing_trades) > 0 else 0,
            'largest_win': winning_trades['pnl'].max() if len(winning_trades) > 0 else 0,
            'largest_loss': losing_trades['pnl'].min() if len(losing_trades) > 0 else 0,
            'avg_confluence_score': trades_df['confluence_score'].mean(),
            'roi': ((final_capital - initial_capital) / initial_capital) * 100,
            'profit_factor': abs(winning_trades['pnl'].sum() / losing_trades['pnl'].sum()) 
                            if len(losing_trades) > 0 and losing_trades['pnl'].sum() != 0 else 0
        }
        
        return metrics
    
    def run(self, symbol, initial_capital=100000):
        """Run the trading bot for a specific symbol"""
        print(f"\n{'='*60}")
        print(f"Running Best Performance Bot for {symbol}")
        print(f"{'='*60}\n")
        
        # Load data
        df = self.load_stock_data(symbol)
        if df is None:
            return None
        
        print(f"Loaded {len(df)} candles")
        
        # Calculate indicators
        df = self.calculate_indicators(df)
        print("Calculated technical indicators")
        
        # Generate signals
        df = self.generate_signals(df)
        signals_count = len(df[df['signal'] != 'HOLD'])
        print(f"Generated {signals_count} signals")
        
        # Backtest
        trades, final_capital = self.backtest(df, initial_capital)
        print(f"Completed backtest with {len(trades)} trades")
        
        # Calculate metrics
        metrics = self.calculate_performance_metrics(trades, initial_capital, final_capital)
        
        # Display results
        print(f"\n{'='*60}")
        print("PERFORMANCE METRICS")
        print(f"{'='*60}")
        print(f"Total Trades: {metrics['total_trades']}")
        print(f"Winning Trades: {metrics['winning_trades']}")
        print(f"Losing Trades: {metrics['losing_trades']}")
        print(f"Win Rate: {metrics['win_rate']:.2f}%")
        print(f"Average Confluence Score: {metrics['avg_confluence_score']:.2f}")
        print(f"\nTotal P&L: ₹{metrics['total_pnl']:.2f}")
        print(f"ROI: {metrics['roi']:.2f}%")
        print(f"Profit Factor: {metrics['profit_factor']:.2f}")
        print(f"\nAverage Win: ₹{metrics['avg_win']:.2f}")
        print(f"Average Loss: ₹{metrics['avg_loss']:.2f}")
        print(f"Largest Win: ₹{metrics['largest_win']:.2f}")
        print(f"Largest Loss: ₹{metrics['largest_loss']:.2f}")
        print(f"\nInitial Capital: ₹{initial_capital:,.2f}")
        print(f"Final Capital: ₹{final_capital:,.2f}")
        print(f"{'='*60}\n")
        
        return {
            'dataframe': df,
            'trades': trades,
            'metrics': metrics,
            'final_capital': final_capital
        }
    
    def get_live_signals(self, symbol):
        """Get current trading signals for live trading"""
        df = self.load_stock_data(symbol)
        if df is None:
            return None
        
        df = self.calculate_indicators(df)
        df = self.generate_signals(df)
        
        # Get latest signal
        latest = df.iloc[-1]
        
        # Debug logging
        import logging
        logger = logging.getLogger(__name__)
        if getattr(config, 'DEBUG_SIGNAL_GENERATION', False):
            # Show detailed condition breakdown
            ema_9 = latest.get('ema_9', 0)
            ema_21 = latest.get('ema_21', 0)
            ema_50 = latest.get('ema_50', 0)
            vol_ratio = latest.get('volume_ratio', 0)
            
            # BUY conditions check
            buy_check = {
                'RSI<55': latest['rsi'] < 55,
                'RSI>25': latest['rsi'] > 25,
                f'MACD>{self.macd_hist_threshold}': latest['macd_hist'] > self.macd_hist_threshold,
                'EMA9>21': ema_9 > ema_21,
                f'VOL>{self.min_volume_ratio}': vol_ratio > self.min_volume_ratio
            }
            buy_score = sum(buy_check.values())
            
            # SELL conditions check
            sell_check = {
                'RSI>45': latest['rsi'] > 45,
                'RSI<75': latest['rsi'] < 75,
                f'MACD<-{self.macd_hist_threshold}': latest['macd_hist'] < -self.macd_hist_threshold,
                'EMA9<21': ema_9 < ema_21,
                f'VOL>{self.min_volume_ratio}': vol_ratio > self.min_volume_ratio
            }
            sell_score = sum(sell_check.values())
            
            logger.info(f"🔍 {symbol}: ADX={latest.get('adx', 0):.1f} | RSI={latest['rsi']:.1f} | MACD_HIST={latest['macd_hist']:.2f} | Signal={latest['signal']} | Score={latest['confluence_score']:.0f}")
            logger.info(f"   📊 BUY: {buy_score}/5 {buy_check} | SELL: {sell_score}/5 {sell_check}")
            logger.info(f"   📈 EMA: 9={ema_9:.1f} 21={ema_21:.1f} 50={ema_50:.1f} | Vol: {vol_ratio:.2f}x")
        
        if latest['signal'] != 'HOLD':
            # Ensure timestamp is timezone-naive for compatibility
            timestamp = latest['timestamp']
            if hasattr(timestamp, 'tz_localize'):
                # Pandas Timestamp with timezone
                if timestamp.tzinfo is not None:
                    timestamp = timestamp.tz_localize(None)
            elif hasattr(timestamp, 'tzinfo') and timestamp.tzinfo is not None:
                # Regular datetime with timezone
                timestamp = timestamp.replace(tzinfo=None)
            
            return {
                'symbol': symbol,
                'signal': latest['signal'],
                'entry_price': latest['entry_price'],
                'stop_loss': latest['stop_loss'],
                'target': latest['target'],
                'confluence_score': latest['confluence_score'],
                'timestamp': timestamp,
                'rsi': latest['rsi'],
                'macd': latest['macd'],
                'trend': 'UPTREND' if latest['ema_9'] > latest['ema_50'] else 'DOWNTREND',
                'volume_ratio': latest['volume_ratio'],
                'atr': latest['atr'],
                'adx': latest.get('adx', 0)
            }
        
        return None
    
    def get_live_signals_with_mtf(self, symbol):
        """
        Get current trading signal with Multi-Timeframe validation
        Returns signal only if higher timeframes confirm the direction
        """
        # Get base signal from 5-minute timeframe
        signal = self.get_live_signals(symbol)
        
        if signal is None:
            return None
        
        # Check if MTF validation is enabled
        if not getattr(config, 'ENABLE_MTF_VALIDATION', True):
            return signal
        
        # Validate against higher timeframes
        is_valid, htf_details = self.validate_multi_timeframe(
            symbol=symbol,
            signal_type=signal['signal'],
            current_price=signal['entry_price']
        )
        
        # Add MTF details to signal
        signal['mtf_validated'] = is_valid
        signal['mtf_details'] = htf_details
        
        # Return None if MTF validation fails
        if not is_valid:
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"❌ MTF: {symbol} {signal['signal']} signal rejected - HTF not aligned ({htf_details['aligned_count']}/{htf_details['total_count']})")
            return None
        
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"✅ MTF: {symbol} {signal['signal']} signal confirmed - HTF aligned ({htf_details['aligned_count']}/{htf_details['total_count']})")
        
        return signal


def main():
    """Main function to run the bot"""
    # Get today's date for data path
    today = datetime.now().strftime('%d%m%Y')
    data_path = f"C:\\Users\\prash\\Copilot Bots\\Data\\{today}"
    
    # Initialize bot with optimized parameters
    bot = BestPerformanceBot(
        data_path=data_path,
        risk_reward_ratio=2.0,  # 1:2 risk-reward
        risk_per_trade=1.0       # Risk 1% per trade
    )
    
    # Example: Run for a specific symbol
    # Replace 'RELIANCE' with your stock symbol
    symbol = 'RELIANCE'
    
    results = bot.run(symbol, initial_capital=100000)
    
    # Get live signals
    live_signal = bot.get_live_signals(symbol)
    if live_signal:
        print("\n" + "="*60)
        print("LIVE SIGNAL")
        print("="*60)
        print(f"Symbol: {live_signal['symbol']}")
        print(f"Signal: {live_signal['signal']}")
        print(f"Entry Price: ₹{live_signal['entry_price']:.2f}")
        print(f"Stop Loss: ₹{live_signal['stop_loss']:.2f}")
        print(f"Target: ₹{live_signal['target']:.2f}")
        print(f"Confluence Score: {live_signal['confluence_score']:.0f}/100")
        print(f"RSI: {live_signal['rsi']:.2f}")
        print(f"Trend: {live_signal['trend']}")
        print("="*60)
    else:
        print("\nNo trading signal at the moment. Wait for better opportunity.")


if __name__ == "__main__":
    main()
