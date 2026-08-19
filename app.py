from flask import Flask, render_template, request, redirect, session
import sqlite3
import os
import uuid
import json
from datetime import datetime
from web3 import Web3

app = Flask(__name__)
app.secret_key = "land_registration_secret_key"

# ================= BLOCKCHAIN =================

web3 = Web3(
    Web3.HTTPProvider("http://127.0.0.1:8545")
)
if web3.is_connected():
    print("✅ Connected to Ganache")
else:
    print("❌ Could not connect to Ganache")

BLOCKCHAIN_ACCOUNT = web3.eth.accounts[0]

with open("blockchain/contract.json", "r") as file:
    contract_data = json.load(file)

CONTRACT_ADDRESS = contract_data["address"]
CONTRACT_ABI = contract_data["abi"]

land_contract = web3.eth.contract(
    address=Web3.to_checksum_address(CONTRACT_ADDRESS),
    abi=CONTRACT_ABI
)
# ================= DATABASE =================

def get_db_connection():
    conn = sqlite3.connect("database/land.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():

    os.makedirs("database", exist_ok=True)

    conn = get_db_connection()

    # Users
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user'
        )
    """)

    # Lands
    conn.execute("""
        CREATE TABLE IF NOT EXISTS lands (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            land_id TEXT UNIQUE NOT NULL,
            owner_id INTEGER NOT NULL,
            owner_name TEXT NOT NULL,
            location TEXT NOT NULL,
            area TEXT NOT NULL,
            land_type TEXT NOT NULL,
            survey_number TEXT NOT NULL,
            description TEXT,
            status TEXT NOT NULL DEFAULT 'Pending',
            FOREIGN KEY (owner_id) REFERENCES users(id)
        )
    """)

    #---------Add blockchain hash column to existing lands table-----------
    columns = conn.execute("PRAGMA table_info(lands)").fetchall()

    column_names = [column["name"] for column in columns]

    if "blockchain_hash" not in column_names:
        conn.execute(
            "ALTER TABLE lands ADD COLUMN blockchain_hash TEXT"
        )

    # Ownership transfer requests
    conn.execute("""
        CREATE TABLE IF NOT EXISTS transfer_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            land_id INTEGER NOT NULL,
            land_code TEXT NOT NULL,
            old_owner_id INTEGER NOT NULL,
            old_owner_name TEXT NOT NULL,
            new_owner_id INTEGER NOT NULL,
            new_owner_name TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            request_date TEXT NOT NULL,
            FOREIGN KEY (land_id) REFERENCES lands(id)
        )
    """)

    # Transaction history
    conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            land_code TEXT NOT NULL,
            old_owner TEXT NOT NULL,
            new_owner TEXT NOT NULL,
            transaction_type TEXT NOT NULL,
            transaction_date TEXT NOT NULL
        )
    """)

    # Default admin
    conn.execute("""
        INSERT OR IGNORE INTO users
        (name, email, password, role)
        VALUES (?, ?, ?, ?)
    """, (
        "System Admin",
        "admin@land.com",
        "admin123",
        "admin"
    ))

    conn.commit()
    conn.close()


# ================= HOME =================

@app.route("/")
def home():
    return render_template("index.html")


# ================= REGISTER =================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db_connection()

        try:

            conn.execute("""
                INSERT INTO users
                (name, email, password)
                VALUES (?, ?, ?)
            """, (name, email, password))

            conn.commit()
            conn.close()

            return redirect("/login")

        except sqlite3.IntegrityError:

            conn.close()

            return "Email already registered!"

    return render_template("register.html")


# ================= LOGIN =================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = get_db_connection()

        user = conn.execute("""
            SELECT * FROM users
            WHERE email = ? AND password = ?
        """, (email, password)).fetchone()

        conn.close()

        if user:

            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            if user["role"] == "admin":
                return redirect("/admin")

            return redirect("/dashboard")

        return "Invalid email or password!"

    return render_template("login.html")


# ================= USER DASHBOARD =================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect("/login")

    return render_template(
        "dashboard.html",
        name=session["name"],
        role=session["role"]
    )


# ================= REGISTER LAND =================

