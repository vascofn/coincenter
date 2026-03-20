# CoinCenter – Distributed Asset Trading Platform

CoinCenter is a distributed system inspired by cryptocurrency trading platforms, allowing users to manage and trade digital assets in a secure and scalable environment. The system supports two types of clients: managers, who can create and manage assets, and users, who can buy, sell, and track their asset holdings and account balance.

The platform is implemented as a web-based application using a RESTful architecture, with a Python Flask server connected to a SQLite database for persistent storage. Clients interact with the system through HTTP requests, enabling operations such as asset management, transactions, deposits, and withdrawals.

To ensure robustness and real-world applicability, the system includes secure communication using SSL/TLS, concurrent client support, structured data exchange, and event notification mechanisms using Apache ZooKeeper.
