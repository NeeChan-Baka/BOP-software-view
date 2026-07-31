"""
Simple API server for ERP Dashboard - hosts on Render/Railway for free.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import os
import sqlitecloud
from datetime import datetime

app = FastAPI(title="ERP Dashboard API", version="1.0")

# Enable CORS for GitHub Pages
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For GitHub Pages, restrict to your domain later
    allow_methods=["*"],
    allow_headers=["*"],
)

SQLITE_CLOUD_URL = os.environ.get("SQLITE_CLOUD_URL", "sqlitecloud://cjja8z6pvz.g4.sqlite.cloud:8860/cool-depot.sqlite?apikey=bmJZ0l1RTFCoxS0Au17c0iofzZmrDn2Db94v0YtV9Uw")

def query(sql: str) -> list:
    """Execute a query and return results as list of dicts."""
    conn = sqlitecloud.connect(SQLITE_CLOUD_URL)
    cursor = conn.execute(sql)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description] if cursor.description else []
    return [dict(zip(columns, row)) for row in rows]

@app.get("/")
def root():
    return {"status": "ERP Dashboard API is running", "version": "1.0"}

@app.get("/api/dashboard")
def get_dashboard():
    """Get all dashboard data."""
    try:
        # Today's sales
        today = datetime.now().strftime("%Y-%m-%d")
        sales_today = query(f"""
            SELECT COALESCE(SUM(total_amount), 0) as total, COUNT(*) as count
            FROM sales_invoices 
            WHERE date(invoice_date) = date('{today}') AND status != 'CANCELLED'
        """)
        
        # Today's purchases
        purchases_today = query(f"""
            SELECT COALESCE(SUM(total_amount), 0) as total, COUNT(*) as count
            FROM purchase_invoices 
            WHERE date(invoice_date) = date('{today}') AND status != 'CANCELLED'
        """)
        
        # Cash balance
        cash = query("""
            SELECT COALESCE(SUM(debit - credit), 0) as balance
            FROM journal_entry_lines jel
            JOIN journal_entries je ON je.id = jel.journal_entry_id
            JOIN accounts a ON a.id = jel.account_id
            WHERE a.account_code = '1000' AND je.is_posted = 1
        """)
        
        # Bank balance
        bank = query("""
            SELECT COALESCE(SUM(debit - credit), 0) as balance
            FROM journal_entry_lines jel
            JOIN journal_entries je ON je.id = jel.journal_entry_id
            JOIN accounts a ON a.id = jel.account_id
            WHERE a.account_code = '1010' AND je.is_posted = 1
        """)
        
        # Revenue
        revenue = query("""
            SELECT COALESCE(SUM(debit), 0) as total
            FROM journal_entry_lines jel
            JOIN journal_entries je ON je.id = jel.journal_entry_id
            JOIN accounts a ON a.id = jel.account_id
            WHERE a.account_type = 'REVENUE' AND je.is_posted = 1
        """)
        
        # Total items
        items = query("SELECT COUNT(*) as count FROM items WHERE is_active = 1")
        
        # Inventory value
        inventory = query("""
            SELECT COALESCE(SUM(quantity_in_stock * purchase_price), 0) as value
            FROM stock_batches WHERE is_active = 1
        """)
        
        # Parties
        parties = query("SELECT code, name, party_type, credit_limit, is_active FROM parties WHERE is_active = 1 ORDER BY name LIMIT 20")
        
        # Accounts
        accounts = query("SELECT account_code, account_name, account_type, opening_balance FROM accounts WHERE is_active = 1 ORDER BY account_code LIMIT 30")
        
        return {
            "success": True,
            "data": {
                "today": {
                    "sales_total": sales_today[0]["total"] if sales_today else 0,
                    "sales_count": sales_today[0]["count"] if sales_today else 0,
                    "purchases_total": purchases_today[0]["total"] if purchases_today else 0,
                    "purchases_count": purchases_today[0]["count"] if purchases_today else 0,
                },
                "balances": {
                    "cash": cash[0]["balance"] if cash else 0,
                    "bank": bank[0]["balance"] if bank else 0,
                    "inventory": inventory[0]["value"] if inventory else 0,
                },
                "revenue": revenue[0]["total"] if revenue else 0,
                "total_items": items[0]["count"] if items else 0,
                "parties": parties,
                "accounts": accounts,
                "timestamp": datetime.now().isoformat()
            }
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})

@app.get("/api/accounts")
def get_accounts():
    """Get chart of accounts."""
    try:
        accounts = query("SELECT account_code, account_name, account_type, opening_balance, is_active FROM accounts WHERE is_active = 1 ORDER BY account_code")
        return {"success": True, "data": accounts}
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})

@app.get("/api/parties")
def get_parties():
    """Get all parties."""
    try:
        parties = query("SELECT code, name, party_type, credit_limit, is_active FROM parties WHERE is_active = 1 ORDER BY name")
        return {"success": True, "data": parties}
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})