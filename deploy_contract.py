from solcx import compile_source, install_solc
from web3 import Web3
import json

# Install Solidity compiler
install_solc("0.8.0")

# Connect to Ganache
web3 = Web3(Web3.HTTPProvider("http://127.0.0.1:8545"))

if not web3.is_connected():
    print("❌ Could not connect to Ganache")
    exit()

print("✅ Connected to Ganache")


# Read Solidity contract
with open("blockchain/LandRegistry.sol", "r") as file:
    contract_source = file.read()


# Compile contract
compiled = compile_source(
    contract_source,
    solc_version="0.8.0"
)

contract_id, contract_interface = compiled.popitem()

bytecode = contract_interface["bin"]
abi = contract_interface["abi"]


# Use first Ganache account
account = web3.eth.accounts[0]

print("Deploying from:", account)


# Create contract
LandRegistry = web3.eth.contract(
    abi=abi,
    bytecode=bytecode
)


# Deploy
transaction_hash = LandRegistry.constructor().transact({
    "from": account
})


print("⏳ Deploying contract...")

transaction_receipt = web3.eth.wait_for_transaction_receipt(
    transaction_hash
)


contract_address = transaction_receipt.contractAddress

print("\n===================================")
print("✅ CONTRACT DEPLOYED SUCCESSFULLY")
print("===================================")

print("Contract Address:")
print(contract_address)

print("\nTransaction Hash:")
print(transaction_hash.hex())


# Save ABI + address
contract_data = {
    "address": contract_address,
    "abi": abi
}

with open("blockchain/contract.json", "w") as file:
    json.dump(contract_data, file, indent=4)

print("\n✅ Contract information saved to:")
print("blockchain/contract.json")