import sqlite3
from datetime import datetime

DB_NAME = "coincenter.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def login_client(client_id):
    with get_connection() as conn:
        cur = conn.cursor()
        if client_id != None:
            cur.execute("SELECT client_id FROM Clients WHERE client_id = ?", (client_id,))
            row = cur.fetchone()
            if row:
                return row["client_id"]

        cur.execute(
            "INSERT INTO Clients (is_manager, balance) VALUES (?, ?)",
            (0, 0.00)
        )
        conn.commit()
        return cur.lastrowid


def get_client(client_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM Clients WHERE client_id = ?", (client_id,))
        return cur.fetchone()

def get_user_assets(client_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT ca.asset_symbol, ca.quantity, a.price, a.asset_name
            FROM ClientAssets ca
            JOIN Assets a ON a.asset_symbol = ca.asset_symbol
            WHERE ca.client_id = ?
        """, (client_id,))
        return cur.fetchall()

def add_asset(symbol, name, price, quantity):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO Assets (asset_symbol, asset_name, price, available_quantity)
            VALUES (?, ?, ?, ?)
        """, (symbol, name, price, quantity))
        conn.commit()

def get_asset_by_symbol(symbol):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM Assets WHERE asset_symbol = ?", (symbol,))
        return cur.fetchone()
    
def get_assetset(symbols):
    assets = []
    with get_connection() as conn:
        cur = conn.cursor()
        for symbol in symbols:
            cur.execute("""
                SELECT asset_symbol, asset_name, price, available_quantity
                FROM Assets WHERE asset_symbol = ?
            """, (symbol,))
            row = cur.fetchone()
            if row:
                assets.append(dict(row))
            else:
                assets.append({
                    "asset_symbol": symbol,
                    "error": "Asset not found"
                })
    return assets


def deposit_amount(client_id, amount):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("UPDATE Clients SET balance = balance + ? WHERE client_id = ?", (amount, client_id))
        conn.commit()

def withdraw_amount(client_id, amount):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT balance FROM Clients WHERE client_id = ?", (client_id,))
        row = cur.fetchone()
        if not row:
            raise Exception("Client not found")
        if row["balance"] < amount:
            raise ValueError("Not enough balance.")
        
        cur.execute("UPDATE Clients SET balance = balance - ? WHERE client_id = ?", (amount, client_id))
        conn.commit()

        

def get_asset_price(symbol):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT price FROM Assets WHERE asset_symbol = ?", (symbol,))
        return cur.fetchone()

def buy_asset(client_id, symbol, quantity):
    with get_connection() as conn:
        cur = conn.cursor()

        cur.execute("SELECT balance FROM Clients WHERE client_id = ?", (client_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError("Client not found")
        balance = row["balance"]

        cur.execute("SELECT price, available_quantity FROM Assets WHERE asset_symbol = ?", (symbol,))
        row = cur.fetchone()
        if not row:
            raise ValueError("Asset not found")
        price = row["price"]
        available_quantity = row["available_quantity"]

        total_cost = price * quantity

        if balance < total_cost:
            raise ValueError("Not enough balance")
        if available_quantity < quantity:
            raise ValueError("Quantidade indisponível para compra.")

        cur.execute(
            "UPDATE Clients SET balance = balance - ? WHERE client_id = ?",
            (total_cost, client_id)
        )

        cur.execute(
            "UPDATE Assets SET available_quantity = available_quantity - ? WHERE asset_symbol = ?",
            (quantity, symbol)
        )

        cur.execute("""
            INSERT INTO ClientAssets (client_id, asset_symbol, quantity)
            VALUES (?, ?, ?)
            ON CONFLICT(client_id, asset_symbol) DO UPDATE SET
                quantity = quantity + excluded.quantity
        """, (client_id, symbol, quantity))

        cur.execute("""
            INSERT INTO Transactions (client_id, asset_symbol, type, quantity, price)
            VALUES (?, ?, 'BUY', ?, ?)
        """, (client_id, symbol, quantity, price))

        conn.commit()

def sell_asset(client_id, symbol, quantity):
    with get_connection() as conn:
        cur = conn.cursor()

        cur.execute("""
            SELECT quantity FROM ClientAssets
            WHERE client_id = ? AND asset_symbol = ?
        """, (client_id, symbol))
        row = cur.fetchone()
        if not row:
            raise ValueError("Client does not own this asset.")
        owned_quantity = row["quantity"]
        if owned_quantity < quantity:
            raise ValueError("Not enough quantity owned to sell.")

        cur.execute("""
            SELECT price FROM Assets WHERE asset_symbol = ?
        """, (symbol,))
        row = cur.fetchone()
        if not row:
            raise ValueError("Ativo não encontrado.")
        price = row["price"]
        total_gain = price * quantity

        cur.execute("""
            UPDATE Clients SET balance = balance + ? WHERE client_id = ?
        """, (total_gain, client_id))

        cur.execute("""
            UPDATE Assets SET available_quantity = available_quantity + ? WHERE asset_symbol = ?
        """, (quantity, symbol))

        if owned_quantity == quantity:
            cur.execute("""
                DELETE FROM ClientAssets WHERE client_id = ? AND asset_symbol = ?
            """, (client_id, symbol))
        else:
            cur.execute("""
                UPDATE ClientAssets SET quantity = quantity - ?
                WHERE client_id = ? AND asset_symbol = ?
            """, (quantity, client_id, symbol))

        cur.execute("""
            INSERT INTO Transactions (client_id, asset_symbol, type, quantity, price)
            VALUES (?, ?, 'SELL', ?, ?)
        """, (client_id, symbol, quantity, price))

        conn.commit()

def get_transactions_between(start_str, end_str):
    try:
        start_dt = datetime.strptime(start_str, "%Y-%m-%d %H:%M:%S")
        end_dt = datetime.strptime(end_str, "%Y-%m-%d %H:%M:%S")
        if start_dt > end_dt:
            position_err = True
            raise ValueError("Start time has to be before end time")
    except ValueError as e:
        if position_err:
            raise ValueError(f"{str(e)}")
        else:
            raise ValueError("Invalid date/time format. Use YYYY-MM-DD HH:MM:SS")        

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT * FROM Transactions
            WHERE timestamp BETWEEN ? AND ?
            ORDER BY timestamp ASC
        """, (start_dt, end_dt))
        return [dict(row) for row in cur.fetchall()]