@app.route("/register-land", methods=["GET", "POST"])
def register_land():

    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":

        land_id = "LAND-" + str(uuid.uuid4())[:8].upper()

        owner_id = session["user_id"]
        owner_name = session["name"]

        location = request.form["location"]
        area = request.form["area"]
        land_type = request.form["land_type"]
        survey_number = request.form["survey_number"]
        description = request.form["description"]

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO lands
            (
                land_id,
                owner_id,
                owner_name,
                location,
                area,
                land_type,
                survey_number,
                description
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            land_id,
            owner_id,
            owner_name,
            location,
            area,
            land_type,
            survey_number,
            description
        ))

        conn.commit()
        conn.close()

        return redirect("/my-lands")

    return render_template("register_land.html")


# ================= MY LANDS =================

@app.route("/my-lands")
def my_lands():

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()

    lands = conn.execute("""
        SELECT * FROM lands
        WHERE owner_id = ?
        AND status = 'Approved'
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template(
        "my_lands.html",
        lands=lands
    )


# ================= TRANSFER OWNERSHIP =================

@app.route("/transfer-ownership", methods=["GET", "POST"])
def transfer_ownership():

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()

    # Only approved lands belonging to current user
    lands = conn.execute("""
        SELECT * FROM lands
        WHERE owner_id = ?
        AND status = 'Approved'
    """, (session["user_id"],)).fetchall()

    if request.method == "POST":

        land_database_id = request.form["land_id"]
        new_owner_email = request.form["new_owner_email"]

        # Find new owner
        new_owner = conn.execute("""
            SELECT * FROM users
            WHERE email = ?
            AND role = 'user'
        """, (new_owner_email,)).fetchone()

        if not new_owner:
            conn.close()
            return "New owner does not exist. Please register the user first."

        # Get land
        land = conn.execute("""
            SELECT * FROM lands
            WHERE id = ?
            AND owner_id = ?
            AND status = 'Approved'
        """, (
            land_database_id,
            session["user_id"]
        )).fetchone()

        if not land:
            conn.close()
            return "Invalid land selected."

        # Prevent transferring to yourself
        if new_owner["id"] == session["user_id"]:
            conn.close()
            return "You cannot transfer land to yourself."

        # Check existing pending request
        existing_request = conn.execute("""
            SELECT * FROM transfer_requests
            WHERE land_id = ?
            AND status = 'Pending'
        """, (land_database_id,)).fetchone()

        if existing_request:
            conn.close()
            return "A transfer request is already pending for this land."

        request_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn.execute("""
            INSERT INTO transfer_requests
            (
                land_id,
                land_code,
                old_owner_id,
                old_owner_name,
                new_owner_id,
                new_owner_name,
                status,
                request_date
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            land["id"],
            land["land_id"],
            session["user_id"],
            session["name"],
            new_owner["id"],
            new_owner["name"],
            "Pending",
            request_date
        ))

        conn.commit()
        conn.close()

        return redirect("/transactions")

    conn.close()

    return render_template(
        "transfer_ownership.html",
        lands=lands
    )


# ================= TRANSACTION HISTORY =================

@app.route("/transactions")
def transactions():

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()

    history = conn.execute("""
        SELECT * FROM transactions
        WHERE old_owner = ?
        OR new_owner = ?
        ORDER BY id DESC
    """, (
        session["name"],
        session["name"]
    )).fetchall()

    requests = conn.execute("""
        SELECT * FROM transfer_requests
        WHERE old_owner_id = ?
        OR new_owner_id = ?
        ORDER BY id DESC
    """, (
        session["user_id"],
        session["user_id"]
    )).fetchall()

    conn.close()

    return render_template(
        "transactions.html",
        history=history,
        requests=requests
    )


# ================= ADMIN DASHBOARD =================

