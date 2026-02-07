"""
5-Day Backtest Analysis (Dec 29 - Jan 2)
Tests the strategy with current optimized parameters
"""

import pandas as pd
import numpy as np
from datetime import datetime
import config
from best_performance_bot import BestPerformanceBot
import os

def run_backtest_for_date_range(data_path, start_date, end_date):
    """Run backtest for multiple days of data"""
    
    print("="*80)
    print(f"BACKTESTING: {start_date} to {end_date}")
    print(f"Configuration: MIN_CONFLUENCE={config.MIN_CONFLUENCE_SCORE}, MAX_CONFLUENCE={config.MAX_CONFLUENCE_SCORE}")
    print(f"ATR_SL={config.ATR_MULTIPLIER_SL}, ATR_TARGET={config.ATR_MULTIPLIER_TARGET}")
    print("="*80)
    
    # Initialize bot
    bot = BestPerformanceBot(
        data_path=data_path,
        risk_reward_ratio=config.RISK_REWARD_RATIO,
        risk_per_trade=config.RISK_PER_TRADE
    )
    
    all_trades = []
    daily_stats = {}
    
    # Symbols to test (use config symbols or subset for faster testing)
    test_symbols = ['RELIANCE', 'TCS', 'HDFCBANK', 'INFY', 'ICICIBANK', 'HINDUNILVR', 
                    'ITC', 'SBIN', 'BHARTIARTL', 'KOTAKBANK', 'LT', 'HCLTECH', 
                    'AXISBANK', 'MARUTI', 'COALINDIA', 'TECHM', 'DIVISLAB', 'ICICIGI',
                    'JINDALSTEL', 'CHOLAFIN', 'GODREJCP', 'SHRIRAMFIN', 'ADANIPOWER',
                    'ATGL', 'EICHERMOT', 'DMART', 'BEL', 'NESTLEIND', 'ACC']
    
    # Process each symbol
    for i, symbol in enumerate(test_symbols, 1):
        try:
            # Load data
            df = bot.load_stock_data(symbol, timeframe='5m')
            
            if df is None or len(df) < 100:
                continue
            
            # Filter to date range
            df['timestamp'] = pd.to_datetime(df['timestamp'], utc=False).dt.tz_localize(None)
            df = df[(df['timestamp'].dt.date >= pd.to_datetime(start_date).date()) &
                   (df['timestamp'].dt.date <= pd.to_datetime(end_date).date())]
            
            if len(df) < 50:
                continue
            
            # Calculate indicators
            df = bot.calculate_indicators(df)
            
            # Generate signals
            df = bot.generate_signals(df)
            
            # Get signals
            signals = df[df['signal'].isin(['BUY', 'SELL'])].copy()
            
            if len(signals) > 0:
                print(f"[{i}/{len(test_symbols)}] {symbol}: {len(signals)} signals")
                
                # Run backtest
                trades, final_capital = bot.backtest(df, config.INITIAL_CAPITAL)
                
                # Add symbol to trades
                for trade in trades:
                    trade['symbol'] = symbol
                    # Track daily stats
                    trade_date = pd.to_datetime(trade['entry_time']).date()
                    if trade_date not in daily_stats:
                        daily_stats[trade_date] = {
                            'trades': 0,
                            'wins': 0,
                            'losses': 0,
                            'pnl': 0
                        }
                    daily_stats[trade_date]['trades'] += 1
                    daily_stats[trade_date]['pnl'] += trade['pnl']
                    if trade['pnl'] > 0:
                        daily_stats[trade_date]['wins'] += 1
                    else:
                        daily_stats[trade_date]['losses'] += 1
                
                all_trades.extend(trades)
                
        except Exception as e:
            print(f"Error processing {symbol}: {str(e)}")
            continue
    
    # Convert to DataFrame for analysis
    if not all_trades:
        print("\n⚠️ No trades generated!")
        return None, None
    
    trades_df = pd.DataFrame(all_trades)
    
    # Analysis
    print("\n" + "="*80)
    print("BACKTEST RESULTS - 5 DAY ANALYSIS")
    print("="*80)
    
    # Overall Statistics
    total_pnl = trades_df['pnl'].sum()
    winning_trades = trades_df[trades_df['pnl'] > 0]
    losing_trades = trades_df[trades_df['pnl'] <= 0]
    
    print(f"\n📊 OVERALL PERFORMANCE:")
    print(f"Total Trades: {len(trades_df)}")
    print(f"Winning Trades: {len(winning_trades)} ({len(winning_trades)/len(trades_df)*100:.1f}%)")
    print(f"Losing Trades: {len(losing_trades)} ({len(losing_trades)/len(trades_df)*100:.1f}%)")
    print(f"Total P&L: ₹{total_pnl:,.2f}")
    print(f"Average Win: ₹{winning_trades['pnl'].mean():.2f}" if len(winning_trades) > 0 else "Average Win: N/A")
    print(f"Average Loss: ₹{losing_trades['pnl'].mean():.2f}" if len(losing_trades) > 0 else "Average Loss: N/A")
    if len(winning_trades) > 0 and len(losing_trades) > 0:
        print(f"Win/Loss Ratio: {abs(winning_trades['pnl'].mean() / losing_trades['pnl'].mean()):.2f}:1")
    print(f"ROI: {(total_pnl / config.INITIAL_CAPITAL) * 100:.2f}%")
    
    # Daily Breakdown
    print(f"\n📅 DAILY BREAKDOWN:")
    for date in sorted(daily_stats.keys()):
        stats = daily_stats[date]
        win_rate = (stats['wins'] / stats['trades'] * 100) if stats['trades'] > 0 else 0
        print(f"{date}: {stats['trades']} trades, {stats['wins']}W/{stats['losses']}L ({win_rate:.1f}%), P&L: ₹{stats['pnl']:+,.2f}")
    
    # Exit Reason Analysis
    print(f"\n📤 EXIT REASON BREAKDOWN:")
    exit_stats = trades_df.groupby('exit_reason').agg({
        'pnl': ['count', 'sum', 'mean']
    }).round(2)
    print(exit_stats)
    
    # Confluence Score Analysis
    print(f"\n🎯 CONFLUENCE SCORE ANALYSIS:")
    trades_df['score_bucket'] = pd.cut(trades_df['confluence_score'], 
                                       bins=[0, 73, 75, 80, 85, 100],
                                       labels=['<73', '73-75', '75-80', '80-85', '>85'])
    score_analysis = trades_df.groupby('score_bucket').agg({
        'pnl': ['count', lambda x: (x > 0).sum(), 'sum', 'mean']
    })
    score_analysis.columns = ['Trades', 'Wins', 'Total_PnL', 'Avg_PnL']
    score_analysis['Win_Rate_%'] = (score_analysis['Wins'] / score_analysis['Trades'] * 100).round(1)
    print(score_analysis)
    
    # Top Performers
    print(f"\n⭐ TOP 10 PERFORMING STOCKS:")
    stock_perf = trades_df.groupby('symbol').agg({
        'pnl': ['sum', 'count', 'mean'],
        'confluence_score': 'mean'
    }).round(2)
    stock_perf.columns = ['Total_PnL', 'Trades', 'Avg_PnL', 'Avg_Confluence']
    top_stocks = stock_perf.sort_values('Total_PnL', ascending=False).head(10)
    print(top_stocks)
    
    # Bottom Performers
    print(f"\n⚠️ WORST 10 PERFORMING STOCKS:")
    worst_stocks = stock_perf.sort_values('Total_PnL', ascending=True).head(10)
    print(worst_stocks)
    
    return trades_df, daily_stats

