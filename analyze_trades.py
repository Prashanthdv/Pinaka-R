import pandas as pd
import json
from datetime import datetime

# Read the trade log
df = pd.read_csv('logs/Trade_Log_020126.csv')

# Parse timestamps (handle mixed formats)
df['entry_time'] = pd.to_datetime(df['entry_time'], format='mixed')
df['exit_time'] = pd.to_datetime(df['exit_time'], format='mixed')

# Calculate trade duration
df['duration_minutes'] = (df['exit_time'] - df['entry_time']).dt.total_seconds() / 60

# Extract hour from entry time
df['entry_hour'] = df['entry_time'].dt.hour
df['entry_minute'] = df['entry_time'].dt.minute

# Categorize trades
df['result'] = df['pnl'].apply(lambda x: 'WIN' if x > 0 else 'LOSS')

# Deep Analysis
print('='*80)
print('DEEP DIVE ANALYSIS - WINNING vs LOSING PATTERNS')
print('='*80)

print('\n1. OVERALL STATISTICS')
print('-'*80)
wins = df[df['result'] == 'WIN']
losses = df[df['result'] == 'LOSS']
print(f'Total Trades: {len(df)}')
print(f'Winning Trades: {len(wins)} ({len(wins)/len(df)*100:.1f}%)')
print(f'Losing Trades: {len(losses)} ({len(losses)/len(df)*100:.1f}%)')
print(f'Total P&L: Rs.{df["pnl"].sum():.2f}')
print(f'Avg Win: Rs.{wins["pnl"].mean():.2f}')
print(f'Avg Loss: Rs.{losses["pnl"].mean():.2f}')
print(f'Win/Loss Ratio: {abs(wins["pnl"].mean() / losses["pnl"].mean()):.2f}:1')

print('\n2. STOCK-SPECIFIC PERFORMANCE')
print('-'*80)
stock_perf = df.groupby('symbol').agg({
    'pnl': ['sum', 'count', 'mean'],
    'result': lambda x: (x == 'WIN').sum()
}).round(2)
stock_perf.columns = ['Total_PnL', 'Trades', 'Avg_PnL', 'Wins']
stock_perf['Win_Rate_%'] = (stock_perf['Wins'] / stock_perf['Trades'] * 100).round(1)
stock_perf = stock_perf.sort_values('Total_PnL', ascending=False)
print(stock_perf.to_string())

print('\n3. EXIT REASON ANALYSIS')
print('-'*80)
exit_analysis = df.groupby(['exit_reason', 'result']).agg({
    'pnl': ['count', 'sum', 'mean']
}).round(2)
print(exit_analysis.to_string())

print('\n4. CONFLUENCE SCORE ANALYSIS')
print('-'*80)
conf_wins = wins['confluence_score'].describe()
conf_losses = losses['confluence_score'].describe()
print('WINNING TRADES - Confluence Scores:')
print(conf_wins.to_string())
print('\nLOSING TRADES - Confluence Scores:')
print(conf_losses.to_string())

print('\n5. TRADE DURATION ANALYSIS')
print('-'*80)
print('WINNING TRADES - Duration (minutes):')
print(wins['duration_minutes'].describe().to_string())
print('\nLOSING TRADES - Duration (minutes):')
print(losses['duration_minutes'].describe().to_string())

print('\n6. ENTRY TIME ANALYSIS')
print('-'*80)
df['entry_time_slot'] = df['entry_hour'].astype(str).str.zfill(2) + ':' + (df['entry_minute'] // 30 * 30).astype(str).str.zfill(2)
time_analysis = df.groupby(['entry_time_slot', 'result']).size().unstack(fill_value=0)
time_analysis['Total'] = time_analysis.sum(axis=1)
if 'WIN' in time_analysis.columns:
    time_analysis['Win_Rate_%'] = (time_analysis['WIN'] / time_analysis['Total'] * 100).round(1)
print(time_analysis.to_string())

print('\n7. TRADE TYPE ANALYSIS (BUY vs SELL)')
print('-'*80)
type_analysis = df.groupby(['type', 'result']).agg({
    'pnl': ['count', 'sum', 'mean']
}).round(2)
print(type_analysis.to_string())

print('\n8. TOP WINNING TRADES')
print('-'*80)
top_wins = wins.nlargest(5, 'pnl')[['symbol', 'type', 'pnl', 'pnl_percent', 'confluence_score', 'duration_minutes', 'exit_reason']]
print(top_wins.to_string())

print('\n9. WORST LOSING TRADES')
print('-'*80)
worst_losses = losses.nsmallest(5, 'pnl')[['symbol', 'type', 'pnl', 'pnl_percent', 'confluence_score', 'duration_minutes', 'exit_reason']]
print(worst_losses.to_string())

print('\n10. CONFLUENCE SCORE BREAKDOWN')
print('-'*80)
for score in sorted(df['confluence_score'].unique()):
    score_trades = df[df['confluence_score'] == score]
    score_wins = len(score_trades[score_trades['result'] == 'WIN'])
    score_total = len(score_trades)
    win_rate = score_wins / score_total * 100 if score_total > 0 else 0
    avg_pnl = score_trades['pnl'].mean()
    print(f'Score {score:.0f}: {score_total} trades, {score_wins} wins ({win_rate:.1f}%), Avg P&L: Rs.{avg_pnl:.2f}')

print('\n' + '='*80)
print('KEY PATTERNS IDENTIFIED')
print('='*80)

# Pattern 1: Best performing stocks
print('\n** PATTERN 1: CONSISTENTLY PROFITABLE STOCKS **')
profitable_stocks = stock_perf[stock_perf['Total_PnL'] > 1000].index.tolist()
print(f'Stocks with >Rs.1000 profit: {", ".join(profitable_stocks)}')

# Pattern 2: High confluence correlation
print('\n** PATTERN 2: CONFLUENCE SCORE IMPACT **')
high_conf = df[df['confluence_score'] >= 85]
low_conf = df[df['confluence_score'] <= 75]
if len(high_conf) > 0:
    high_conf_wr = (high_conf['result'] == 'WIN').sum() / len(high_conf) * 100
    print(f'High Confluence (>=85): Win Rate = {high_conf_wr:.1f}%')
if len(low_conf) > 0:
    low_conf_wr = (low_conf['result'] == 'WIN').sum() / len(low_conf) * 100
    print(f'Low Confluence (<=75): Win Rate = {low_conf_wr:.1f}%')

# Pattern 3: Best time slots
print('\n** PATTERN 3: BEST TRADING TIME SLOTS **')
if 'Win_Rate_%' in time_analysis.columns:
    best_times = time_analysis[time_analysis['Win_Rate_%'] >= 50.0]
    if len(best_times) > 0:
        print('Time slots with >=50% win rate:')
        print(best_times.to_string())
    else:
        print('No time slots with >=50% win rate today')

# Pattern 4: Trade duration patterns
print('\n** PATTERN 4: OPTIMAL TRADE DURATION **')
print(f'Winning trades avg duration: {wins["duration_minutes"].mean():.1f} minutes')
print(f'Losing trades avg duration: {losses["duration_minutes"].mean():.1f} minutes')
if wins["duration_minutes"].mean() < losses["duration_minutes"].mean():
    print('=> Winners close FASTER than losers (Good!)')
else:
    print('=> Winners take LONGER than losers (May need tighter stops)')
