"""
Comprehensive Trade Log Analysis
Analyzes all trade logs and provides actionable recommendations
"""

import pandas as pd
import glob
import os
from datetime import datetime
import numpy as np


def load_all_trade_logs():
    """Load all trade log CSV files"""
    log_files = glob.glob('logs/Trade_Log_*.csv')
    
    if not log_files:
        print("❌ No trade log files found!")
        return None
    
    all_trades = []
    
    for file in sorted(log_files):
        try:
            df = pd.read_csv(file)
            # Extract date from filename (DDMMYY format)
            date_str = file.split('_')[-1].replace('.csv', '')
            df['trade_date'] = date_str
            all_trades.append(df)
            print(f"✓ Loaded {file}: {len(df)} trades")
        except Exception as e:
            print(f"✗ Error loading {file}: {e}")
    
    if not all_trades:
        return None
    
    combined_df = pd.concat(all_trades, ignore_index=True)
    print(f"\n📊 Total trades loaded: {len(combined_df)} from {len(log_files)} days\n")
    
    return combined_df


def analyze_overall_performance(df):
    """Analyze overall trading performance"""
    print("="*80)
    print("📈 OVERALL PERFORMANCE ANALYSIS")
    print("="*80)
    
    total_trades = len(df)
    winning_trades = len(df[df['pnl'] > 0])
    losing_trades = len(df[df['pnl'] < 0])
    breakeven_trades = len(df[df['pnl'] == 0])
    
    win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
    
    total_pnl = df['pnl'].sum()
    avg_win = df[df['pnl'] > 0]['pnl'].mean() if winning_trades > 0 else 0
    avg_loss = df[df['pnl'] < 0]['pnl'].mean() if losing_trades > 0 else 0
    
    largest_win = df['pnl'].max()
    largest_loss = df['pnl'].min()
    
    avg_pnl_percent = df['pnl_percent'].mean()
    
    # Profit factor
    total_wins = df[df['pnl'] > 0]['pnl'].sum()
    total_losses = abs(df[df['pnl'] < 0]['pnl'].sum())
    profit_factor = total_wins / total_losses if total_losses > 0 else 0
    
    print(f"Total Trades:        {total_trades}")
    print(f"Winning Trades:      {winning_trades} ({win_rate:.1f}%)")
    print(f"Losing Trades:       {losing_trades} ({losing_trades/total_trades*100:.1f}%)")
    print(f"Breakeven Trades:    {breakeven_trades}")
    print()
    print(f"Total P&L:           ₹{total_pnl:,.2f}")
    print(f"Average Win:         ₹{avg_win:,.2f}")
    print(f"Average Loss:        ₹{avg_loss:,.2f}")
    print(f"Largest Win:         ₹{largest_win:,.2f}")
    print(f"Largest Loss:        ₹{largest_loss:,.2f}")
    print()
    print(f"Avg P&L %:           {avg_pnl_percent:.2f}%")
    print(f"Profit Factor:       {profit_factor:.2f}")
    print(f"Expectancy/Trade:    ₹{total_pnl/total_trades:.2f}")
    print()
    
    return {
        'win_rate': win_rate,
        'total_pnl': total_pnl,
        'profit_factor': profit_factor,
        'avg_win': avg_win,
        'avg_loss': avg_loss
    }


def analyze_by_exit_reason(df):
    """Analyze performance by exit reason"""
    print("="*80)
    print("🎯 EXIT REASON ANALYSIS")
    print("="*80)
    
    exit_stats = df.groupby('exit_reason').agg({
        'pnl': ['count', 'sum', 'mean'],
        'pnl_percent': 'mean'
    }).round(2)
    
    print(exit_stats)
    print()
    
    # Detailed breakdown
    for reason in df['exit_reason'].unique():
        reason_df = df[df['exit_reason'] == reason]
        win_rate = len(reason_df[reason_df['pnl'] > 0]) / len(reason_df) * 100
        
        print(f"\n{reason}:")
        print(f"  Count: {len(reason_df)}")
        print(f"  Win Rate: {win_rate:.1f}%")
        print(f"  Avg P&L: ₹{reason_df['pnl'].mean():.2f}")
        print(f"  Total P&L: ₹{reason_df['pnl'].sum():.2f}")
    
    print("\n" + "="*80)