def generate_recommendations(trades_df):
    """Generate recommendations based on backtest results"""
    
    print("\n" + "="*80)
    print("💡 RECOMMENDATIONS & INSIGHTS")
    print("="*80)
    
    # Win rate by confluence score
    trades_df['result'] = trades_df['pnl'].apply(lambda x: 'WIN' if x > 0 else 'LOSS')
    
    # Best confluence range
    best_score_range = None
    best_win_rate = 0
    
    for lower in range(70, 86, 1):
        for upper in range(lower+1, 91, 1):
            subset = trades_df[(trades_df['confluence_score'] >= lower) & 
                             (trades_df['confluence_score'] <= upper)]
            if len(subset) >= 10:  # Minimum sample size
                win_rate = (subset['pnl'] > 0).sum() / len(subset)
                if win_rate > best_win_rate:
                    best_win_rate = win_rate
                    best_score_range = (lower, upper)
    
    if best_score_range:
        print(f"\n1. OPTIMAL CONFLUENCE SCORE RANGE:")
        print(f"   Range: {best_score_range[0]}-{best_score_range[1]}")
        print(f"   Win Rate: {best_win_rate*100:.1f}%")
        subset = trades_df[(trades_df['confluence_score'] >= best_score_range[0]) & 
                         (trades_df['confluence_score'] <= best_score_range[1])]
        print(f"   Avg P&L: ₹{subset['pnl'].mean():.2f}")
        print(f"   Total Trades: {len(subset)}")
    
    # Best performing stocks
    stock_perf = trades_df.groupby('symbol')['pnl'].agg(['sum', 'count', 'mean'])
    profitable_stocks = stock_perf[stock_perf['sum'] > 500].index.tolist()
    
    print(f"\n2. CONSISTENTLY PROFITABLE STOCKS:")
    print(f"   Stocks with >₹500 profit: {', '.join(profitable_stocks[:10])}")
    
    # Losing stocks to avoid
    losing_stocks = stock_perf[stock_perf['sum'] < -500].index.tolist()
    if losing_stocks:
        print(f"\n3. STOCKS TO BLACKLIST:")
        print(f"   Stocks with <-₹500 loss: {', '.join(losing_stocks[:10])}")
    
    # Win rate analysis
    overall_win_rate = (trades_df['pnl'] > 0).sum() / len(trades_df) * 100
    print(f"\n4. WIN RATE ANALYSIS:")
    print(f"   Current Win Rate: {overall_win_rate:.1f}%")
    print(f"   Target: 50%+ for 2:1 RR strategy")
    if overall_win_rate < 50:
        print(f"   ⚠️ RECOMMENDATION: Increase MIN_CONFLUENCE_SCORE to improve quality")
    else:
        print(f"   ✅ Win rate is acceptable for current risk-reward")
    
    # Average holding time
    trades_df['entry_time'] = pd.to_datetime(trades_df['entry_time'])
    trades_df['exit_time'] = pd.to_datetime(trades_df['exit_time'])
    trades_df['duration_min'] = (trades_df['exit_time'] - trades_df['entry_time']).dt.total_seconds() / 60
    
    win_duration = trades_df[trades_df['pnl'] > 0]['duration_min'].mean()
    loss_duration = trades_df[trades_df['pnl'] <= 0]['duration_min'].mean()
    
    print(f"\n5. TRADE DURATION ANALYSIS:")
    print(f"   Winning trades: {win_duration:.0f} minutes avg")
    print(f"   Losing trades: {loss_duration:.0f} minutes avg")
    if win_duration < loss_duration:
        print(f"   ✅ Winners exit faster than losers (good)")
    else:
        print(f"   ⚠️ Losers exit faster - consider wider stops")
    
    return profitable_stocks, losing_stocks

if __name__ == "__main__":
    # Run backtest for last 5 days
    data_path = r"C:\Users\prash\Copilot Bots\Data\02012026"
    
    trades_df, daily_stats = run_backtest_for_date_range(
        data_path=data_path,
        start_date='2025-12-29',
        end_date='2026-01-02'
    )
    
    if trades_df is not None:
        # Generate recommendations
        profitable_stocks, losing_stocks = generate_recommendations(trades_df)
        
        # Save results
        output_file = 'backtest_5days_results.csv'
        trades_df.to_csv(output_file, index=False)
        print(f"\n💾 Results saved to: {output_file}")
