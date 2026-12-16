"""Data store: JSON persistence plus customer, reading and bill operations."""
import json
import os
from datetime import date

from . import config
from .billing import calculate_charges
from .validation import (ValidationError, check_pattern, check_period,
                         parse_date, parse_reading, require)


class Store:
    def __init__(self, data_dir=None):
        self.dir = data_dir or config.DATA_DIR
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

    @staticmethod
    def _validate_customer(name, address, mobile, email, meter):
        return (require(name, "Name"), require(address, "Address"),
                check_pattern(config.MOBILE_RE, mobile, "Mobile", "10 digits starting 6-9"),
                check_pattern(config.EMAIL_RE, email, "Email", "e.g. name@example.com"),
                check_pattern(config.METER_RE, meter, "Meter number", "e.g. MTR12345"))

    def add_customer(self, cid, name, address, mobile, email, meter):
        cid = check_pattern(config.CUSTOMER_ID_RE, cid, "Customer ID", "e.g. C001")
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
