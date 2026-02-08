from web3 import Web3

POLYGON_RPC = "https://rpc-mumbai.maticvigil.com"
WALLET = "YOUR_WALLET"
PRIVATE_KEY = "YOUR_PRIVATE_KEY"

w3 = Web3(Web3.HTTPProvider(POLYGON_RPC))

def register_on_chain(content_hash):

    tx = {
        "from": WALLET,
        "to": WALLET,
        "value": 0,
        "data": w3.to_hex(text=content_hash),
        "gas": 200000,
        "nonce": w3.eth.get_transaction_count(WALLET)
    }

    signed = w3.eth.account.sign_transaction(tx, PRIVATE_KEY)
    tx_hash = w3.eth.send_raw_transaction(signed.rawTransaction)

    return w3.to_hex(tx_hash)
