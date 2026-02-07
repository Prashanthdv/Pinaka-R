import pandas as pd
import numpy as np
from datetime import datetime
import os

# Read all trade logs
trade_files = [
    'logs/Trade_Log_120126.csv',
    'logs/Trade_Log_130126.csv',
    'logs/Trade_Log_140126.csv',
    'logs/Trade_Log_160126.csv'
]

all_trades = []
for file in trade_files:
    if os.path.exists(file):
        df = pd.read_csv(file)
        df['date'] = file.split('_')[-1].replace('.csv', '')
        all_trades.append(df)

# Combine all trades
df_all = pd.concat(all_trades, ignore_index=True)

print("="*80)
print("DETAILED TRADE ANALYSIS - JANUARY 12, 13, 14, 16, 2026")
print("="*80)

# Overall Statistics
print("\n" + "="*80)
print("OVERALL STATISTICS")
print("="*80)
total_trades = len(df_all)
winning_trades = len(df_all[df_all['pnl'] > 0])
losing_trades = len(df_all[df_all['pnl'] < 0])
breakeven_trades = len(df_all[df_all['pnl'] == 0])

win_rate = (winning_trades / total_trades) * 100
total_pnl = df_all['pnl'].sum()
avg_win = df_all[df_all['pnl'] > 0]['pnl'].mean() if winning_trades > 0 else 0
avg_loss = df_all[df_all['pnl'] < 0]['pnl'].mean() if losing_trades > 0 else 0

print(f"Total Trades: {total_trades}")
print(f"Winning Trades: {winning_trades} ({win_rate:.2f}%)")
print(f"Losing Trades: {losing_trades} ({(losing_trades/total_trades)*100:.2f}%)")
print(f"Breakeven Trades: {breakeven_trades}")
print(f"\nTotal P&L: ₹{total_pnl:.2f}")
print(f"Average Win: ₹{avg_win:.2f}")
print(f"Average Loss: ₹{avg_loss:.2f}")
print(f"Risk-Reward Ratio: {abs(avg_win/avg_loss):.2f}" if avg_loss != 0 else "N/A")

# Day-wise Performance
print("\n" + "="*80)
print("DAY-WISE PERFORMANCE")
print("="*80)
for date in sorted(df_all['date'].unique()):
    day_df = df_all[df_all['date'] == date]
    day_total = len(day_df)
    day_wins = len(day_df[day_df['pnl'] > 0])
    day_losses = len(day_df[day_df['pnl'] < 0])
    day_pnl = day_df['pnl'].sum()
    day_winrate = (day_wins/day_total)*100 if day_total > 0 else 0
    
    print(f"\nDate: {date}")
    print(f"  Total: {day_total} | Wins: {day_wins} | Losses: {day_losses} | Win Rate: {day_winrate:.2f}%")
    print(f"  P&L: ₹{day_pnl:.2f}")

# Exit Reason Analysis
print("\n" + "="*80)
print("EXIT REASON ANALYSIS")
print("="*80)
exit_stats = df_all.groupby('exit_reason').agg({
    'pnl': ['count', 'sum', 'mean']
}).round(2)
exit_stats.columns = ['Count', 'Total P&L', 'Avg P&L']
print(exit_stats)

# Failed Trades Analysis - STOP LOSS HITS
print("\n" + "="*80)
print("FAILED TRADES ANALYSIS - STOP LOSS HITS")
print("="*80)
stop_loss_trades = df_all[df_all['exit_reason'] == 'STOP_LOSS_HIT'].copy()
print(f"\nTotal Stop Loss Hits: {len(stop_loss_trades)} out of {total_trades} trades ({len(stop_loss_trades)/total_trades*100:.2f}%)")
print(f"Total Loss from Stop Losses: ₹{stop_loss_trades['pnl'].sum():.2f}")
print(f"Average Loss per Stop Loss: ₹{stop_loss_trades['pnl'].mean():.2f}")

print("\nDetailed Stop Loss Trades:")
print("-"*80)
for idx, row in stop_loss_trades.iterrows():
    print(f"\nDate: {row['date']} | {row['symbol']} | {row['type']}")
    print(f"  Entry: ₹{row['entry_price']:.2f} | Exit: ₹{row['exit_price']:.2f}")
    print(f"  Quantity: {row['quantity']} | P&L: ₹{row['pnl']:.2f} ({row['pnl_percent']:.2f}%)")
    print(f"  Confluence Score: {row['confluence_score']}")
    
    # Calculate holding time
    if pd.notna(row['entry_time']) and pd.notna(row['exit_time']):
        try:
            entry = pd.to_datetime(row['entry_time'])
            exit = pd.to_datetime(row['exit_time'])
            holding_time = (exit - entry).total_seconds() / 60
            print(f"  Holding Time: {holding_time:.1f} minutes")
        except:
            pass