def analyze_by_signal_type(df):
    """Analyze BUY vs SELL performance"""
    print("="*80)
    print("📊 BUY vs SELL SIGNAL ANALYSIS")
    print("="*80)
    
    for signal_type in ['BUY', 'SELL']:
        signal_df = df[df['type'] == signal_type]
        
        if len(signal_df) == 0:
            continue
        
        wins = len(signal_df[signal_df['pnl'] > 0])
        win_rate = wins / len(signal_df) * 100
        
        print(f"\n{signal_type} Signals:")
        print(f"  Total Trades:    {len(signal_df)}")
        print(f"  Winning Trades:  {wins} ({win_rate:.1f}%)")
        print(f"  Total P&L:       ₹{signal_df['pnl'].sum():.2f}")
        print(f"  Avg P&L:         ₹{signal_df['pnl'].mean():.2f}")
        print(f"  Avg P&L %:       {signal_df['pnl_percent'].mean():.2f}%")
    
    print("\n" + "="*80)


def analyze_by_confluence_score(df):
    """Analyze performance by confluence score"""
    print("="*80)
    print("🎯 CONFLUENCE SCORE ANALYSIS")
    print("="*80)
    
    # Create bins for confluence scores
    bins = [0, 75, 80, 85, 90, 100]
    labels = ['<75', '75-80', '80-85', '85-90', '90+']
    
    df['score_bin'] = pd.cut(df['confluence_score'], bins=bins, labels=labels, include_lowest=True)
    
    score_stats = df.groupby('score_bin').agg({
        'pnl': ['count', 'sum', 'mean'],
        'pnl_percent': 'mean'
    }).round(2)
    
    print("\nPerformance by Confluence Score Range:")
    print(score_stats)
    print()
    
    # Detailed breakdown with win rates
    for score_range in labels:
        range_df = df[df['score_bin'] == score_range]
        if len(range_df) == 0:
            continue
        
        wins = len(range_df[range_df['pnl'] > 0])
        win_rate = wins / len(range_df) * 100
        
        print(f"\n{score_range} Score Range:")
        print(f"  Trades: {len(range_df)}")
        print(f"  Win Rate: {win_rate:.1f}%")
        print(f"  Avg P&L: ₹{range_df['pnl'].mean():.2f}")
        print(f"  Total P&L: ₹{range_df['pnl'].sum():.2f}")
    
    print("\n" + "="*80)


def analyze_by_symbol(df):
    """Analyze top performing and worst performing symbols"""
    print("="*80)
    print("📈 SYMBOL PERFORMANCE ANALYSIS")
    print("="*80)
    
    symbol_stats = df.groupby('symbol').agg({
        'pnl': ['count', 'sum', 'mean']
    }).round(2)
    
    symbol_stats.columns = ['Trades', 'Total_PnL', 'Avg_PnL']
    symbol_stats = symbol_stats.sort_values('Total_PnL', ascending=False)
    
    print("\n🏆 TOP 10 PERFORMING SYMBOLS:")
    print(symbol_stats.head(10))
    
    print("\n⚠️ BOTTOM 10 PERFORMING SYMBOLS:")
    print(symbol_stats.tail(10))
    
    print("\n" + "="*80)


