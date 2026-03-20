import sqlite3
from os.path import isfile

DB_NAME = "coincenter.db"

def connect_db(dbname):
    db_is_created = isfile(dbname)
    connection = sqlite3.connect(dbname)
    cursor = connection.cursor()
    
    if not db_is_created:
        cursor.executescript("""
            PRAGMA foreign_keys = ON;

            CREATE TABLE IF NOT EXISTS Clients (
                client_id INTEGER PRIMARY KEY AUTOINCREMENT,
                is_manager BOOLEAN NOT NULL DEFAULT FALSE,
                balance NUMERIC(10, 2) DEFAULT 0.00
            );

            CREATE TABLE IF NOT EXISTS Assets (
                asset_symbol TEXT PRIMARY KEY,
                asset_name TEXT NOT NULL,
                price NUMERIC(10, 2) NOT NULL,
                available_quantity INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ClientAssets (
                client_id INTEGER NOT NULL,
                asset_symbol TEXT NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY (client_id, asset_symbol),
                FOREIGN KEY (client_id) REFERENCES Clients(client_id) ON DELETE CASCADE,
                FOREIGN KEY (asset_symbol) REFERENCES Assets(asset_symbol) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS Transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER NOT NULL,
                asset_symbol TEXT NOT NULL,
                type TEXT NOT NULL CHECK(type IN ('BUY', 'SELL')),
                quantity INTEGER NOT NULL,
                price NUMERIC(10, 2) NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (client_id) REFERENCES Clients(client_id) ON DELETE CASCADE,
                FOREIGN KEY (asset_symbol) REFERENCES Assets(asset_symbol) ON DELETE CASCADE
            );

            INSERT INTO Assets (asset_symbol, asset_name, price, available_quantity) VALUES 
                ('BTC', 'Bitcoin', 10000.00, 1000),
                ('ETH', 'Ethereum', 500.00, 10000),
                ('ADA', 'Cardano', 0.45, 500000),
                ('XRP', 'Ripple', 0.60, 300000),
                ('SOL', 'Solana', 20.00, 150000);

            INSERT INTO Clients (client_id, is_manager) VALUES (0, TRUE);

            INSERT OR IGNORE INTO Clients (client_id, is_manager, balance) VALUES
                (1, FALSE, 15000.00),
                (2, FALSE,  5000.00);

            INSERT OR IGNORE INTO ClientAssets (client_id, asset_symbol, quantity) VALUES
                (1, 'BTC',  2),    
                (1, 'ETH', 10),    
                (2, 'ADA',100),    
                (2, 'SOL', 50);

            INSERT INTO Transactions (client_id, asset_symbol, type, quantity, price, timestamp) VALUES
                (1, 'BTC', 'BUY',  2,   10000.00, '2025-05-01 10:15:00'),  
                (1, 'ETH', 'BUY', 10,     500.00, '2025-05-02 11:20:00'),  
                (2, 'ADA', 'BUY',100,      0.45, '2025-05-03 12:30:00'),  
                (2, 'SOL', 'BUY', 50,     20.00, '2025-05-04 14:00:00'),  
                (1, 'ETH', 'SELL',  5,     520.00, '2025-05-05 15:45:00'); 
        """)
        connection.commit()
    
    return connection, cursor

if __name__ == "__main__":
    connect_db(DB_NAME)