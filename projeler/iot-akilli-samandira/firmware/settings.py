# Original Deneyap Kart (ESP32-WROVER-E). GPIO numbers, not header positions.
TEMP_PIN = 23
PH_PIN = 36
TURBIDITY_PIN = 39

DEVICE = "SAM-001"
PERIOD_S = 10
CAPACITY = 60

# Pairs of (ADC pin millivolts, reference value), ordered by increasing mV.
# Enter your own bench measurements. Two or more points allow interpolation.
PH_CURVE = ()
TURBIDITY_CURVE = ()

# Optional site-specific limits: e.g. {"ph": (lower, upper)}.
# Supported fields: temp_c, ph, turbidity_ntu. None leaves that side open.
LIMITS = {}
