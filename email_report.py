"""
Email Report Module for Trading Bot
Sends daily trade reports with CSV attachments
"""

import smtplib
import config
import logging
import os
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

logger = logging.getLogger(__name__)


def send_daily_report(trade_log_file=None, positions_log_file=None, summary_stats=None):
    """
    Send daily trading report via email with CSV attachments
    
    Parameters:
    - trade_log_file: Path to Trade_Log_DDMMYY.csv file
    - positions_log_file: Path to Positions_Log_DDMMYY.csv file (optional)
    - summary_stats: Dictionary with summary statistics (optional)
    """
    
    # Check if email is enabled
    if not config.EMAIL_ENABLED:
        logger.info("📧 Email reporting is disabled in config")
        return False
    
    # Validate email configuration
    if not config.SENDER_EMAIL or not config.SENDER_PASSWORD:
        logger.error("❌ Email configuration incomplete. Set SENDER_EMAIL and SENDER_PASSWORD in config.py")
        return False
    
    if not config.RECIPIENT_EMAIL:
        logger.error("❌ RECIPIENT_EMAIL not set in config.py")
        return False
    
    try:
        # Auto-detect trade log file if not provided
        if trade_log_file is None:
            today = datetime.now().strftime('%d%m%y')
            trade_log_file = os.path.join(os.path.dirname(__file__), 'logs', f'Trade_Log_{today}.csv')
        
        # Check if trade log file exists
        if not os.path.exists(trade_log_file):
            logger.warning(f"⚠️ Trade log file not found: {trade_log_file}")
            logger.info("📧 Sending email without attachment (no trades today)")
        
        # Create email message
        msg = MIMEMultipart()
        msg['From'] = config.SENDER_EMAIL
        # Handle RECIPIENT_EMAIL as either string or list
        recipient_emails = config.RECIPIENT_EMAIL if isinstance(config.RECIPIENT_EMAIL, list) else [config.RECIPIENT_EMAIL]
        msg['To'] = ', '.join(recipient_emails)
        # Add BCC recipients if configured
        if hasattr(config, 'BCC_EMAIL') and config.BCC_EMAIL:
            bcc_emails = config.BCC_EMAIL if isinstance(config.BCC_EMAIL, list) else [config.BCC_EMAIL]
            msg['Bcc'] = ', '.join(bcc_emails)
            # Combine all recipients for sending
            all_recipients = recipient_emails + bcc_emails
        else:
            all_recipients = recipient_emails
        # Create subject with format: Pinaka(R)_Dev_ddmmyyyy
        now = datetime.now()
        msg['Subject'] = f"Pinaka(R)_Dev_{now.strftime('%d%m%Y')}"
        
        # Create email body
        body = create_email_body(summary_stats)
        msg.attach(MIMEText(body, 'html'))
        
        # Attach trade log CSV if it exists
        if os.path.exists(trade_log_file):
            attach_file(msg, trade_log_file)
            logger.info(f"📎 Attached: {os.path.basename(trade_log_file)}")
        
        # Attach positions log if provided and exists
        if positions_log_file and os.path.exists(positions_log_file):
            attach_file(msg, positions_log_file)
            logger.info(f"📎 Attached: {os.path.basename(positions_log_file)}")
        
        # Connect to SMTP server and send email
        logger.info(f"📧 Connecting to {config.SMTP_SERVER}:{config.SMTP_PORT}...")
        server = smtplib.SMTP(config.SMTP_SERVER, config.SMTP_PORT)
        server.starttls()  # Enable TLS encryption
        
        logger.info("🔐 Logging in to email server...")
        server.login(config.SENDER_EMAIL, config.SENDER_PASSWORD)
        
        logger.info(f"📤 Sending email to {', '.join(recipient_emails)}...")
        if hasattr(config, 'BCC_EMAIL') and config.BCC_EMAIL:
            logger.info(f"📤 BCC: {', '.join(bcc_emails)}")
        server.send_message(msg)
        server.quit()
        
        logger.info("✅ Daily report email sent successfully!")
        return True
        
    except smtplib.SMTPAuthenticationError:
        logger.error("❌ Email authentication failed. Check SENDER_EMAIL and SENDER_PASSWORD")
        logger.error("💡 For Gmail, use an App Password (not your regular password)")
        logger.error("   Generate at: https://myaccount.google.com/apppasswords")
        return False
        
    except Exception as e:
        logger.error(f"❌ Failed to send email: {str(e)}")
        return False


