# Email Report Setup Guide

This guide will help you configure email reports for your trading bot. The bot will automatically send a daily report at **3:30 PM** with the Trade_Log_ddmmyy.csv file attached.

## Features

✅ Automated daily email reports at 3:30 PM  
✅ HTML formatted email with trading summary  
✅ Attached CSV files (Trade_Log and Positions_Log)  
✅ Summary statistics (Total Trades, Win Rate, P&L, etc.)  
✅ Works with Gmail and other SMTP providers  

---

## Email Configuration Steps

### 1. Open config.py File

Locate and open the `config.py` file in your workspace.

### 2. Configure Email Settings

Scroll to the bottom of `config.py` and update the email configuration section:

```python
# Email Report Configuration
EMAIL_ENABLED = True  # Set to False to disable email reports
EMAIL_REPORT_TIME = "15:30"  # 3:30 PM (24-hour format)
SMTP_SERVER = "smtp.gmail.com"  # Gmail SMTP server
SMTP_PORT = 587  # TLS port
SENDER_EMAIL = "your.email@gmail.com"  # Your Gmail address
SENDER_PASSWORD = "xxxx xxxx xxxx xxxx"  # Your Gmail App Password (NOT regular password)
RECIPIENT_EMAIL = "recipient@gmail.com"  # Email to receive reports
```

### 3. Gmail App Password Setup (IMPORTANT!)

⚠️ **Do NOT use your regular Gmail password!** You must create an App Password.

#### Steps to Generate Gmail App Password:

