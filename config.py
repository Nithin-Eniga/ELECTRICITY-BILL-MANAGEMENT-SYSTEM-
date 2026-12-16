"""Configuration: storage location, billing rules and validation patterns."""
import os
import re

DATA_DIR = os.environ.get("EBMS_DATA_DIR", "data")

# ---- Billing rules (edit to match the trainer's slab table) ----
# (units in slab, rate/unit); None = rest
SLABS = [(100, 5.0), (100, 7.0), (None, 9.0)]
FIXED_CHARGE = 50.0          # additional charge: always applied
SURCHARGE_THRESHOLD = 300    # additional charge: surcharge if units exceed this
SURCHARGE_RATE = 0.05        # 5% of energy charge

# ---- Validation patterns ----
CUSTOMER_ID_RE = re.compile(r"^C\d{3,6}$")
METER_RE = re.compile(r"^MTR\d{5,10}$")
MOBILE_RE = re.compile(r"^[6-9]\d{9}$")
EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
PERIOD_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
