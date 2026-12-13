# Electricity Bill Management System

A console-based Python application to manage customers, meter readings, electricity consumption and bills.

---

## 1. Project Information

### Project Title
Electricity Bill Management System

### Team Members

| Name | Roll No. / ID | Role |
|---|---|---|
| _Member 1 name_ | _ID_ | _e.g. Team Lead_ |
| _Member 2 name_ | _ID_ | _e.g. Developer_ |
| _Member 3 name_ | _ID_ | _e.g. Tester_ |

_(Replace the rows above with your actual team details.)_

### Problem Statement
An electricity provider needs an application to manage customers, meter readings, electricity consumption and bills. The system must calculate each bill from the units consumed according to predefined billing rules.

### Project Objective
- Maintain customer records with unique identifiers.
- Record meter readings and calculate units consumed automatically.
- Generate accurate bills using a slab-based tariff plus additional charges.
- Track payment status and keep a bill history for every customer.
- Store all data permanently in files and provide summary reports.

### Project Features
- **Customer management:** add, view, search, update and remove customers.
- **Meter readings:** record previous and current readings; units are calculated automatically.
- **Bill generation:** customer details, previous and current reading, units, charges, additional charges and final amount.
- **Payment tracking:** mark bills as Paid or Unpaid (a paid bill can never revert to unpaid).
- **Reports:** total customers, total units, total billed amount, paid bills, pending bills and per-customer bill history.
- **Validation:** regular expressions and rule checks on every input.
- **Persistent storage:** data saved in JSON files.

### Technologies Used
- Python 3.8+
- Standard library only: `json`, `re`, `os`, `datetime`, `unittest`, `tempfile`
- Git and GitHub for version control

### Python Concepts Used
- Functions, classes and objects
- Custom exceptions (`ValidationError`) and `try / except`
- Regular expressions (`re`)
- Lists, dictionaries, list and generator comprehensions
- File handling with JSON (`json.load`, `json.dump`)
- String formatting (f-strings)
- Loops, conditionals and menu-driven programming
- Environment variables (`os.environ`)
- Unit testing (`unittest`, `tempfile`)

---

## 2. Project Design

### Project Structure

```
.
|-- electricity_bill.py        # application, business logic and console menu
|-- test_electricity_bill.py   # unit tests
|-- README.md
`-- data/                      # created automatically at first run
    |-- customers.json
    |-- readings.json
    `-- bills.json
```

### Main Entities / Classes

| Name | Type | Purpose |
|---|---|---|
| `Store` | Class | Holds all data, applies business rules and saves to files |
| `ValidationError` | Exception class | Raised for any invalid input or broken business rule |
| Customer | Dictionary record | One customer |
| Reading | Dictionary record | One meter reading for one billing period |
| Bill | Dictionary record | One generated bill |

### Important Attributes

**Customer:** `customer_id`, `name`, `address`, `mobile`, `email`, `meter_number`

**Reading:** `customer_id`, `period`, `previous`, `current`, `units`

**Bill:** `bill_id`, `customer_id`, `period`, `previous`, `current`, `units`, `energy_charge`, `fixed_charge`, `surcharge`, `bill_amount`, `billing_date`, `payment_status`

**Store:** `customers`, `readings`, `bills` (lists loaded from and saved to JSON files)

### Important Methods / Responsibilities

| Method / Function | Responsibility |
|---|---|
| `Store.add_customer()` | Validate and add a customer; enforce unique ID and meter number |
| `Store.search_customers()` | Search by ID, name, meter number or mobile |
| `Store.update_customer()` | Update fields (blank input keeps the old value) |
| `Store.remove_customer()` | Remove a customer who has no bills |
| `Store.record_reading()` | Validate and store a reading; compute units |
| `Store.generate_bill()` | Build a bill from a reading; block duplicates for the period |
| `Store.set_payment_status()` | Update payment; never allows Paid to Unpaid |
| `Store.bill_history()` | Return all bills of one customer |
| `Store.summary()` | Totals used by the reports |
| `calculate_charges()` | Apply slab rates, fixed charge and surcharge |
| `parse_reading()`, `parse_date()`, `check_period()`, `require()` | Input validation helpers |
| `main()` | Console menu loop and user interaction |

