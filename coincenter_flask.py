from flask import Flask, request, jsonify
from coincenter_data import (
    login_client, get_client, get_user_assets,
    deposit_amount, withdraw_amount, add_asset, get_asset_by_symbol,
    buy_asset, sell_asset, get_assetset, get_transactions_between
)
from setup_db import connect_db
import ssl
from kazoo.client import KazooClient

zk = KazooClient(hosts="127.0.0.1:2181")
zk.start()
zk.ensure_path("/assets")

app = Flask(__name__)

@app.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    try:
        cid = int(data.get("client_id", -1)) if data.get("client_id", -1) != None else None
    except (ValueError, TypeError):
        return jsonify({"error": "client_id inválido"}), 400

    real_id = login_client(cid)
    return jsonify({"client_id": real_id}), 200

@app.route("/user", methods=["GET"])
def user_info():
    client_id = request.args.get("client_id", type=int)
    user = get_client(client_id)
    if not user:
        return jsonify({"error": "Client not found"}), 404
    assets = get_user_assets(client_id)
    return jsonify({
        "balance": user["balance"],
        "assets": [dict(row) for row in assets]
    })

@app.route("/asset", methods=["GET", "POST"])
def asset():
    if request.method == "GET":
        symbol = request.args.get("symbol")
        asset = get_asset_by_symbol(symbol)
        if asset:
            return jsonify(dict(asset)), 200
        else:
            return jsonify({"error": "Asset not found"}), 404

    elif request.method == "POST":
        data = request.get_json()
        try:
            add_asset(
                data["symbol"],
                data["name"],
                float(data["price"]),
                int(data["quantity"])
            )

            asset_path = f"/assets/{data['symbol']}"
            zk.create(asset_path, b"new asset", ephemeral=True)

            return jsonify({"status": "success", "message": "Asset created"}), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 400

@app.route("/deposit", methods=["POST"])
def deposit():
    data = request.get_json()
    try:
        client_id = int(data["client_id"])
        amount = float(data["amount"])
        if amount <= 0:
            return jsonify({"error": "Deposit amount must be greater than zero"}), 400
        deposit_amount(client_id, amount)
        return jsonify({"status": "success", "message": "Successful deposit"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/withdraw", methods=["POST"])
def withdraw():
    data = request.get_json()
    try:
        client_id = int(data["client_id"])
        amount = float(data["amount"])
        if amount <= 0:
            return jsonify({"error": "Withdraw amount must be greater than zero"}), 400
        withdraw_amount(client_id, amount)
        return jsonify({"status": "success", "message": "Successful withdraw"}), 200
    except ValueError as e:
        return jsonify({"error": "Withdraw amount must be less or equal to your balance"}), 403
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/buy", methods=["POST"])
def buy():
    data = request.get_json()
    try:
        client_id = int(data["client_id"])
        symbol = data["symbol"]
        quantity = int(data["quantity"])
        buy_asset(client_id, symbol, quantity)
        return jsonify({"status": "success", "message": "Successful buy"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/sell", methods=["POST"])
def sell():
    data = request.get_json()
    try:
        client_id = int(data["client_id"])
        symbol = data["symbol"]
        quantity = int(data["quantity"])
        sell_asset(client_id, symbol, quantity)
        return jsonify({"status": "success", "message": "Successful sell"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/assetset", methods=["GET"])
def assetset():
    try:
        raw = request.args.get("symbols", "")
        symbol_list = [s.strip().upper() for s in raw.split(",") if s.strip()]
        if not symbol_list:
            return jsonify({"error": "No symbols given"}), 400

        assetset = get_assetset(symbol_list)
        return jsonify({"assets": assetset}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/transactions", methods=["GET"])
def transactions():
    try:
        start = request.args.get("start", "").strip()
        end = request.args.get("end", "").strip()

        if not start or not end:
            return jsonify({"error": "Args 'start' and 'end' are mandatory."}), 400

        txs = get_transactions_between(start, end)
        return jsonify({"transactions": txs}), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": "Internal error"}), 500

if __name__ == "__main__":
    connect_db("coincenter.db")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.verify_mode = ssl.CERT_REQUIRED
    context.load_verify_locations(cafile="certs/ca.pem")
    context.load_cert_chain(certfile="certs/server.crt", keyfile="certs/server.key")
    app.run(host="localhost", port=5000, ssl_context=context)