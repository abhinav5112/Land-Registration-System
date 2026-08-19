# Blockchain-Based Land Registration System

A secure and transparent **Land Registration System** built using **Flask, SQLite, Solidity, Web3.py, and Ganache**.

The system allows users to register land, enables administrators to approve or reject registrations, and stores approved land registration records on a blockchain for transparent and tamper-resistant verification.

---

## Features

- User Registration & Login
- Land Registration
- View Registered Lands
- Admin Dashboard
- Admin Land Approval
- Land Rejection
- Blockchain-based Land Registration
- Blockchain Land Verification
- Transaction Hash Generation
- Transaction History
- Ownership Transfer
- SQLite Database Integration
- Role-based Admin Access

---

## Technologies Used

### Frontend
- HTML5
- CSS3
- Jinja2 Templates

### Backend
- Python
- Flask
- SQLite

### Blockchain
- Solidity
- Ethereum Smart Contracts
- Web3.py
- Ganache

### Development Tools
- Visual Studio Code
- Git
- GitHub

---

## Project Structure

```text
Land-Registration-System/
│
├── blockchain/
│   ├── LandRegistry.sol
│   └── contract.json
│
├── database/
│   └── land.db
│
├── static/
│   └── css/
│       └── style.css
│
├── templates/
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── register_land.html
│   ├── my_lands.html
│   ├── admin.html
│   ├── transactions.html
│   ├── transfer_ownership.html
│   └── verify_land.html
│
├── uploads/
│
├── app.py
├── deploy_contract.py
├── requirements.txt
└── README.md