### Relationship Between Major Components

- A **customer** can have many **readings** (one per billing period).
- Each **reading** can produce at most one **bill** (one bill per customer per period).
- `Store` owns the three collections and is the only code that changes or saves data.
- `main()` (menu) calls `Store` methods and prints results; it contains no business rules.
- `calculate_charges()` is used by `Store.generate_bill()` to price the units.

### Overall Application Flow

```
Start -> Load JSON files -> Show menu -> User picks option
      -> Read input -> Validate (regex / rules)
            |-- invalid -> raise ValidationError -> show error -> back to menu
            `-- valid   -> update data -> save JSON files -> show result -> back to menu
Exit (option 0)
```

---

## 3. Implementation

### Input Validation

Regular expressions:

| Field | Pattern | Example |
|---|---|---|
| Customer ID | `^C\d{3,6}$` | C001 |
| Meter number | `^MTR\d{5,10}$` | MTR12345 |
| Mobile | `^[6-9]\d{9}$` | 9876543210 |
| Email | `^[\w.+-]+@[\w-]+(\.[\w-]+)+$` | asha@example.com |
| Billing period | `^\d{4}-(0[1-9]\|1[0-2])$` | 2026-11 |

Other checks: empty values are rejected, readings must be numeric and non-negative, dates must be valid (`YYYY-MM-DD`) and menu choices must be a valid number.

### Exception Handling
- Every rule violation raises `ValidationError` with a clear message.
- The menu loop catches `ValidationError` and prints `Error: <message>` so the program never crashes on bad input.
- `EOFError` and `KeyboardInterrupt` (Ctrl+C) exit cleanly.
- Missing or corrupted JSON files are handled when loading (the program starts with empty data).

### File Handling
Data is stored in the `data/` folder as JSON and saved after every change:
- `customers.json` - customer information
- `readings.json` - meter readings
- `bills.json` - bills and payment status

Set the environment variable `EBMS_DATA_DIR` to use a different folder.

### Business Rules
1. Customer ID must be unique.
2. Meter number must be unique.
3. Current reading cannot be less than the previous reading.
4. Readings cannot be negative.
5. Units consumed are calculated from the readings.
6. A paid bill cannot be marked unpaid.
7. A customer cannot have two bills for the same billing period.
8. A customer who already has bills cannot be removed.

After a customer's first reading, the previous reading is taken automatically from their last current reading.

### Billing Logic

The slab table is a placeholder. Replace it with the trainer-supplied table by editing `SLABS`, `FIXED_CHARGE`, `SURCHARGE_THRESHOLD` and `SURCHARGE_RATE` at the top of `electricity_bill.py`.

| Component | Applies to | Rate |
|---|---|---|
| Slab 1 | 1 - 100 units | 5.00 per unit |
| Slab 2 | 101 - 200 units | 7.00 per unit |
| Slab 3 | Above 200 units | 9.00 per unit |
| Fixed charge | Every bill | 50.00 |
| Surcharge | Above 300 units | 5% of energy charge |

Example: 250 units = (100 x 5) + (100 x 7) + (50 x 9) + 50 = **1700.00**

### Search / Filter Functionality
- **Search customer** (menu option 3): case-insensitive match on customer ID, name, meter number or mobile number.
- **Bill history** (menu option 9): filters all bills for one customer, sorted by billing period.

### Reports (menu option 10)
Total customers, total units consumed, total billed amount, number of paid bills, number of pending bills. Individual bill history is available through menu option 9.

---

## 4. Running the Project

### Requirements
- Python 3.8 or newer
- No external packages needed

### Installation / Setup
```
git clone https://github.com/YOUR-USERNAME/YOUR-REPO.git
cd YOUR-REPO
```

### How to Run
```
python electricity_bill.py
```
(use `python3` on Linux/macOS)

### Required Files / Data
None. The `data/` folder and JSON files are created automatically on first use.

### Expected Starting Point
The program starts at the main menu:

```
--- Electricity Bill Management ---
1 Add customer        2 View customers     3 Search customer
4 Update customer     5 Remove customer    6 Record meter reading
7 Generate bill       8 Update payment     9 Customer bill history
10 Reports            0 Exit
Choice:
```

Suggested first steps: add a customer (1), record a reading (6), generate a bill (7).

---

## 5. Testing

Run all tests:
```
python -m unittest -v test_electricity_bill
```

| Test case | Input | Expected result |
|---|---|---|
| Valid reading | previous 100, current 150 | Units = 50 |
| Current less than previous | previous 100, current 90 | Rejected: current reading cannot be less than previous |
| Negative reading | current -5 | Rejected: reading cannot be negative |
| Non-numeric reading | current "abc" | Rejected: reading must be numeric |
| Duplicate meter number | second customer with same meter | Rejected: meter number already exists |
| Duplicate customer ID | same ID added twice | Rejected: customer ID already exists |
| Invalid formats | bad mobile, email, ID or empty name | Rejected with a validation error |
| Bill generation | 250 units | Bill amount = 1700.00 |
| Surcharge | 400 units | Surcharge = 150.00 |
| Duplicate bill | same customer and period twice | Second bill rejected |
| Invalid date | billing date 2026-13-40 | Rejected: invalid date |
| Payment status | mark Paid, then Unpaid | Unpaid change rejected |
| Existing customer bill history | two bills, reload from files | Both bills returned in order; data persisted |
| Remove customer with bills | remove customer who has a bill | Rejected |

Result: **12 tests, all passing.**

---

## 6. Sample Output

Real output from the application (user input shown after each prompt).

**Adding a customer and rejecting a duplicate meter number**
```
Choice: 1
Customer ID (C001): C001
Name: Asha Rao
Address: 12 Main Street, Pune
Mobile (10 digits): 9876543210
Email: asha@example.com
Meter number (MTR12345): MTR10001
Customer added.

