"""
Quick Analysis Script for Today's Trades (Jan 9, 2026)
"""
import pandas as pd
from datetime import datetime

# Read trade log
trade_log = pd.read_csv('logs/Trade_Log_090126.csv')

print("="*80)
print("TRADE ANALYSIS FOR JANUARY 9, 2026")
print("="*80)

# Overall Statistics
total_trades = len(trade_log)
winning_trades = len(trade_log[trade_log['pnl'] > 0])
losing_trades = len(trade_log[trade_log['pnl'] < 0])
breakeven_trades = len(trade_log[trade_log['pnl'] == 0])

win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
total_pnl = trade_log['pnl'].sum()
avg_win = trade_log[trade_log['pnl'] > 0]['pnl'].mean() if winning_trades > 0 else 0
avg_loss = trade_log[trade_log['pnl'] < 0]['pnl'].mean() if losing_trades > 0 else 0

print(f"\n📊 OVERALL PERFORMANCE")
print(f"Total Trades: {total_trades}")
print(f"Winning Trades: {winning_trades}")
print(f"Losing Trades: {losing_trades}")
print(f"Win Rate: {win_rate:.2f}%")
print(f"Total P&L: ₹{total_pnl:.2f}")
print(f"Average Win: ₹{avg_win:.2f}")
print(f"Average Loss: ₹{avg_loss:.2f}")

# Exit Reason Analysis
print(f"\n📈 EXIT REASON BREAKDOWN")
exit_reasons = trade_log.groupby('exit_reason').agg({
    'pnl': ['count', 'sum', 'mean']
}).round(2)
exit_reasons.columns = ['Count', 'Total P&L', 'Avg P&L']
print(exit_reasons)

# Stock-wise Performance
print(f"\n💼 STOCK-WISE PERFORMANCE")
stock_perf = trade_log.groupby('symbol').agg({
    'pnl': ['sum', 'count']
}).round(2)
stock_perf.columns = ['Total P&L', 'Trades']
stock_perf = stock_perf.sort_values('Total P&L', ascending=False)
print(stock_perf)

# Confluence Score Analysis
print(f"\n🎯 CONFLUENCE SCORE ANALYSIS")
conf_stats = trade_log.groupby('confluence_score').agg({
    'pnl': ['count', 'sum', 'mean']
}).round(2)
conf_stats.columns = ['Count', 'Total P&L', 'Avg P&L']
print(conf_stats)

# Time Analysis
print(f"\n⏰ TIME-BASED ANALYSIS")
trade_log['entry_time'] = pd.to_datetime(trade_log['entry_time'])
trade_log['hour'] = trade_log['entry_time'].dt.hour
hourly_perf = trade_log.groupby('hour').agg({
    'pnl': ['count', 'sum', 'mean']
}).round(2)
hourly_perf.columns = ['Trades', 'Total P&L', 'Avg P&L']
print(hourly_perf)

# Detailed Trade Information
print(f"\n📋 DETAILED TRADE SUMMARY")
for idx, row in trade_log.iterrows():
    status = "✅ WIN" if row['pnl'] > 0 else "❌ LOSS"
    print(f"\n{status} - {row['symbol']} ({row['type']})")
    print(f"  Entry: ₹{row['entry_price']:.2f} | Exit: ₹{row['exit_price']:.2f}")
    print(f"  Quantity: {row['quantity']} | P&L: ₹{row['pnl']:.2f} ({row['pnl_percent']:.2f}%)")
    print(f"  Confluence: {row['confluence_score']} | Exit Reason: {row['exit_reason']}")

print("\n" + "="*80)
print("KEY RECOMMENDATIONS")
print("="*80)

# Generate recommendations based on analysis
recommendations = []

if win_rate < 50:
    recommendations.append("⚠️ Win rate is below 50%. Review entry criteria and confluence thresholds.")

if losing_trades > 0 and abs(avg_loss) > avg_win:
    recommendations.append("⚠️ Average loss exceeds average win. Review stop-loss placement.")

stop_loss_hits = len(trade_log[trade_log['exit_reason'] == 'STOP_LOSS_HIT'])
if stop_loss_hits > winning_trades:
    recommendations.append(f"🔴 High stop-loss hits ({stop_loss_hits}). Consider wider stops (current: {2.5} ATR).")

target_hits = len(trade_log[trade_log['exit_reason'] == 'TARGET_HIT'])
if target_hits > 0:
    recommendations.append(f"✅ {target_hits} target hit(s) - good reward capture!")

eod_exits = len(trade_log[trade_log['exit_reason'] == 'EOD_SQUARE_OFF'])
if eod_exits > 2:
    recommendations.append(f"⏰ {eod_exits} EOD square-offs. Consider earlier entries for better time in trade.")

# Confluence analysis
high_conf = trade_log[trade_log['confluence_score'] >= 85]
low_conf = trade_log[trade_log['confluence_score'] <= 75]

if len(high_conf) > 0:
    high_conf_win_rate = (len(high_conf[high_conf['pnl'] > 0]) / len(high_conf) * 100)
    recommendations.append(f"📊 High confluence (≥85) win rate: {high_conf_win_rate:.1f}%")

if len(low_conf) > 0:
    low_conf_win_rate = (len(low_conf[low_conf['pnl'] > 0]) / len(low_conf) * 100)
    recommendations.append(f"📊 Low confluence (≤75) win rate: {low_conf_win_rate:.1f}%")

for i, rec in enumerate(recommendations, 1):
    print(f"\n{i}. {rec}")

print("\n" + "="*80)
