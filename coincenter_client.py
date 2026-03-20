import requests, sys, readline
from datetime import datetime
from kazoo.client import KazooClient

SERVER_URL = "https://localhost:5000"

zk = KazooClient(hosts="127.0.0.1:2181")
zk.start()

client_id = None 


def watch_assets(children):
    if client_id not in (None, 0) and len(children) > 0:
        current_input = readline.get_line_buffer()
        sys.stdout.write("\r" + " " * (len(current_input) + 2) + "\r")  # limpa a linha atual
        last = children[-1]
        
        print("\n[NOTIFICATION] New asset available:")
        print(f"  - {last}")
        
        sys.stdout.write(f"> {current_input}")
        sys.stdout.flush()

zk.ChildrenWatch("/assets", watch_assets)

def secure_request(method, endpoint, **kwargs):
    url = f"{SERVER_URL}{endpoint}"
    return requests.request(
        method,
        url,
        verify="certs/ca.pem",
        cert=("certs/client.crt", "certs/client.key"),
        **kwargs
    )


def login():
    global client_id
    id_is_valid = False
    cid = None
    print("\n=== CoinCenter ===")
    while not id_is_valid:
        raw = input("Insert your client ID.\nIf you do not have one insert 'new' and one will be generated for you or 'STOP' to stop the program: ").strip()
        try:
            if raw.upper() != "NEW" or raw.upper() != "STOP":
                if raw.upper() == "STOP":
                    print("Stopping the program.")
                    sys.exit(0)
                cid = int(raw)
            id_is_valid = True
        except ValueError:
            print("Invalid ID. The ID has to be an integer or 'new' if you do not have one")
            

    is_manager = (cid == 0)

    try:
        resp = secure_request("POST", "/login", json={"is_manager": is_manager, "client_id": cid})
        resp.raise_for_status()
        data = resp.json()
        client_id = data["client_id"]
        if cid != client_id and cid != None:
            print(f"ID {cid} does not exist. ID {client_id} has been assigned to you")
        elif cid == None:
            print(f"ID {client_id} has been assigned to you")
        print(f"Successful login. Your client ID: {client_id}")
        
    except requests.RequestException as e:
        print(f"[ERRO] Falha no login: {e}")

def user_info():
    try:
        resp = secure_request("GET", "/user", params={"client_id": client_id})
        resp.raise_for_status()
        data = resp.json()
        print(f"Balance: {data['balance']:.2f} €")
        print("Assets:")
        for asset in data['assets']:
            sym = asset['asset_symbol']
            qty = asset['quantity']
            price = asset['price']
            print(f"  - {sym}: {qty} unitys @ {price:.2f} €/unity")
    except requests.RequestException as e:
        print(f"[ERROR] Failed to get the data: {e}")

def buy_asset(symbol, quantity):
    try:
        data = {
            "client_id": client_id,
            "symbol": symbol,
            "quantity": int(quantity)
        }
        resp = secure_request("POST", "/buy", json=data)
        resp.raise_for_status()
        print("Successful BUY")
    except requests.HTTPError as e:
        try:
            error_msg = e.response.json().get("error", "Failed to buy asset.")
            print(f"[ERROR] {error_msg}")
        except Exception:
            print(f"[ERROR] Buy failed: {e}")

    except ValueError as e:
        print(f"[ERROR] Invalid quantity: {e}")

def sell_asset(symbol, quantity):
    try:
        data = {
            "client_id": client_id,
            "symbol": symbol,
            "quantity": int(quantity)
        }
        resp = secure_request("POST", "/sell", json=data)
        resp.raise_for_status()
        print("Successful SELL")
    except requests.HTTPError as e:
        try:
            error_msg = e.response.json().get("error", "Failed to sell asset.")
            print(f"[ERROR] {error_msg}")
        except Exception:
            print(f"[ERROR] Sell failed: {e}")