Choice: 1
Customer ID (C001): C002
...
Meter number (MTR12345): MTR10001
Error: Meter number already exists.
```

**Recording readings**
```
Choice: 6
Customer ID: C001
First reading - enter previous reading: 0
Billing period (YYYY-MM): 2026-11
Current reading: 250
Recorded. Units consumed: 250.0

Choice: 6
Customer ID: C001
Billing period (YYYY-MM): 2026-12
Current reading: -5
Error: Reading cannot be negative.

Choice: 6
Customer ID: C001
Billing period (YYYY-MM): 2026-12
Current reading: 100
Error: Current reading cannot be less than previous reading.
```

**Generating a bill**
```
========================================
Bill ID      : B0001   Date: 2026-12-01
Customer     : C001 - Asha Rao
Address      : 12 Main Street, Pune
Meter        : MTR10001
Period       : 2026-11
Previous     : 0.0
Current      : 250.0
Units        : 250.0
Energy charge: 1650.00
Fixed charge : 50.00
Surcharge    : 0.00
TOTAL        : 1700.00
Status       : Unpaid
========================================
```

**Payment status**
```
Choice: 8
Bill ID: B0001
Status (Paid/Unpaid): Paid
B0001 is now Paid.

Choice: 8
Bill ID: B0001
Status (Paid/Unpaid): Unpaid
Error: A paid bill cannot be marked unpaid.
```

**Search and report**
```
Choice: 3
Search (id/name/meter/mobile): asha
C001 | Asha Rao | 12 Main Street, Pune | 9876543210 | asha@example.com | MTR10001

Choice: 10
Total customers : 1
Total units     : 250.0
Total billed    : 1700.00
Paid bills      : 1
Pending bills   : 0
```

_(Add screenshots of your own run here, for example: `![Bill output](screenshots/bill.png)`.)_