def analyze_stop_loss_effectiveness(df):
    """Analyze stop loss hit rate and effectiveness"""
    print("="*80)
    print("🛑 STOP LOSS EFFECTIVENESS ANALYSIS")
    print("="*80)
    
    sl_trades = df[df['exit_reason'] == 'STOP_LOSS_HIT']
    total_trades = len(df)
    sl_rate = len(sl_trades) / total_trades * 100
    
    print(f"\nStop Loss Hit Rate: {sl_rate:.1f}% ({len(sl_trades)}/{total_trades} trades)")
    print(f"Average Loss on SL: ₹{sl_trades['pnl'].mean():.2f}")
    print(f"Total Loss from SL: ₹{sl_trades['pnl'].sum():.2f}")
    
    # Check if stop losses are consistent
    avg_sl_loss_pct = sl_trades['pnl_percent'].mean()
    print(f"Average SL Loss %:  {avg_sl_loss_pct:.2f}%")
    
    # Analyze by signal type
    for signal_type in ['BUY', 'SELL']:
        type_sl = sl_trades[sl_trades['type'] == signal_type]
        if len(type_sl) > 0:
            type_rate = len(type_sl) / len(df[df['type'] == signal_type]) * 100
            print(f"\n{signal_type} SL Hit Rate: {type_rate:.1f}%")
            print(f"{signal_type} Avg SL Loss: ₹{type_sl['pnl'].mean():.2f}")
    
    print("\n" + "="*80)


def analyze_target_effectiveness(df):
    """Analyze target hit rate"""
    print("="*80)
    print("🎯 TARGET HIT EFFECTIVENESS ANALYSIS")
    print("="*80)
    
    target_trades = df[df['exit_reason'] == 'TARGET_HIT']
    trailing_trades = df[df['exit_reason'] == 'TRAILING_STOP_HIT']
    
    total_trades = len(df)
    target_rate = len(target_trades) / total_trades * 100
    trailing_rate = len(trailing_trades) / total_trades * 100
    
    print(f"\nTarget Hit Rate:         {target_rate:.1f}% ({len(target_trades)}/{total_trades} trades)")
    print(f"Trailing Stop Hit Rate:  {trailing_rate:.1f}% ({len(trailing_trades)}/{total_trades} trades)")
    
    if len(target_trades) > 0:
        print(f"\nAverage Profit on Target: ₹{target_trades['pnl'].mean():.2f}")
        print(f"Total Profit from Target: ₹{target_trades['pnl'].sum():.2f}")
        print(f"Average Target %:         {target_trades['pnl_percent'].mean():.2f}%")
    
    if len(trailing_trades) > 0:
        print(f"\nAverage Profit on Trailing: ₹{trailing_trades['pnl'].mean():.2f}")
        print(f"Total Profit from Trailing: ₹{trailing_trades['pnl'].sum():.2f}")
        print(f"Average Trailing %:         {trailing_trades['pnl_percent'].mean():.2f}%")
    
    print("\n" + "="*80)


def analyze_eod_trades(df):
    """Analyze end-of-day square-off performance"""
    print("="*80)
    print("🕐 EOD SQUARE-OFF ANALYSIS")
    print("="*80)
    
    eod_trades = df[df['exit_reason'] == 'EOD_SQUARE_OFF']
    
    if len(eod_trades) == 0:
        print("\nNo EOD square-off trades found.")
        print("="*80)
        return
    
    wins = len(eod_trades[eod_trades['pnl'] > 0])
    losses = len(eod_trades[eod_trades['pnl'] < 0])
    win_rate = wins / len(eod_trades) * 100
    
    print(f"\nEOD Trades:       {len(eod_trades)}")
    print(f"EOD Win Rate:     {win_rate:.1f}% ({wins}W/{losses}L)")
    print(f"EOD Total P&L:    ₹{eod_trades['pnl'].sum():.2f}")
    print(f"EOD Avg P&L:      ₹{eod_trades['pnl'].mean():.2f}")
    print(f"EOD Avg P&L %:    {eod_trades['pnl_percent'].mean():.2f}%")
    
    print("\n" + "="*80)