def show_assets(symbols: list):
    try:
        resp = secure_request("GET", "/assetset", params={"symbols": ",".join(symbols)})
        resp.raise_for_status()
        data = resp.json()
        print("Selected assets:")
        for asset in data["assets"]:
            symbol = asset.get("asset_symbol", "N/A")
            if "error" in asset:
                print(f"  - {symbol}: [ERRO] {asset['error']}")
            else:
                name = asset.get("asset_name")
                price = asset.get("price")
                qty = asset.get("available_quantity")
                print(f"  - {symbol} ({name}): {qty} available @ {price} €")
    except requests.RequestException as e:
        print(f"[ERROR] Failed to get the assets: {e}")

def show_transactions(start, end):
    def is_valid_datetime(dt_str):
        try:
            datetime.strptime(dt_str.strip(), "%Y-%m-%d %H:%M:%S")
            return True
        except ValueError:
            return False

    if not is_valid_datetime(start) or not is_valid_datetime(end):
        print("[ERROR] Invalid data format. Use: YYYY-MM-DD HH:MM:SS")
        return

    try:
        params = {"start": start.strip(), "end": end.strip()}
        resp = secure_request("GET", "/transactions", params=params)
        resp.raise_for_status()
        data = resp.json()
        print("Tansactions found:")
        for tx in data["transactions"]:
            print(f"[{tx['timestamp']}] Client {tx['client_id']} {tx['type']} {tx['quantity']} {tx['asset_symbol']} a {tx['price']} €")
    except requests.HTTPError:
        try:
            error = resp.json()
            print(f"[ERROR] {error.get('error', 'Server unknown error')}")
        except Exception:
            print("[ERROR] Failed to get get the treansactions (HTTP error).")
    except Exception as e:
        print(f"[ERROR] {e}")



def deposit(amount):
    try:
        data = {
            "client_id": client_id,
            "amount": float(amount)
        }
        resp = secure_request("POST", "/deposit", json=data)
        resp.raise_for_status()
        print("Successful deposit")
    except requests.RequestException as e:
        print(f"[ERROR] Deposit failed: {e}")
    except ValueError:
        print("[ERROR] Invalid value to deposit")

def withdraw(amount):
    try:
        data = {
            "client_id": client_id,
            "amount": float(amount)
        }
        resp = secure_request("POST", "/withdraw", json=data)
        resp.raise_for_status()
        print("Successful withdraw")
    except requests.HTTPError as e:
        try:
            error_msg = e.response.json().get("error", "Erro no levantamento.")
            print(f"[ERRO] {error_msg}")
        except Exception:
            print(f"[ERRO] Levantamento falhou: {e}")
    except ValueError:
        print("[ERROR] Invalid value to withdraw")

def show_or_create_asset(symbol):
    try:
        resp = secure_request("GET", "/asset", params={"symbol": symbol})
        if resp.status_code == 200:
            data = resp.json()
            print(f" Symbol: {symbol}")
            print(f"   Name: {data['asset_name']}")
            print(f"  Price: {data['price']} €")
            print(f" Supply: {data['available_quantity']}")
        elif resp.status_code == 404:
            # ativo não existe
            if client_id == 0:
                correct_input = False
                while not correct_input:
                    ipt = input(f"The asset'{symbol}' does not exist. Do you want to add it?(y/n): ")
                    if ipt.lower().strip() in ("y", "n"):
                        correct_input = True
                        if ipt.lower() == "y": 
                            name = input("Name: ").strip()
                            while True:
                                try:
                                    price = float(input("Unity price (€): ").strip())
                                    break
                                except ValueError:
                                    print("[ERROR] Enter a valid number for the price.")

                            while True:
                                try:
                                    qty = float(input("Quantity: ").strip())
                                    break
                                except ValueError:
                                    print("[ERROR] Please enter a valid number for the quantity.")

                            data = {
                                "symbol": symbol,
                                "name": name,
                                "price": float(price),
                                "quantity": int(qty)
                            }
                            post_resp = secure_request("POST", "/asset", json=data)
                            post_resp.raise_for_status()    
                            print(f"Asset '{symbol}' successfully added.")
                    else:
                        print("[ERROR] Invalid input. Please enter 'y' or 'n'.")
            else:
                print(f"[ERROR] The asset '{symbol}' does not exist.")
        else:
            print(f"[ERROR] Error obtaining the asset: {resp.status_code}")
    except requests.RequestException as e:
        print(f"[ERROR] Failed to communicate with the server: {e}")