@app.route("/admin")
def admin():

    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "admin":
        return "Access Denied! Admin only."

    conn = get_db_connection()

    lands = conn.execute("""
        SELECT * FROM lands
        WHERE status = 'Pending'
        ORDER BY id DESC
    """).fetchall()

    transfers = conn.execute("""
        SELECT * FROM transfer_requests
        WHERE status = 'Pending'
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "admin.html",
        lands=lands,
        transfers=transfers
    )


# ================= APPROVE LAND =================

@app.route("/approve-land/<int:land_id>", methods=["POST"])
def approve_land(land_id):

    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "admin":
        return "Access Denied!"

    conn = get_db_connection()

    land = conn.execute("""
        SELECT * FROM lands
        WHERE id = ?
        AND status = 'Pending'
    """, (land_id,)).fetchone()

    if not land:
        conn.close()
        return "Land registration not found."

    try:

        # ================= BLOCKCHAIN TRANSACTION =================

        transaction = land_contract.functions.registerLand(
            land["land_id"],
            land["owner_name"],
            land["location"],
            "Land Registration"
        ).transact({
            "from": BLOCKCHAIN_ACCOUNT
        })

        # Wait for blockchain confirmation
        receipt = web3.eth.wait_for_transaction_receipt(
            transaction
        )

        blockchain_hash = receipt["transactionHash"].hex()

        # ================= DATABASE UPDATE =================

        conn.execute("""
            UPDATE lands
            SET status = 'Approved',
                blockchain_hash = ?
            WHERE id = ?
        """, (
            blockchain_hash,
            land["id"]
        ))

        conn.commit()
        conn.close()

        print("===================================")
        print("LAND APPROVED")
        print("Land ID:", land["land_id"])
        print("Blockchain Transaction:", blockchain_hash)
        print("===================================")

        return redirect("/admin")

    except Exception as e:

        conn.close()

        print("Blockchain Error:", e)

        return f"Blockchain transaction failed: {e}"


# ================= REJECT LAND =================

@app.route("/reject-land/<int:land_id>", methods=["POST"])
def reject_land(land_id):

    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "admin":
        return "Access Denied!"

    conn = get_db_connection()

    conn.execute("""
        UPDATE lands
        SET status = 'Rejected'
        WHERE id = ?
    """, (land_id,))

    conn.commit()
    conn.close()

    return redirect("/admin")


# ================= APPROVE TRANSFER =================

@app.route("/approve-transfer/<int:transfer_id>", methods=["POST"])
def approve_transfer(transfer_id):

    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "admin":
        return "Access Denied!"

    conn = get_db_connection()

    transfer = conn.execute("""
        SELECT * FROM transfer_requests
        WHERE id = ?
        AND status = 'Pending'
    """, (transfer_id,)).fetchone()

    if not transfer:
        conn.close()
        return "Transfer request not found."

    # Update land ownership
    conn.execute("""
        UPDATE lands
        SET owner_id = ?,
            owner_name = ?
        WHERE id = ?
    """, (
        transfer["new_owner_id"],
        transfer["new_owner_name"],
        transfer["land_id"]
    ))

    # Update transfer request
    conn.execute("""
        UPDATE transfer_requests
        SET status = 'Approved'
        WHERE id = ?
    """, (transfer_id,))

    # Add transaction history
    transaction_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn.execute("""
        INSERT INTO transactions
        (
            land_code,
            old_owner,
            new_owner,
            transaction_type,
            transaction_date
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        transfer["land_code"],
        transfer["old_owner_name"],
        transfer["new_owner_name"],
        "Ownership Transfer",
        transaction_date
    ))

    conn.commit()
    conn.close()

    return redirect("/admin")


# ================= REJECT TRANSFER =================

@app.route("/reject-transfer/<int:transfer_id>", methods=["POST"])
def reject_transfer(transfer_id):

    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "admin":
        return "Access Denied!"

    conn = get_db_connection()

    conn.execute("""
        UPDATE transfer_requests
        SET status = 'Rejected'
        WHERE id = ?
    """, (transfer_id,))

    conn.commit()
    conn.close()

    return redirect("/admin")


# ================= LOGOUT =================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")

# ================= LAND VERIFICATION =================

@app.route("/verify-land", methods=["GET", "POST"])
def verify_land():

    land = None
    blockchain_data = None
    error = None

    if request.method == "POST":

        land_id = request.form.get("land_id", "").strip()

        if not land_id:
            error = "Please enter a Land ID."

        else:
            conn = get_db_connection()

            land = conn.execute("""
                SELECT * FROM lands
                WHERE land_id = ?
            """, (land_id,)).fetchone()

            conn.close()

            if not land:
                error = "Land ID not found."

            elif land["status"] != "Approved":
                error = "This land has not been approved yet."

            else:
                try:

                    # Get land information from blockchain
                    blockchain_result = land_contract.functions.getLand(
                        land["land_id"]
                    ).call()

                    blockchain_data = {
                        "land_id": blockchain_result[0],
                        "owner": blockchain_result[1],
                        "location": blockchain_result[2],
                        "transaction_type": blockchain_result[3],
                        "timestamp": blockchain_result[4]
                    }

                except Exception as e:
                    error = f"Blockchain verification failed: {e}"

    return render_template(
        "verify_land.html",
        land=land,
        blockchain_data=blockchain_data,
        error=error
    )

# ================= START APPLICATION =================

if __name__ == "__main__":

    init_db()

    app.run(debug=True)