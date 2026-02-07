import pandas as pd
import glob
from datetime import datetime

# Read all trade logs for specified dates
dates = ['120126', '130126', '140126', '160126', '190126', '200126', '210126', '220126', '230126', '270126', '280126']
all_trades = []

for date in dates:
    file_path = f'logs/Trade_Log_{date}.csv'
    try:
        df = pd.read_csv(file_path)
        df['date'] = date
        all_trades.append(df)
        print(f"✓ Loaded {date}: {len(df)} trades")
    except Exception as e:
        print(f"✗ Error loading {date}: {e}")

# Combine all data
df_all = pd.concat(all_trades, ignore_index=True)

print(f"\n{'='*80}")
print(f"CONFLUENCE SCORE ANALYSIS - {len(dates)} DAYS ({len(df_all)} Total Trades)")
print(f"{'='*80}\n")

# Classify trades
df_all['is_winner'] = df_all['pnl'] > 0
df_all['is_loser'] = df_all['pnl'] < 0
df_all['is_breakeven'] = df_all['pnl'] == 0

# Overall statistics
total_trades = len(df_all)
total_winners = df_all['is_winner'].sum()
total_losers = df_all['is_loser'].sum()
total_breakeven = df_all['is_breakeven'].sum()
overall_win_rate = (total_winners / total_trades) * 100 if total_trades > 0 else 0
total_pnl = df_all['pnl'].sum()

print(f"📊 OVERALL STATISTICS")
print(f"   Total Trades: {total_trades}")
print(f"   Winners: {total_winners} ({overall_win_rate:.1f}%)")
print(f"   Losers: {total_losers} ({(total_losers/total_trades)*100:.1f}%)")
print(f"   Breakeven: {total_breakeven}")
print(f"   Total P&L: ₹{total_pnl:+,.2f}")
print(f"   Avg P&L per trade: ₹{total_pnl/total_trades:+,.2f}\n")

# Group by confluence score
confluence_analysis = df_all.groupby('confluence_score').agg({
    'pnl': ['count', 'sum', 'mean'],
    'is_winner': 'sum',
    'is_loser': 'sum'
}).round(2)

confluence_analysis.columns = ['Total_Trades', 'Total_PnL', 'Avg_PnL', 'Winners', 'Losers']
confluence_analysis['Win_Rate_%'] = (confluence_analysis['Winners'] / confluence_analysis['Total_Trades'] * 100).round(1)
confluence_analysis['Avg_Win'] = df_all[df_all['is_winner']].groupby('confluence_score')['pnl'].mean().round(2)
confluence_analysis['Avg_Loss'] = df_all[df_all['is_loser']].groupby('confluence_score')['pnl'].mean().round(2)
confluence_analysis = confluence_analysis.sort_index()

print(f"{'='*100}")
print(f"📈 CONFLUENCE SCORE BREAKDOWN")
print(f"{'='*100}")
print(confluence_analysis.to_string())
print(f"{'='*100}\n")

# Identify best confluence scores
print(f"🎯 TOP PERFORMING CONFLUENCE SCORES (By Win Rate)\n")
top_by_win_rate = confluence_analysis.sort_values('Win_Rate_%', ascending=False).head(10)
for idx, row in top_by_win_rate.iterrows():
    print(f"   Score {idx:.0f}: {row['Win_Rate_%']:.1f}% Win Rate | "
          f"{int(row['Total_Trades'])} trades | "
          f"Avg P&L: ₹{row['Avg_PnL']:+,.2f} | "
          f"Total P&L: ₹{row['Total_PnL']:+,.2f}")

print(f"\n💰 TOP PERFORMING CONFLUENCE SCORES (By Total P&L)\n")
top_by_pnl = confluence_analysis.sort_values('Total_PnL', ascending=False).head(10)
for idx, row in top_by_pnl.iterrows():
    print(f"   Score {idx:.0f}: ₹{row['Total_PnL']:+,.2f} Total P&L | "
          f"{row['Win_Rate_%']:.1f}% Win Rate | "
          f"{int(row['Total_Trades'])} trades | "
          f"Avg: ₹{row['Avg_PnL']:+,.2f}")