1. **Enable 2-Step Verification** (if not already enabled):
   - Go to [Google Account Security](https://myaccount.google.com/security)
   - Click on "2-Step Verification"
   - Follow the steps to enable it

2. **Generate App Password**:
   - Go to [Google App Passwords](https://myaccount.google.com/apppasswords)
   - Sign in if prompted
   - Under "Select app", choose "Mail"
   - Under "Select device", choose "Other (Custom name)"
   - Enter "Trading Bot" as the name
   - Click **Generate**
   - Copy the 16-character password (it will look like: `xxxx xxxx xxxx xxxx`)
   - Paste this password into `SENDER_PASSWORD` in config.py

3. **Remove spaces** from the App Password when pasting:
   ```python
   # If Google shows: abcd efgh ijkl mnop
   # Use in config: "abcdefghijklmnop"
   # OR keep spaces: "abcd efgh ijkl mnop" (both work)
   ```

---

## Configuration Examples

### Example 1: Gmail to Gmail

```python
SENDER_EMAIL = "mybot@gmail.com"
SENDER_PASSWORD = "abcdefghijklmnop"  # App Password from Google
RECIPIENT_EMAIL = "myemail@gmail.com"
```

### Example 2: Gmail to Different Email

```python
SENDER_EMAIL = "tradingbot123@gmail.com"
SENDER_PASSWORD = "abcdefghijklmnop"
RECIPIENT_EMAIL = "john.doe@yahoo.com"  # Can be any email
```

### Example 3: Using Other Email Providers

#### Outlook/Hotmail:
```python
SMTP_SERVER = "smtp-mail.outlook.com"
SMTP_PORT = 587
SENDER_EMAIL = "youremail@outlook.com"
SENDER_PASSWORD = "your-password"
```

#### Yahoo Mail:
```python
SMTP_SERVER = "smtp.mail.yahoo.com"
SMTP_PORT = 587
SENDER_EMAIL = "youremail@yahoo.com"
SENDER_PASSWORD = "your-app-password"
```

---

## Testing Email Configuration

After configuring your email settings, test them before running the bot:

### Method 1: Run Test Script

```powershell
python email_report.py
```

This will send a test email to verify your configuration.

### Method 2: Test from Python Console

```python
from email_report import test_email_configuration
test_email_configuration()
```

---

## Email Report Features

### What's Included in the Email:

1. **Subject Line**: Trading Bot Report - DD MMM YYYY
2. **HTML Body** with:
   - Date
   - Total Trades
   - Winning Trades (green)
   - Losing Trades (red)
   - Win Rate percentage
   - Active Positions count
   - Total P&L (color-coded)
   - Trading mode (Paper/Live)

3. **Attachments**:
   - `Trade_Log_ddmmyy.csv` - All completed trades for the day
   - `Positions_Log_ddmmyy.csv` - Position monitoring log (if available)

### Sample Email Preview:

```
🤖 Trading Bot Daily Report
05 January 2026

📊 Trading Summary
━━━━━━━━━━━━━━━━━━━━━━━━
Total Trades:        12
Winning Trades:      8
Losing Trades:       4
Win Rate:            66.7%
Active Positions:    2
Total P&L:           ₹+12,450.00

📎 Attachments: Trade_Log_050126.csv
```

---

## Scheduling Details

- **Report Time**: 3:30 PM (15:30) by default
- **Frequency**: Once per day
- **Trigger**: Automatic when bot is running
- **Reset**: Daily at midnight

The bot checks every minute if it's time to send the report. Once sent, it won't send again until the next day.

---

## Customization Options

### Change Report Time

To send reports at a different time, modify `EMAIL_REPORT_TIME` in config.py:

```python
EMAIL_REPORT_TIME = "16:00"  # 4:00 PM
EMAIL_REPORT_TIME = "09:00"  # 9:00 AM (next day)
EMAIL_REPORT_TIME = "15:15"  # 3:15 PM
```

### Disable Email Reports

To temporarily disable email reports without removing configuration:

```python
EMAIL_ENABLED = False
```

### Send to Multiple Recipients

To send to multiple email addresses, modify the email_report.py file:

```python
# In config.py, use comma-separated list:
RECIPIENT_EMAIL = "person1@gmail.com, person2@gmail.com, person3@gmail.com"
```

---

## Troubleshooting

### Problem: "Email authentication failed"

**Solutions**:
1. Make sure you're using an **App Password**, not your regular password
2. Verify 2-Step Verification is enabled on your Google Account
3. Check that there are no typos in SENDER_EMAIL or SENDER_PASSWORD
4. Remove any quotes or spaces from the App Password

### Problem: "SMTP connection failed"

**Solutions**:
1. Check your internet connection
2. Verify SMTP_SERVER and SMTP_PORT are correct
3. Make sure your firewall/antivirus isn't blocking port 587
4. Try using port 465 with SSL instead of TLS

### Problem: "No attachment in email"

**Causes**:
- No trades were executed that day (normal behavior)
- Trade log file path is incorrect
- File permissions issue

The email will still be sent with summary statistics even if there's no CSV file.

### Problem: "Email not sending at 3:30 PM"

**Solutions**:
1. Make sure the bot is running at 3:30 PM
2. Check that EMAIL_ENABLED = True in config.py
3. Verify EMAIL_REPORT_TIME = "15:30" in config.py
4. Look for email-related messages in the bot logs

---

## Security Best Practices

1. ✅ **Never share your App Password** with anyone
2. ✅ **Don't commit config.py** with passwords to Git/GitHub
3. ✅ **Revoke App Passwords** you're not using from Google Account settings
4. ✅ **Use a dedicated email** for the bot (optional but recommended)
5. ✅ **Keep SENDER_PASSWORD** in quotes to avoid special character issues

---

## Running the Bot with Email Reports

Once configured, simply run the bot as usual:

```powershell
# Windows
Start_Bot.bat

# Or manually
python scanner.py
```

The bot will:
1. Run during trading hours (9:45 AM - 2:19 PM)
2. Monitor positions until square-off time (3:00 PM)
3. **Send email report at 3:30 PM** ✉️
4. Wait for the next trading day

---

## Support & Additional Help

### View Logs

Email sending activity is logged in the daily log file:

```
logs/bot_log_DD-MM-YYYY.log
```

Look for messages like:
- `📧 Email report time reached. Sending daily report...`
- `✅ Daily report email sent successfully!`
- `❌ Failed to send email: [error message]`

### Manual Email Send

You can also manually send a report at any time:

```python
from email_report import send_daily_report

# Send with default settings (today's logs)
send_daily_report()

# Or specify custom stats
summary = {
    'total_trades': 10,
    'winning_trades': 7,
    'losing_trades': 3,
    'win_rate': 70.0,
    'total_pnl': 5000.0,
    'active_positions': 0
}
send_daily_report(summary_stats=summary)
```

---

## Quick Start Checklist

- [ ] Open config.py
- [ ] Set EMAIL_ENABLED = True
- [ ] Set SENDER_EMAIL to your Gmail address
- [ ] Generate Gmail App Password
- [ ] Set SENDER_PASSWORD to the App Password
- [ ] Set RECIPIENT_EMAIL to where you want reports
- [ ] Run `python email_report.py` to test
- [ ] Start the bot: `python scanner.py`
- [ ] Wait for 3:30 PM or check logs

---

**That's it!** Your trading bot is now configured to send daily email reports at 3:30 PM with the Trade_Log CSV attachment. 📊📧
