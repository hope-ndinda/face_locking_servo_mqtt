# boot.py -- run on boot to configure filesystem and network
# This file is executed on every boot (including wake-boot from deepsleep)

import gc
import webrepl

# Disable WebREPL for production (comment out to enable)
# webrepl.start()

# Run garbage collection
gc.collect()

print("\n" + "="*50)
print("ESP8266 Face-Locking System - Phase 1")
print("="*50)
print("Boot complete - starting main.py...")
print("="*50 + "\n")