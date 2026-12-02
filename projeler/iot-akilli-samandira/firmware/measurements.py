"""Measurement conversion and the recent-sample buffer, shared by board and demo."""

ADC_MIN_MV = 150
ADC_MAX_MV = 2450


def check_curve(points, lower, upper=None):
    """Require a usable, strictly monotonic response within the ADC window."""
    if not points:
        return
    if len(points) < 2:
        raise ValueError("At least two calibration points are required")
    direction = 0
    for i, (mv, value) in enumerate(points):
        if not ADC_MIN_MV <= mv <= ADC_MAX_MV or not lower <= value < float("inf"):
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
        if capacity < 1:
            raise ValueError("The history buffer must have room for a sample")
        check_curve(ph_curve, 0, 14)
        check_curve(turbidity_curve, 0)
        for field, (low, high) in limits.items():
            if field not in ("temp_c", "ph", "turbidity_ntu"):
                raise ValueError("Unsupported threshold field")
            if low is not None and high is not None and low > high:
                raise ValueError("Invalid threshold interval")
        self.device, self.source, self.session = device, source, session
        self.capacity = capacity
        self.ph_curve, self.turbidity_curve, self.limits = ph_curve, turbidity_curve, limits
        self.rows = []
        self.sequence = 0

    def add(self, uptime_ms, temp, ph_mv, turbidity_mv):
        ph, ph_state = convert(ph_mv, self.ph_curve)
        ntu, turb_state = convert(turbidity_mv, self.turbidity_curve)
        if temp is not None and not -55 <= temp <= 125:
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