def main():
    try:
        while True:
            login()
            
            while True:
                print("\n=== CoinCenter ===")
                print("- ASSET; symbol")
                print("- ASSETSET; symbol1; symbol2; ...")

                if client_id == 0:
                    print("- TRANSACTIONS; yyyy-mm-dd hh:mm:ss; yyyy-mm-dd hh:mm:ss") #inicio e fim
                    print("- EXIT")
                else:
                    print("- USER")
                    print("- BUY; symbol; quantity")
                    print("- SELL; symbol; quantity")
                    print("- DEPOSIT; amount")
                    print("- WITHDRAW; amount")
                    print("- EXIT")
                cmd_total = input("> ").strip().upper()
                parts = cmd_total.split(";")
                cmd = parts[0]        
                if client_id == 0:
                    if cmd == "TRANSACTIONS" and len(parts) == 3:
                        show_transactions(parts[1], parts[2])
                    elif cmd == "ASSET" and len(parts) == 2:
                        show_or_create_asset(parts[1])
                    elif cmd == "ASSETSET" and len(parts) > 2:
                        assets_list = []
                        for asset in parts[1:]:
                            assets_list.append(asset)
                        show_assets(assets_list)
                    elif cmd == "EXIT" and len(parts) == 1:
                        print("Saindo.")
                        break
                    else:
                        print("Command not recognized.")
                else:
                    if cmd == "USER" and len(parts) == 1:
                        user_info()
                    elif cmd == "BUY" and len(parts) == 3:
                        try:
                            if float(parts[2]) <= 0:
                                print("[ERROR] Quantity must be a positive number.")
                            else:
                                buy_asset(parts[1], parts[2])
                        except ValueError:
                            print("[ERROR] Invalid quantity. It must be positive a number.")
                    elif cmd == "SELL" and len(parts) == 3:
                        try:
                            if float(parts[2]) <= 0:
                                print("[ERROR] Quantity must be a positive number.")
                            else:
                                sell_asset(parts[1], parts[2])
                        except ValueError:
                            print("[ERROR] Invalid quantity. It must be positive a number.")
                    elif cmd == "DEPOSIT" and len(parts) == 2:
                        try:
                            if float(parts[1]) <= 0:
                                print("[ERROR] Deposit amount must be a positive number.")
                            else:
                                deposit(parts[1])
                        except ValueError:
                            print("[ERROR] Invalid deposit amount. It must be a positive number.")
                    elif cmd == "WITHDRAW" and len(parts) == 2:
                        try:
                            if float(parts[1]) <= 0:
                                print("[ERROR] Withdraw amount must be a positive number.")
                            else:
                                withdraw(parts[1])
                        except ValueError:
                            print("[ERROR] Invalid withdraw amount. It must be a positive number.")
                    elif cmd == "ASSET" and len(parts) == 2:
                        show_or_create_asset(parts[1])
                    elif cmd == "ASSETSET" and len(parts) > 2:
                        assets_list = []
                        for asset in parts[1:]:
                            assets_list.append(asset)
                        show_assets(assets_list)
                    elif cmd == "EXIT" and len(parts) == 1:
                        print("Logged-out")
                        break
                    else:
                        print("Comamand not recognized.")
    finally:
        zk.stop()
        zk.close()


if __name__ == "__main__":
    main()
