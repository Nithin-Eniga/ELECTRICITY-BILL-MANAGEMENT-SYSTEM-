"""Electricity Bill Management System - console application.

Storage: JSON files in DATA_DIR (customers.json, readings.json, bills.json).
Billing rules below are PLACEHOLDERS - replace with the trainer-supplied table.
"""
import json
import os
import re
from datetime import datetime, date

DATA_DIR = os.environ.get("EBMS_DATA_DIR", "data")

# ---- Billing rules (edit to match the trainer's slab table) ----
SLABS = [(100, 5.0), (100, 7.0), (None, 9.0)]  # (units in slab, rate/unit); None = rest
FIXED_CHARGE = 50.0          # additional charge: always applied
SURCHARGE_THRESHOLD = 300    # additional charge: surcharge if units exceed this
SURCHARGE_RATE = 0.05        # 5% of energy charge

# ---- Validation patterns ----
CUSTOMER_ID_RE = re.compile(r"^C\d{3,6}$")
METER_RE = re.compile(r"^MTR\d{5,10}$")
MOBILE_RE = re.compile(r"^[6-9]\d{9}$")
EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
PERIOD_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class ValidationError(ValueError):
    pass


def require(value, label):
    value = (value or "").strip()
    if not value:
        raise ValidationError(f"{label} cannot be empty.")
    return value


def parse_reading(value):
    try:
        num = float(str(value).strip())
    except (TypeError, ValueError):
        raise ValidationError("Reading must be numeric.")
    if num < 0:
        raise ValidationError("Reading cannot be negative.")
    return num


def parse_date(value):
    try:
        return datetime.strptime(str(value).strip(), "%Y-%m-%d").date().isoformat()
    except ValueError:
        raise ValidationError("Invalid date. Use YYYY-MM-DD.")


def check_period(period):
    period = require(period, "Billing period")
    if not PERIOD_RE.match(period):
        raise ValidationError("Billing period must be YYYY-MM.")
    return period


def calculate_charges(units):
    """Return breakdown dict for the given units using SLABS and extra charges."""
    remaining, energy = units, 0.0
    for size, rate in SLABS:
        take = remaining if size is None else min(remaining, size)
        energy += take * rate
        remaining -= take
        if remaining <= 0:
            break
    surcharge = energy * SURCHARGE_RATE if units > SURCHARGE_THRESHOLD else 0.0
    total = energy + FIXED_CHARGE + surcharge
    return {"energy": round(energy, 2), "fixed": FIXED_CHARGE,
            "surcharge": round(surcharge, 2), "total": round(total, 2)}


