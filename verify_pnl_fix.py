"""
Script to verify and recalculate P&L for trades with potential partial exit issues
"""
import pandas as pd
import os
from datetime import datetime

# List of trade log files to check
log_files = [
    'logs/Trade_Log_210126.csv',
    'logs/Trade_Log_200126.csv',
    'logs/Trade_Log_190126.csv',
    'logs/Trade_Log_160126.csv',
]

print("="*80)
print("P&L VERIFICATION - CHECKING FOR ZERO P&L TRADES")
print("="*80)
print()

total_affected = 0
all_zero_pnl_trades = []

for log_file in log_files:
    if not os.path.exists(log_file):
        continue
    
    df = pd.read_csv(log_file)
    
    # Find trades with zero P&L
    zero_pnl = df[df['pnl'] == 0].copy()
    
    if len(zero_pnl) > 0:
        print(f"📋 {log_file}")
        print(f"   Found {len(zero_pnl)} trade(s) with ZERO P&L")
        print()
        
        for idx, trade in zero_pnl.iterrows():
            total_affected += 1
            
            symbol = trade['symbol']
            trade_type = trade['type']
            entry = trade['entry_price']
            exit_price = trade['exit_price']
            qty = trade['quantity']
            exit_reason = trade['exit_reason']
            
            print(f"   Trade #{total_affected}: {symbol} ({trade_type})")
            print(f"      Entry: ₹{entry:.2f} | Exit: ₹{exit_price:.2f} | Qty: {qty}")
            print(f"      Exit Reason: {exit_reason}")
            print(f"      Current P&L: ₹{trade['pnl']:.2f}")
            
            # Check if this could be a partial exit case
            if entry == exit_price:
                print(f"      ⚠️  POSSIBLE PARTIAL EXIT CASE:")
                print(f"          Entry = Exit price suggests breakeven stop loss hit")
                print(f"          Partial profit may have been lost in calculation!")
            
            print()
            
            all_zero_pnl_trades.append({
                'file': log_file,
                'symbol': symbol,
                'type': trade_type,
                'entry_price': entry,
                'exit_price': exit_price,
                'quantity': qty,
                'exit_reason': exit_reason,
                'current_pnl': trade['pnl']
            })

print("="*80)
print("SUMMARY")
print("="*80)
print(f"Total trades with ZERO P&L: {total_affected}")
print()

if total_affected > 0:
    print("⚠️  IMPACT:")
    print("   These trades may have had partial profits that were not recorded")
    print("   due to the bug in the P&L calculation (wrong flag name)")
    print()
    print("✅ FIX APPLIED:")
    print("   - Changed 'partial_booked' to 'partial_50_booked' in close_position()")
    print("   - Added original_quantity tracking")
    print("   - Fixed P&L percentage calculation")
    print()
    print("📊 RECOMMENDATION:")
    print("   Review position logs to determine actual partial profits for these trades")
    print()
    
    # Try to find corresponding position logs
    print("🔍 Checking Position Logs for Partial Exit Evidence...")
    print()
    
    for trade in all_zero_pnl_trades:
        # Extract date from filename
        date_str = trade['file'].split('_')[-1].replace('.csv', '')
        pos_log_file = f"logs/Positions_Log_{date_str}.csv"
        
        if os.path.exists(pos_log_file):
            pos_df = pd.read_csv(pos_log_file)
            symbol_positions = pos_df[pos_df['symbol'] == trade['symbol']]
            
            if len(symbol_positions) > 0:
                print(f"   {trade['symbol']} - Found {len(symbol_positions)} position log entries")
                # Check if any show partial quantities
                if 'quantity' in symbol_positions.columns:
                    quantities = symbol_positions['quantity'].unique()
                    if len(quantities) > 1:
                        print(f"      ✓ Multiple quantities detected: {quantities}")
                        print(f"        This suggests partial exit occurred!")
else:
    print("✅ No zero P&L trades found in recent logs")

print()
print("="*80)
print("Script completed at:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
print("="*80)
