# Blockchain-Enabled Student Academic Performance Prediction and Records Verification System

One web application that predicts Pass/Fail with machine learning and proves that academic records
were not changed, using hashes registered on Ethereum Sepolia. All student data is fictional.

## Project structure

```
ml/            generate_dataset.py, eda.py, train_models.py, data/, figures/
contracts/     AcademicRecordRegistry.sol and its ABI
app/           Flask application (models, routes, ML, hashing, blockchain, templates, static)
scripts/       create_admin.py, tamper_record.py (demo only)
tests/         automated tests (pytest)
run.py         starts the web application
```

## 1. Install

```bash
python -m venv venv
venv\Scripts\activate          # Windows   (Linux/macOS: source venv/bin/activate)
pip install -r requirements.txt
```

## 2. Machine learning

```bash
python ml/generate_dataset.py   # creates ml/data/student_dataset.csv (1,205 rows)
python ml/eda.py                # quality checks + charts in ml/figures/
python ml/train_models.py       # compares 3 models, saves app/model/model_v1.joblib
```

## 3. Smart contract (Remix IDE)

1. Open https://remix.ethereum.org, create `AcademicRecordRegistry.sol`, paste `contracts/AcademicRecordRegistry.sol`.
2. Compile with Solidity 0.8.24. Test every function in Remix VM with two or more accounts.
3. In MetaMask select Sepolia (get test ETH from a faucet). In Remix choose "Injected Provider - MetaMask" and Deploy.
4. Copy the contract address and the deployment transaction hash (check them on https://sepolia.etherscan.io).
5. If you change the contract, copy the new ABI from Remix into `app/static/abi.json`.

## 4. Configure

Copy `.env.example` to `.env` and fill in `SECRET_KEY`, `RPC_URL` (free from Infura or Alchemy) and
`CONTRACT_ADDRESS`. Never commit `.env`.

Database: MySQL from XAMPP. Start MySQL in the XAMPP Control Panel, keep
`DATABASE_URL=mysql+pymysql://root:@localhost:3306/student_performance?charset=utf8mb4` in `.env`
(root with an empty password is the XAMPP default), then run `python scripts/create_mysql_db.py` once.
The tables can be viewed in phpMyAdmin (http://localhost/phpmyadmin).

## 5. Run

```bash
python scripts/create_admin.py admin YourStrongPassword 0xYourDeployerWallet
python run.py                    # open http://127.0.0.1:5000
```

Use the same MetaMask account that deployed the contract when you log in as admin.

## 6. Test

```bash
python -m pytest -q             # 15 tests: hashing, roles, validation, prediction, verification, corrections, report
```

## Demonstration (16 steps)

1-2 Admin logs in, creates a lecturer with a MetaMask address, clicks **Authorise on blockchain**.
3-5 Lecturer logs in (switch MetaMask to the lecturer account), registers a student, clicks **Register student on blockchain**, enters marks.
6-8 **Predict and save** shows Pass/Fail and stores the record with its salt and hash ("Saved locally").
9-11 **Register on blockchain** signs `registerRecord`; status goes Pending -> Confirmed, with an Etherscan link.
12-13 Prediction history on the student page; at-risk students on the dashboard.
14 **Verify integrity** -> "Verification successful".
15 `python scripts/tamper_record.py 1 attendance 95` then **Verify integrity** -> "Verification FAILED".
16 **Export report** downloads a CSV.

## Security notes

- Passwords are hashed (Werkzeug); forms are protected against CSRF; roles are checked on every route.
- Only a random student reference, a random record ID and a salted SHA-256 hash go on-chain.
- Transactions are signed in MetaMask by the user; the server stores no private key.
- A successful verification proves a record is unchanged since registration, not that it was correct.
