"""Console user interface."""
from .store import Store
from .validation import ValidationError

MENU = """
--- Electricity Bill Management ---
1 Add customer        2 View customers     3 Search customer
4 Update customer     5 Remove customer    6 Record meter reading
7 Generate bill       8 Update payment     9 Customer bill history
10 Reports            0 Exit"""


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
