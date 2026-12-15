from fader_start.engine import EdgeDetector

IDLE = [1] * 8


def with_low(*ios):
    b = list(IDLE)
    for i in ios:
        b[i] = 0
    return b


def test_first_read_is_baseline_even_if_start_held_low():
    d = EdgeDetector(80)
    assert d.update(with_low(0), 0.0) == ([], [])  # nič sa nespustí po pripojení


def test_falling_edge_detected_once_for_pulse():
    d = EdgeDetector(80)
    d.update(IDLE, 0.0)
    falls, changes = d.update(with_low(0), 0.03)
    assert falls == [0] and changes == [(0, 1, 0)]
    assert d.update(with_low(0), 0.06) == ([], [])      # drží sa v 0 -> žiadna nová hrana
    falls, changes = d.update(IDLE, 0.5)                # vzostupná hrana nespúšťa nič
    assert falls == [] and changes == [(0, 0, 1)]


def test_continuous_start_triggers_only_at_closing():
    d = EdgeDetector(80)
    d.update(IDLE, 0.0)
    assert d.update(with_low(2), 0.03)[0] == [2]
    for t in range(2, 100):
        assert d.update(with_low(2), t * 0.03)[0] == []


def test_debounce_ignores_bounce():
    d = EdgeDetector(80)
    d.update(IDLE, 0.0)
    assert d.update(with_low(1), 0.030)[0] == [1]
    d.update(IDLE, 0.045)
    assert d.update(with_low(1), 0.060)[0] == []        # odskok do 80 ms
    d.update(IDLE, 0.100)
    assert d.update(with_low(1), 0.200)[0] == [1]       # nový platný impulz


def test_reset_forgets_state():
    d = EdgeDetector(80)
    d.update(IDLE, 0.0)
    d.reset()
    assert d.update(with_low(0), 0.1) == ([], [])
