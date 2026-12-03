"""Measurement conversion and the recent-sample buffer, shared by board and demo."""

from math import isfinite

ADC_MIN_MV = 150
ADC_MAX_MV = 2450


def finite_number(value):
    return type(value) in (int, float) and isfinite(value)


def check_period(period_s):
    if not finite_number(period_s) or period_s < 1:
        raise ValueError("PERIOD_S must be a finite number of at least 1 second")


def check_curve(points, lower, upper=None):
    """Require a usable, strictly monotonic response within the ADC window."""
    if not points:
        return
    if len(points) < 2:
        raise ValueError("At least two calibration points are required")
    direction = 0
    for i, (mv, value) in enumerate(points):
        if not finite_number(mv) or not finite_number(value):
            raise ValueError("Calibration points must contain finite numbers")
        if not ADC_MIN_MV <= mv <= ADC_MAX_MV or value < lower:
            raise ValueError("Calibration point outside supported range")
        if upper is not None and value > upper:
            raise ValueError("Reference value outside supported range")
        if i:
            old_mv, old_value = points[i - 1]
            step = 1 if value > old_value else -1
            if mv <= old_mv or value == old_value or (direction and direction != step):
                raise ValueError("Calibration points must be strictly monotonic")
            direction = step


def convert(mv, points):
    if mv is None:
        return None, "read_error"
    if not ADC_MIN_MV <= mv <= ADC_MAX_MV:
        return None, "adc_range"
    if not points:
        return None, "uncalibrated"
    for (a, x), (b, y) in zip(points, points[1:]):
        if a <= mv <= b:
            return round(x + (mv - a) * (y - x) / (b - a), 2), "ok"
    return None, "outside_calibration"


class Monitor:
    def __init__(self, device, source, session, capacity, ph_curve, turbidity_curve, limits):
        if not all(isinstance(key, str) and key.strip() for key in (device, source, session)):
            raise ValueError("Device, source and session identifiers must be non-empty text")
        if type(capacity) is not int or capacity < 1:
            raise ValueError("CAPACITY must be a positive integer")
        check_curve(ph_curve, 0, 14)
        check_curve(turbidity_curve, 0)
        for field, (low, high) in limits.items():
            if field not in ("temp_c", "ph", "turbidity_ntu"):
                raise ValueError("Unsupported threshold field")
            if any(bound is not None and not finite_number(bound) for bound in (low, high)):
                raise ValueError("Thresholds must be finite numbers or None")
            if low is not None and high is not None and low > high:
                raise ValueError("Invalid threshold interval")
        self.device, self.source, self.session = device, source, session
        self.capacity = capacity
        self.ph_curve, self.turbidity_curve, self.limits = ph_curve, turbidity_curve, limits
        self.rows = []
        self.sequence = 0

    def add(self, uptime_ms, temp, ph_mv, turbidity_mv):
        ph_mv = ph_mv if finite_number(ph_mv) else None
        turbidity_mv = turbidity_mv if finite_number(turbidity_mv) else None
        ph, ph_state = convert(ph_mv, self.ph_curve)
        ntu, turb_state = convert(turbidity_mv, self.turbidity_curve)
        if not finite_number(temp) or not -55 <= temp <= 125:
            temp = None
        self.sequence += 1
        row = dict(seq=self.sequence, uptime_ms=uptime_ms, temp_c=temp,
                   ph_mv=ph_mv, ph=ph, turbidity_mv=turbidity_mv, turbidity_ntu=ntu,
                   temp_state="ok" if temp is not None else "read_error",
                   ph_state=ph_state, turbidity_state=turb_state, alerts=[])
        for field, (low, high) in self.limits.items():
            value = row[field]
            if value is not None and ((low is not None and value < low) or
                                      (high is not None and value > high)):
                row["alerts"].append(field)
        if len(self.rows) == self.capacity:
            self.rows.pop(0)
        self.rows.append(row)
        return row
