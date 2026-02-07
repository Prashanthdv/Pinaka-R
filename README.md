# Best Performance Intraday Trading Bot

## Strategy Overview

This bot uses a **Multi-Indicator Confluence Strategy** designed for high precision and high win rate in intraday trading.

### Key Features:
- ✅ **High Precision**: Only takes trades with 70+ confluence score (out of 100)
- ✅ **Multi-Indicator Confirmation**: Uses RSI, MACD, EMA, Volume, and Price Action
- ✅ **Risk Management**: 1:2 minimum risk-reward ratio with ATR-based stop loss
- ✅ **Volume Confirmation**: Ensures trades are backed by volume
- ✅ **Trend Analysis**: Multiple EMA alignment for trend confirmation

## Strategy Components

### 1. Technical Indicators Used:
- **RSI (14)**: Identifies overbought/oversold conditions
- **MACD (12,26,9)**: Trend and momentum confirmation
- **EMA (9, 21, 50)**: Trend identification and alignment
- **ATR (14)**: Volatility-based stop loss and targets
- **Volume Analysis**: Confirms strength of moves

### 2. Entry Filters (Confluence Scoring):

The bot calculates a confluence score (0-100) for each potential trade:

**For BUY Signals:**
- RSI below 35 (oversold) = 15 points
- MACD bullish crossover with positive histogram = 20 points
- EMA alignment (9>21>50) = 20 points
- Volume 1.5x above average = 15 points
- Price near support level = 10 points
- Bullish candlestick pattern = 10 points
- Positive trend strength = 10 points

**For SELL Signals:**
- RSI above 65 (overbought) = 15 points
- MACD bearish crossover with negative histogram = 20 points
- EMA alignment (9<21<50) = 20 points
- Volume 1.5x above average = 15 points
- Price near resistance level = 10 points
- Bearish candlestick pattern = 10 points
- Negative trend strength = 10 points

**Minimum Required Score: 70/100** (Only high-probability setups are taken)

### 3. Risk Management:
- **Risk per trade**: 1% of capital
- **Risk-Reward Ratio**: Minimum 1:2
- **Stop Loss**: 1.5 x ATR from entry
- **Target**: 3.0 x ATR from entry (1:2 RR)

## Installation

```bash
# Install required packages
pip install pandas numpy
```

## Usage

### 1. Basic Usage:

```python
from best_performance_bot import BestPerformanceBot
from datetime import datetime

# Set data path
today = datetime.now().strftime('%d%m%Y')
data_path = f"C:\\Users\\prash\\Copilot Bots\\Data\\{today}"

# Initialize bot
bot = BestPerformanceBot(
    data_path=data_path,
    risk_reward_ratio=2.0,
    risk_per_trade=1.0
)

# Run backtest for a symbol
results = bot.run('RELIANCE', initial_capital=100000)

# Get live signals
live_signal = bot.get_live_signals('RELIANCE')
```

### 2. Multi-Symbol Scanning:

```python
from config import SYMBOLS

for symbol in SYMBOLS:
    signal = bot.get_live_signals(symbol)
    if signal and signal['confluence_score'] >= 80:
        print(f"\n🎯 HIGH PROBABILITY SETUP: {symbol}")
        print(f"Signal: {signal['signal']}")
        print(f"Entry: ₹{signal['entry_price']:.2f}")
        print(f"Target: ₹{signal['target']:.2f}")
        print(f"Stop Loss: ₹{signal['stop_loss']:.2f}")
        print(f"Score: {signal['confluence_score']}/100")
```

### 3. Custom Configuration:

Modify `config.py` to adjust:
- Risk parameters
- Indicator settings
- Confluence score threshold
- Symbols to trade

## Data Format

Your CSV files should have these columns:
- `timestamp`: Date and time
- `open`: Opening price
- `high`: Highest price
- `low`: Lowest price
- `close`: Closing price
- `volume`: Volume traded

Example: `C:\Users\prash\Copilot Bots\Data\31122025\RELIANCE.csv`

## Performance Metrics

The bot provides comprehensive metrics:
- **Win Rate**: Percentage of winning trades
- **Total P&L**: Overall profit/loss
- **ROI**: Return on investment
- **Profit Factor**: Ratio of gross profit to gross loss
- **Average Confluence Score**: Average score of trades taken
- **Largest Win/Loss**: Best and worst trades

## Strategy Advantages

### High Precision Focus:
1. **Multiple Confirmations**: Requires 3-4 indicators to align
2. **Confluence Scoring**: Only takes 70+ scored setups
3. **Volume Confirmation**: Ensures institutional participation
4. **Trend Alignment**: Trades with the trend for higher probability

### Risk Management:
1. **Fixed Risk**: Never risk more than 1% per trade
2. **Positive Risk-Reward**: Minimum 1:2 ensures profitability even with 50% win rate
3. **ATR-based Stops**: Adapts to market volatility
4. **No Averaging**: One entry, one exit per trade

### Quality Over Quantity:
- Takes fewer trades but with higher win rate
- Focuses on A+ setups only
- Avoids choppy/sideways markets
- Waits for clear directional moves

## Tips for Best Results

1. **Use on Liquid Stocks**: Works best on high-volume stocks
2. **Trending Markets**: Higher success in trending conditions
3. **Avoid News Events**: Skip trading during major announcements
4. **Backtest First**: Always backtest before live trading
5. **Monitor Confluence Scores**: Higher scores = higher probability
6. **Respect Stop Losses**: Never override the stop loss
7. **Take Partial Profits**: Consider booking 50% at 1:1 and trailing rest

## Customization

You can adjust the strategy by modifying:

### In `best_performance_bot.py`:
- `min_confluence_score`: Increase for fewer, higher-quality trades
- `risk_reward_ratio`: Adjust based on market conditions
- Indicator periods: Fine-tune based on timeframe

### In `config.py`:
- `SYMBOLS`: Add/remove stocks to scan
- `RISK_PER_TRADE`: Adjust based on risk appetite
- Indicator parameters: Customize technical settings

## Disclaimer

This bot is for educational and research purposes. Always:
- Test thoroughly before live trading
- Start with small capital
- Understand the risks involved
- Monitor trades actively
- Use proper risk management

Past performance does not guarantee future results.

## Support

For questions or issues, refer to the code comments or modify parameters in `config.py`.
