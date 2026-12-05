import sys

# Windows consoles default to cp1252, which can't print Hindi/Marathi or the ₹ sign
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