def attach_file(msg, filepath):
    """Attach a file to the email message"""
    try:
        with open(filepath, 'rb') as attachment:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(attachment.read())
        
        encoders.encode_base64(part)
        part.add_header(
            'Content-Disposition',
            f'attachment; filename= {os.path.basename(filepath)}'
        )
        msg.attach(part)
        
    except Exception as e:
        logger.error(f"❌ Failed to attach file {filepath}: {str(e)}")


def create_email_body(summary_stats=None):
    """
    Create HTML email body with summary statistics
    
    Parameters:
    - summary_stats: Dictionary with keys like 'total_trades', 'win_rate', 'total_pnl', etc.
    """
    today_str = datetime.now().strftime('%d %B %Y')
    
    # Default values if no stats provided
    if summary_stats is None:
        summary_stats = {
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'win_rate': 0.0,
            'total_pnl': 0.0,
            'active_positions': 0
        }
    
    total_trades = summary_stats.get('total_trades', 0)
    winning_trades = summary_stats.get('winning_trades', 0)
    losing_trades = summary_stats.get('losing_trades', 0)
    win_rate = summary_stats.get('win_rate', 0.0)
    total_pnl = summary_stats.get('total_pnl', 0.0)
    active_positions = summary_stats.get('active_positions', 0)
    
    # Determine P&L color
    pnl_color = '#28a745' if total_pnl > 0 else '#dc3545' if total_pnl < 0 else '#6c757d'
    pnl_symbol = '+' if total_pnl > 0 else ''
    
    # Create HTML body
    html_body = f"""
    <html>
      <head>
        <style>
          body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
          .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
          .header {{ background-color: #007bff; color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0; }}
          .content {{ background-color: #f8f9fa; padding: 20px; border-radius: 0 0 5px 5px; }}
          .stats-table {{ width: 100%; border-collapse: collapse; margin: 20px 0; background-color: white; }}
          .stats-table th, .stats-table td {{ padding: 12px; text-align: left; border-bottom: 1px solid #dee2e6; }}
          .stats-table th {{ background-color: #e9ecef; font-weight: bold; }}
          .pnl {{ font-size: 24px; font-weight: bold; color: {pnl_color}; }}
          .footer {{ margin-top: 20px; padding-top: 20px; border-top: 1px solid #dee2e6; font-size: 12px; color: #6c757d; text-align: center; }}
        </style>
      </head>
      <body>
        <div class="container">
          <div class="header">
            <h2>🤖 Trading Bot Daily Report</h2>
            <p>{today_str}</p>
          </div>
          
          <div class="content">
            <h3>📊 Trading Summary</h3>
            
            <table class="stats-table">
              <tr>
                <th>Metric</th>
                <th>Value</th>
              </tr>
              <tr>
                <td>Total Trades</td>
                <td><strong>{total_trades}</strong></td>
              </tr>
              <tr>
                <td>Winning Trades</td>
                <td style="color: #28a745;"><strong>{winning_trades}</strong></td>
              </tr>
              <tr>
                <td>Losing Trades</td>
                <td style="color: #dc3545;"><strong>{losing_trades}</strong></td>
              </tr>
              <tr>
                <td>Win Rate</td>
                <td><strong>{win_rate:.1f}%</strong></td>
              </tr>
              <tr>
                <td>Active Positions</td>
                <td><strong>{active_positions}</strong></td>
              </tr>
              <tr>
                <td>Total P&L</td>
                <td class="pnl">₹{pnl_symbol}{total_pnl:,.2f}</td>
              </tr>
            </table>
            
            <p><strong>📎 Attachments:</strong> Trade log CSV file is attached (if trades were executed today).</p>
            
            <div class="footer">
              <p>This is an automated report from your trading bot.</p>
              <p>Mode: {'Paper Trading' if config.PAPER_TRADING else 'Live Trading'}</p>
            </div>
          </div>
        </div>
      </body>
    </html>
    """
    
    return html_body


def test_email_configuration():
    """
    Test email configuration by sending a test email
    Returns True if successful, False otherwise
    """
    logger.info("📧 Testing email configuration...")
    
    # Create test stats
    test_stats = {
        'total_trades': 0,
        'winning_trades': 0,
        'losing_trades': 0,
        'win_rate': 0.0,
        'total_pnl': 0.0,
        'active_positions': 0
    }
    
    # Try to send test email
    result = send_daily_report(summary_stats=test_stats)
    
    if result:
        logger.info("✅ Email configuration test successful!")
    else:
        logger.error("❌ Email configuration test failed")
    
    return result


if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    print("="*80)
    print("EMAIL CONFIGURATION TEST")
    print("="*80)
    print()
    
    # Test email configuration
    test_email_configuration()