# Trade Type Analysis
print("\n" + "="*80)
print("TRADE TYPE ANALYSIS (BUY vs SELL)")
print("="*80)
type_stats = df_all.groupby('type').agg({
    'pnl': ['count', 'sum', 'mean']
}).round(2)
type_stats.columns = ['Count', 'Total P&L', 'Avg P&L']
print(type_stats)

buy_trades = df_all[df_all['type'] == 'BUY']
sell_trades = df_all[df_all['type'] == 'SELL']

buy_winrate = (len(buy_trades[buy_trades['pnl'] > 0]) / len(buy_trades) * 100) if len(buy_trades) > 0 else 0
sell_winrate = (len(sell_trades[sell_trades['pnl'] > 0]) / len(sell_trades) * 100) if len(sell_trades) > 0 else 0

print(f"\nBUY Trades Win Rate: {buy_winrate:.2f}%")
print(f"SELL Trades Win Rate: {sell_winrate:.2f}%")

# Confluence Score Analysis
print("\n" + "="*80)
print("CONFLUENCE SCORE ANALYSIS")
print("="*80)
confluence_stats = df_all.groupby('confluence_score').agg({
    'pnl': ['count', 'sum', 'mean']
}).round(2)
confluence_stats.columns = ['Count', 'Total P&L', 'Avg P&L']
confluence_stats = confluence_stats.sort_index()
print(confluence_stats)

for score in sorted(df_all['confluence_score'].unique()):
    score_df = df_all[df_all['confluence_score'] == score]
    wins = len(score_df[score_df['pnl'] > 0])
    total = len(score_df)
    winrate = (wins/total)*100 if total > 0 else 0
    print(f"Confluence {score}: Win Rate = {winrate:.2f}%")

# Symbol Performance Analysis
print("\n" + "="*80)
print("SYMBOL PERFORMANCE ANALYSIS")
print("="*80)
symbol_stats = df_all.groupby('symbol').agg({
    'pnl': ['count', 'sum', 'mean']
}).round(2)
symbol_stats.columns = ['Trades', 'Total P&L', 'Avg P&L']
symbol_stats = symbol_stats.sort_values('Total P&L', ascending=False)
print("\nTop 10 Best Performing Symbols:")
print(symbol_stats.head(10))
print("\nTop 10 Worst Performing Symbols:")
print(symbol_stats.tail(10))

# Identify patterns in losing trades
print("\n" + "="*80)
print("PATTERNS IN LOSING TRADES")
print("="*80)
losing_df = df_all[df_all['pnl'] < 0].copy()

print(f"\nTotal Losing Trades: {len(losing_df)}")
print(f"Most Common Exit Reason: {losing_df['exit_reason'].value_counts().index[0]}")
print(f"Most Common Trade Type in Losses: {losing_df['type'].value_counts().index[0]}")

losing_by_confluence = losing_df.groupby('confluence_score').size()
print(f"\nLosing Trades by Confluence Score:")
for score, count in losing_by_confluence.items():
    print(f"  Score {score}: {count} losses")

# Time-based Analysis
print("\n" + "="*80)
print("TIME-BASED ANALYSIS")
print("="*80)
df_all['entry_hour'] = pd.to_datetime(df_all['entry_time']).dt.hour

hour_stats = df_all.groupby('entry_hour').agg({
    'pnl': ['count', 'sum', 'mean']
}).round(2)
hour_stats.columns = ['Trades', 'Total P&L', 'Avg P&L']
print("\nPerformance by Entry Hour:")
print(hour_stats)

# Key Insights and Recommendations
print("\n" + "="*80)
print("KEY INSIGHTS AND RECOMMENDATIONS")
print("="*80)

insights = []

# Win Rate Analysis
if win_rate < 50:
    insights.append(f"❌ CRITICAL: Win rate is {win_rate:.2f}%, significantly below 50%")
else:
    insights.append(f"✓ Win rate is {win_rate:.2f}%")

