from causalmind.detection import detect

BASE = [10, 11, 10, 12, 11, 10]


def test_sustained_rise_is_an_incident():
    assert detect(BASE + [60, 65])["status"] == "incident"


def test_recovered_spike_is_a_false_alarm():
    assert detect(BASE + [60, 11])["status"] == "false_alarm"


def test_steady_series_is_normal():
    assert detect(BASE + [11, 10])["status"] == "normal"


def test_short_series_is_not_judged():
    assert detect([1, 2, 3])["status"] == "insufficient_data"