# Range analysis
print(f"\n{'='*100}")
print(f"📊 CONFLUENCE SCORE RANGE ANALYSIS")
print(f"{'='*100}\n")

ranges = [
    (70, 74, '70-74'),
    (75, 79, '75-79'),
    (80, 84, '80-84'),
    (85, 89, '85-89'),
    (90, 100, '90-100')
]

range_results = []

for min_score, max_score, label in ranges:
    mask = (df_all['confluence_score'] >= min_score) & (df_all['confluence_score'] <= max_score)
    range_df = df_all[mask]
    
    if len(range_df) > 0:
        range_trades = len(range_df)
        range_winners = range_df['is_winner'].sum()
        range_losers = range_df['is_loser'].sum()
        range_win_rate = (range_winners / range_trades) * 100
        range_total_pnl = range_df['pnl'].sum()
        range_avg_pnl = range_df['pnl'].mean()
        range_avg_win = range_df[range_df['is_winner']]['pnl'].mean() if range_winners > 0 else 0
        range_avg_loss = range_df[range_df['is_loser']]['pnl'].mean() if range_losers > 0 else 0
        
        range_results.append({
            'Range': label,
            'Trades': range_trades,
            'Winners': range_winners,
            'Losers': range_losers,
            'Win_Rate_%': round(range_win_rate, 1),
            'Total_PnL': round(range_total_pnl, 2),
            'Avg_PnL': round(range_avg_pnl, 2),
            'Avg_Win': round(range_avg_win, 2),
            'Avg_Loss': round(range_avg_loss, 2)
        })

range_df_summary = pd.DataFrame(range_results)
print(range_df_summary.to_string(index=False))

print(f"\n{'='*100}")
print(f"🎖️  BEST CONFLUENCE SCORE RANGE")
print(f"{'='*100}\n")

# Find best range by win rate (minimum 5 trades for significance)
best_range = range_df_summary[range_df_summary['Trades'] >= 5].sort_values('Win_Rate_%', ascending=False).iloc[0]
print(f"   ✨ WINNER: {best_range['Range']} Score Range")
print(f"      • Win Rate: {best_range['Win_Rate_%']:.1f}%")
print(f"      • Total Trades: {int(best_range['Trades'])}")
print(f"      • Winners: {int(best_range['Winners'])} | Losers: {int(best_range['Losers'])}")
print(f"      • Total P&L: ₹{best_range['Total_PnL']:+,.2f}")
print(f"      • Average P&L per Trade: ₹{best_range['Avg_PnL']:+,.2f}")
print(f"      • Average Win: ₹{best_range['Avg_Win']:+,.2f}")
print(f"      • Average Loss: ₹{best_range['Avg_Loss']:+,.2f}")

# Exit reason analysis by confluence range
print(f"\n{'='*100}")
print(f"📋 EXIT REASON BREAKDOWN BY CONFLUENCE RANGE")
print(f"{'='*100}\n")

for min_score, max_score, label in ranges:
    mask = (df_all['confluence_score'] >= min_score) & (df_all['confluence_score'] <= max_score)
    range_df = df_all[mask]
    
    if len(range_df) > 0:
        print(f"\n{label} Range ({len(range_df)} trades):")
        exit_breakdown = range_df.groupby('exit_reason').agg({
            'pnl': ['count', 'sum', 'mean']
        }).round(2)
        
        for exit_reason in exit_breakdown.index:
            count = int(exit_breakdown.loc[exit_reason, ('pnl', 'count')])
            total_pnl = exit_breakdown.loc[exit_reason, ('pnl', 'sum')]
            avg_pnl = exit_breakdown.loc[exit_reason, ('pnl', 'mean')]
            pct = (count / len(range_df)) * 100
            print(f"   {exit_reason:20s}: {count:3d} trades ({pct:5.1f}%) | Total: ₹{total_pnl:+8,.2f} | Avg: ₹{avg_pnl:+7,.2f}")

print(f"\n{'='*100}")
print(f"✅ Analysis Complete!")
print(f"{'='*100}\n")