# Stop Loss Analysis
sl_rate = (len(stop_loss_trades) / total_trades) * 100
if sl_rate > 40:
    insights.append(f"❌ HIGH ALERT: {sl_rate:.2f}% of trades hitting stop loss")

# Risk-Reward Analysis
if avg_loss != 0:
    rr = abs(avg_win/avg_loss)
    if rr < 1.5:
        insights.append(f"❌ Poor Risk-Reward Ratio: {rr:.2f} (should be > 1.5)")
    else:
        insights.append(f"✓ Good Risk-Reward Ratio: {rr:.2f}")

# Confluence Analysis
high_conf_df = df_all[df_all['confluence_score'] >= 85]
low_conf_df = df_all[df_all['confluence_score'] < 85]
if len(high_conf_df) > 0 and len(low_conf_df) > 0:
    high_conf_winrate = (len(high_conf_df[high_conf_df['pnl'] > 0]) / len(high_conf_df)) * 100
    low_conf_winrate = (len(low_conf_df[low_conf_df['pnl'] > 0]) / len(low_conf_df)) * 100
    if high_conf_winrate > low_conf_winrate:
        insights.append(f"✓ Higher confluence scores perform better: {high_conf_winrate:.2f}% vs {low_conf_winrate:.2f}%")
    else:
        insights.append(f"⚠ Confluence scores may need recalibration")

# Trade Type Analysis
if len(buy_trades) > 0 and len(sell_trades) > 0:
    if abs(buy_winrate - sell_winrate) > 20:
        better_type = "BUY" if buy_winrate > sell_winrate else "SELL"
        insights.append(f"⚠ Significant difference in performance: {better_type} trades performing better")

print("\nKey Findings:")
for i, insight in enumerate(insights, 1):
    print(f"{i}. {insight}")

print("\n" + "="*80)
print("RECOMMENDATIONS TO IMPROVE WIN RATE")
print("="*80)

recommendations = [
    "1. TIGHTEN ENTRY CRITERIA:",
    "   - Focus on trades with confluence score >= 85",
    "   - Wait for stronger confirmation signals before entry",
    "   - Avoid trading in the first 15-30 minutes (high volatility)",
    "",
    "2. IMPROVE STOP LOSS STRATEGY:",
    "   - Current stop losses are being hit too frequently",
    "   - Consider using ATR-based dynamic stops instead of fixed %",
    "   - Review stop loss placement - may be too tight",
    "",
    "3. BETTER TRADE SELECTION:",
    "   - Analyze which symbols consistently lose and avoid them",
    "   - Focus on symbols with proven track record",
    "   - Consider market conditions before entry",
    "",
    "4. RISK MANAGEMENT:",
    f"   - Current avg loss (₹{avg_loss:.2f}) is close to avg win (₹{avg_win:.2f})",
    "   - Aim for minimum 2:1 reward-to-risk ratio",
    "   - Consider reducing position size on lower confluence trades",
    "",
    "5. TIME-BASED FILTERS:",
    "   - Avoid trading during volatile hours (identified in time analysis)",
    "   - Focus on high-probability time windows",
    "   - Review and avoid end-of-day square-offs with negative P&L",
    "",
    "6. DIRECTIONAL BIAS:",
]

if len(buy_trades) > 0 and len(sell_trades) > 0:
    if buy_winrate > sell_winrate + 10:
        recommendations.append(f"   - Focus more on BUY trades (Win Rate: {buy_winrate:.2f}% vs SELL: {sell_winrate:.2f}%)")
    elif sell_winrate > buy_winrate + 10:
        recommendations.append(f"   - Focus more on SELL trades (Win Rate: {sell_winrate:.2f}% vs BUY: {buy_winrate:.2f}%)")
    else:
        recommendations.append(f"   - Both directions similar, focus on quality over quantity")

recommendations.extend([
    "",
    "7. CONFLUENCE SCORE OPTIMIZATION:",
    "   - Analyze which indicators in confluence are most effective",
    "   - Consider removing or reducing weight of underperforming indicators",
    "   - Increase minimum confluence threshold to 80-85",
    "",
    "8. HOLDING TIME OPTIMIZATION:",
    "   - Analyze if quick exits or longer holds work better",
    "   - Consider time-based trailing stops",
    "   - Review trades that hit stop loss quickly vs. those that held longer",
])

for rec in recommendations:
    print(rec)

print("\n" + "="*80)
print("ANALYSIS COMPLETE")
print("="*80)