def generate_recommendations(df, overall_stats):
    """Generate actionable recommendations based on analysis"""
    print("\n" + "="*80)
    print("💡 ACTIONABLE RECOMMENDATIONS")
    print("="*80)
    
    recommendations = []
    
    # 1. Win Rate Analysis
    win_rate = overall_stats['win_rate']
    if win_rate < 50:
        recommendations.append({
            'priority': '🔴 CRITICAL',
            'area': 'Win Rate',
            'issue': f'Win rate is {win_rate:.1f}%, below 50%',
            'recommendation': 'Increase MIN_CONFLUENCE_SCORE from 75 to 80-85. Reduce trade frequency, focus on quality.'
        })
    elif win_rate < 65:
        recommendations.append({
            'priority': '🟡 IMPORTANT',
            'area': 'Win Rate',
            'issue': f'Win rate is {win_rate:.1f}%, below target (65-80%)',
            'recommendation': 'Enable MTF_REQUIRE_ALL_ALIGN = True. Increase MIN_HTF_ADX to 30 for stronger trends.'
        })
    else:
        recommendations.append({
            'priority': '🟢 GOOD',
            'area': 'Win Rate',
            'issue': f'Win rate is {win_rate:.1f}%, within optimal range',
            'recommendation': 'Maintain current confluence thresholds. Consider slight parameter optimization.'
        })
    
    # 2. Stop Loss Analysis
    sl_trades = df[df['exit_reason'] == 'STOP_LOSS_HIT']
    sl_rate = len(sl_trades) / len(df) * 100
    
    if sl_rate > 60:
        recommendations.append({
            'priority': '🔴 CRITICAL',
            'area': 'Stop Loss Hit Rate',
            'issue': f'{sl_rate:.1f}% of trades hitting stop loss (too high)',
            'recommendation': 'WIDEN stops: Increase ATR_MULTIPLIER_SL from 2.5 to 3.0-3.5. Check if ADX filter is working properly.'
        })
    elif sl_rate > 40:
        recommendations.append({
            'priority': '🟡 IMPORTANT',
            'area': 'Stop Loss Hit Rate',
            'issue': f'{sl_rate:.1f}% stop loss hit rate (above optimal)',
            'recommendation': 'Consider increasing ATR_MULTIPLIER_SL to 3.0. Verify trend strength (ADX) before entry.'
        })
    
    # 3. Target Hit Analysis
    target_trades = df[df['exit_reason'] == 'TARGET_HIT']
    target_rate = len(target_trades) / len(df) * 100
    
    if target_rate < 15:
        recommendations.append({
            'priority': '🟡 IMPORTANT',
            'area': 'Target Hit Rate',
            'issue': f'Only {target_rate:.1f}% of trades hitting target',
            'recommendation': 'Reduce ATR_MULTIPLIER_TARGET from 5.0 to 4.0-4.5 for more realistic targets.'
        })
    
    # 4. Confluence Score Analysis
    high_score_trades = df[df['confluence_score'] >= 85]
    if len(high_score_trades) > 0:
        high_score_wr = len(high_score_trades[high_score_trades['pnl'] > 0]) / len(high_score_trades) * 100
        
        if high_score_wr < 50:
            recommendations.append({
                'priority': '🔴 CRITICAL',
                'area': 'High Confluence Scores',
                'issue': f'Scores 85+ have only {high_score_wr:.1f}% win rate (likely overextended)',
                'recommendation': 'REDUCE MAX_CONFLUENCE_SCORE from 95 to 85. High scores indicate overbought/oversold extremes.'
            })
    
    # 5. Signal Type Performance
    buy_trades = df[df['type'] == 'BUY']
    sell_trades = df[df['type'] == 'SELL']
    
    if len(buy_trades) > 0 and len(sell_trades) > 0:
        buy_wr = len(buy_trades[buy_trades['pnl'] > 0]) / len(buy_trades) * 100
        sell_wr = len(sell_trades[sell_trades['pnl'] > 0]) / len(sell_trades) * 100
        
        if abs(buy_wr - sell_wr) > 20:
            better_type = 'BUY' if buy_wr > sell_wr else 'SELL'
            worse_type = 'SELL' if buy_wr > sell_wr else 'BUY'
            recommendations.append({
                'priority': '🟡 IMPORTANT',
                'area': 'Signal Type Imbalance',
                'issue': f'{better_type} signals ({buy_wr if better_type=="BUY" else sell_wr:.1f}%) vastly outperform {worse_type} ({sell_wr if better_type=="BUY" else buy_wr:.1f}%)',
                'recommendation': f'Consider tightening {worse_type} entry criteria or reducing {worse_type} signal generation.'
            })
    
    # 6. EOD Square-Off Analysis
    eod_trades = df[df['exit_reason'] == 'EOD_SQUARE_OFF']
    if len(eod_trades) > 0:
        eod_pnl = eod_trades['pnl'].sum()
        if eod_pnl < -500:
            recommendations.append({
                'priority': '🟡 IMPORTANT',
                'area': 'EOD Square-Off',
                'issue': f'EOD square-offs losing ₹{abs(eod_pnl):.2f} total',
                'recommendation': 'Change TRADING_END_TIME from 11:00 to 13:30 to allow more time for trades to develop. Or reduce late entries.'
            })
    
    # 7. Profit Factor
    profit_factor = overall_stats['profit_factor']
    if profit_factor < 1.0:
        recommendations.append({
            'priority': '🔴 CRITICAL',
            'area': 'Profit Factor',
            'issue': f'Profit factor is {profit_factor:.2f} (losing money overall)',
            'recommendation': 'URGENT: Stop trading, recalibrate. Increase MIN_CONFLUENCE_SCORE to 80+, enable all filters, reduce MAX_TRADES_PER_DAY to 10.'
        })
    elif profit_factor < 1.5:
        recommendations.append({
            'priority': '🟡 IMPORTANT',
            'area': 'Profit Factor',
            'issue': f'Profit factor is {profit_factor:.2f} (below target of 2.0+)',
            'recommendation': 'Reduce trade frequency. Focus on higher confluence scores (78-85 range). Enable trailing stops.'
        })
    
    # 8. Trailing Stop Performance
    trailing_trades = df[df['exit_reason'] == 'TRAILING_STOP_HIT']
    if len(trailing_trades) > 0:
        trailing_avg = trailing_trades['pnl'].mean()
        if trailing_avg > 0:
            recommendations.append({
                'priority': '🟢 GOOD',
                'area': 'Trailing Stops',
                'issue': f'Trailing stops working well (₹{trailing_avg:.2f} avg profit)',
                'recommendation': 'Continue using trailing stops. Consider reducing TRAILING_ACTIVATION_PERCENT to 40% to lock profits earlier.'
            })
    
    # Print recommendations
    for i, rec in enumerate(recommendations, 1):
        print(f"\n{i}. {rec['priority']} - {rec['area']}")
        print(f"   Issue: {rec['issue']}")
        print(f"   📌 Action: {rec['recommendation']}")
    
    print("\n" + "="*80)
    
    # Summary of immediate actions
    print("\n" + "="*80)
    print("🎯 IMMEDIATE ACTIONS TO TAKE")
    print("="*80)
    
    critical_actions = [rec for rec in recommendations if '🔴' in rec['priority']]
    important_actions = [rec for rec in recommendations if '🟡' in rec['priority']]
    
    if critical_actions:
        print("\n🔴 CRITICAL (Do First):")
        for action in critical_actions:
            print(f"   • {action['area']}: {action['recommendation']}")
    
    if important_actions:
        print("\n🟡 IMPORTANT (Do Next):")
        for action in important_actions:
            print(f"   • {action['area']}: {action['recommendation']}")
    
    print("\n" + "="*80)


def main():
    """Main analysis function"""
    print("\n" + "="*80)
    print("📊 PINAKA TRADING BOT - TRADE LOG ANALYSIS")
    print("="*80)
    print(f"Analysis Date: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}")
    print("="*80 + "\n")
    
    # Load data
    df = load_all_trade_logs()
    
    if df is None or len(df) == 0:
        print("❌ No trade data to analyze!")
        return
    
    # Run all analyses
    overall_stats = analyze_overall_performance(df)
    analyze_by_exit_reason(df)
    analyze_by_signal_type(df)
    analyze_by_confluence_score(df)
    analyze_stop_loss_effectiveness(df)
    analyze_target_effectiveness(df)
    analyze_eod_trades(df)
    analyze_by_symbol(df)
    
    # Generate recommendations
    generate_recommendations(df, overall_stats)
    
    print("\n✅ Analysis complete!\n")


if __name__ == "__main__":
    main()