class Store:
    def __init__(self, data_dir=None):
        self.dir = data_dir or DATA_DIR
        os.makedirs(self.dir, exist_ok=True)
        self.customers = self._load("customers.json")
        self.readings = self._load("readings.json")
        self.bills = self._load("bills.json")

    def _path(self, name):
        return os.path.join(self.dir, name)

    def _load(self, name):
        try:
            with open(self._path(name), encoding="utf-8") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def save(self):
        for name, data in (("customers.json", self.customers),
                           ("readings.json", self.readings),
                           ("bills.json", self.bills)):
            with open(self._path(name), "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)

    # ---------- customers ----------
    def get_customer(self, cid):
        for c in self.customers:
            if c["customer_id"] == cid:
                return c
        return None

    def _validate_customer(self, name, address, mobile, email, meter):
        return (require(name, "Name"), require(address, "Address"),
                self._check(MOBILE_RE, mobile, "Mobile", "10 digits starting 6-9"),
                self._check(EMAIL_RE, email, "Email", "e.g. name@example.com"),
                self._check(METER_RE, meter, "Meter number", "e.g. MTR12345"))

    @staticmethod
    def _check(rx, value, label, hint):
        value = require(value, label)
        if not rx.match(value):
            raise ValidationError(f"Invalid {label}. Expected {hint}.")
        return value

    def add_customer(self, cid, name, address, mobile, email, meter):
        cid = self._check(CUSTOMER_ID_RE, cid, "Customer ID", "e.g. C001")
        name, address, mobile, email, meter = self._validate_customer(
            name, address, mobile, email, meter)
        if self.get_customer(cid):
            raise ValidationError("Customer ID already exists.")
        if any(c["meter_number"] == meter for c in self.customers):
            raise ValidationError("Meter number already exists.")
        cust = {"customer_id": cid, "name": name, "address": address,
                "mobile": mobile, "email": email, "meter_number": meter}
        self.customers.append(cust)
        self.save()
        return cust

    def search_customers(self, term):
        term = require(term, "Search term").lower()
        return [c for c in self.customers
                if term in c["customer_id"].lower() or term in c["name"].lower()
                or term in c["meter_number"].lower() or term in c["mobile"]]

    def update_customer(self, cid, **fields):
        cust = self.get_customer(cid)
        if not cust:
            raise ValidationError("Customer not found.")
        new = {**cust, **{k: v for k, v in fields.items() if v}}
        name, address, mobile, email, meter = self._validate_customer(
            new["name"], new["address"], new["mobile"], new["email"], new["meter_number"])
        if any(c["meter_number"] == meter and c is not cust for c in self.customers):
            raise ValidationError("Meter number already exists.")
        cust.update(name=name, address=address, mobile=mobile, email=email,
                    meter_number=meter)
        self.save()
        return cust

    def remove_customer(self, cid):
        cust = self.get_customer(cid)
        if not cust:
            raise ValidationError("Customer not found.")
        if any(b["customer_id"] == cid for b in self.bills):
            raise ValidationError("Customer has bill records and cannot be removed.")
        self.customers.remove(cust)
        self.readings = [r for r in self.readings if r["customer_id"] != cid]
        self.save()

    # ---------- readings ----------
    def last_reading(self, cid):
        """Most recent current reading for the customer, or None."""
        rows = [r for r in self.readings if r["customer_id"] == cid]
        return max(rows, key=lambda r: r["period"])["current"] if rows else None

    def record_reading(self, cid, period, current, previous=None):
        if not self.get_customer(cid):
            raise ValidationError("Customer not found.")
        period = check_period(period)
        current = parse_reading(current)
        if any(r["customer_id"] == cid and r["period"] == period for r in self.readings):
            raise ValidationError("A reading already exists for this period.")
        last = self.last_reading(cid)
        if last is not None:
            previous = last
        elif previous is None or str(previous).strip() == "":
            raise ValidationError("Previous reading is required for the first record.")
        previous = parse_reading(previous)
        if current < previous:
            raise ValidationError("Current reading cannot be less than previous reading.")
        row = {"customer_id": cid, "period": period, "previous": previous,
               "current": current, "units": round(current - previous, 2)}
        self.readings.append(row)
        self.save()
        return row

    # ---------- bills ----------
    def generate_bill(self, cid, period, billing_date=None):
        cust = self.get_customer(cid)
        if not cust:
            raise ValidationError("Customer not found.")
        period = check_period(period)
        billing_date = parse_date(billing_date) if billing_date else date.today().isoformat()
        if any(b["customer_id"] == cid and b["period"] == period for b in self.bills):
            raise ValidationError("Bill already exists for this customer and period.")
        reading = next((r for r in self.readings
                        if r["customer_id"] == cid and r["period"] == period), None)
        if not reading:
            raise ValidationError("No meter reading recorded for this period.")
        units = round(reading["current"] - reading["previous"], 2)
        charges = calculate_charges(units)
        bill = {"bill_id": f"B{len(self.bills) + 1:04d}", "customer_id": cid,
                "period": period, "previous": reading["previous"],
                "current": reading["current"], "units": units,
                "energy_charge": charges["energy"], "fixed_charge": charges["fixed"],
                "surcharge": charges["surcharge"], "bill_amount": charges["total"],
                "billing_date": billing_date, "payment_status": "Unpaid"}
        self.bills.append(bill)
        self.save()
        return bill

    def set_payment_status(self, bill_id, status):
        status = require(status, "Status").capitalize()
        if status not in ("Paid", "Unpaid"):
            raise ValidationError("Status must be Paid or Unpaid.")
        bill = next((b for b in self.bills if b["bill_id"] == bill_id), None)
        if not bill:
            raise ValidationError("Bill not found.")
        if bill["payment_status"] == "Paid" and status == "Unpaid":
            raise ValidationError("A paid bill cannot be marked unpaid.")
        bill["payment_status"] = status
        self.save()
        return bill

    def bill_history(self, cid):
        if not self.get_customer(cid):
            raise ValidationError("Customer not found.")
        return sorted((b for b in self.bills if b["customer_id"] == cid),
                      key=lambda b: b["period"])

    # ---------- reports ----------
    def summary(self):
        paid = [b for b in self.bills if b["payment_status"] == "Paid"]
        return {"total_customers": len(self.customers),
                "total_units": round(sum(b["units"] for b in self.bills), 2),
                "total_billed": round(sum(b["bill_amount"] for b in self.bills), 2),
                "paid_bills": len(paid),
                "pending_bills": len(self.bills) - len(paid)}


# ================= Console UI =================
def format_bill(store, b):
    c = store.get_customer(b["customer_id"]) or {}
    return "\n".join([
        "=" * 40, f"Bill ID      : {b['bill_id']}   Date: {b['billing_date']}",
        f"Customer     : {b['customer_id']} - {c.get('name', '?')}",
        f"Address      : {c.get('address', '?')}", f"Meter        : {c.get('meter_number', '?')}",
        f"Period       : {b['period']}", f"Previous     : {b['previous']}",
        f"Current      : {b['current']}", f"Units        : {b['units']}",
        f"Energy charge: {b['energy_charge']:.2f}", f"Fixed charge : {b['fixed_charge']:.2f}",
        f"Surcharge    : {b['surcharge']:.2f}", f"TOTAL        : {b['bill_amount']:.2f}",
        f"Status       : {b['payment_status']}", "=" * 40])


def show_customers(rows):
    if not rows:
        print("No customers found.")
    for c in rows:
        print(f"{c['customer_id']} | {c['name']} | {c['address']} | {c['mobile']} | "
              f"{c['email']} | {c['meter_number']}")


MENU = """
--- Electricity Bill Management ---
1 Add customer        2 View customers     3 Search customer
4 Update customer     5 Remove customer    6 Record meter reading
7 Generate bill       8 Update payment     9 Customer bill history
10 Reports            0 Exit"""


def ask(prompt):
    return input(prompt).strip()


def main():
    store = Store()
    while True:
        print(MENU)
        choice = ask("Choice: ")
        if not choice.isdigit() or int(choice) > 10:
            print("Invalid menu choice.")
            continue
        try:
            if choice == "0":
                print("Goodbye.")
                return
            elif choice == "1":
                store.add_customer(ask("Customer ID (C001): "), ask("Name: "), ask("Address: "),
                                   ask("Mobile (10 digits): "), ask("Email: "),
                                   ask("Meter number (MTR12345): "))
                print("Customer added.")
            elif choice == "2":
                show_customers(store.customers)
            elif choice == "3":
                show_customers(store.search_customers(ask("Search (id/name/meter/mobile): ")))
            elif choice == "4":
                cid = ask("Customer ID: ")
                print("Leave a field blank to keep it unchanged.")
                store.update_customer(cid, name=ask("Name: "), address=ask("Address: "),
                                      mobile=ask("Mobile: "), email=ask("Email: "),
                                      meter_number=ask("Meter number: "))
                print("Customer updated.")
            elif choice == "5":
                store.remove_customer(ask("Customer ID: "))
                print("Customer removed.")
            elif choice == "6":
                cid = ask("Customer ID: ")
                prev = None
                if store.get_customer(cid) and store.last_reading(cid) is None:
                    prev = ask("First reading - enter previous reading: ")
                r = store.record_reading(cid, ask("Billing period (YYYY-MM): "),
                                         ask("Current reading: "), prev)
                print(f"Recorded. Units consumed: {r['units']}")
            elif choice == "7":
                cid = ask("Customer ID: ")
                period = ask("Billing period (YYYY-MM): ")
                bd = ask("Billing date YYYY-MM-DD (blank = today): ")
                b = store.generate_bill(cid, period, bd or None)
                print(format_bill(store, b))
            elif choice == "8":
                b = store.set_payment_status(ask("Bill ID: "), ask("Status (Paid/Unpaid): "))
                print(f"{b['bill_id']} is now {b['payment_status']}.")
            elif choice == "9":
                hist = store.bill_history(ask("Customer ID: "))
                if not hist:
                    print("No bills yet.")
                for b in hist:
                    print(format_bill(store, b))
            elif choice == "10":
                s = store.summary()
                print(f"Total customers : {s['total_customers']}\n"
                      f"Total units     : {s['total_units']}\n"
                      f"Total billed    : {s['total_billed']:.2f}\n"
                      f"Paid bills      : {s['paid_bills']}\n"
                      f"Pending bills   : {s['pending_bills']}")
        except ValidationError as e:
            print(f"Error: {e}")
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            return


if __name__ == "__main__":
    main()
