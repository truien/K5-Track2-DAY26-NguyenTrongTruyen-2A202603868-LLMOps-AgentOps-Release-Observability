from lab.canary import StickyRouter



def test_cohort_sticky_when_percent_changes():
    r = StickyRouter()
    sid = next(f"s{i}" for i in range(1000) if 5 <= r.bucket(f"s{i}") < 25)
    r.set_percent(5)
    assert r.assign(sid) == "stable"
    r.set_percent(25)  # bucket < 25 nhưng session đã gán -> không đổi
    assert r.assign(sid) == "stable"
    r.set_percent(0)
    sid2 = next(f"t{i}" for i in range(1000) if r.bucket(f"t{i}") < 5)
    r.set_percent(5)
    assert r.assign(sid2) == "canary"
    r.set_percent(0)
    assert r.assign(sid2) == "canary"


def test_abort_drains_canary_and_routes_new_to_stable():
    r = StickyRouter()
    r.set_percent(100)
    ids = ["b", "a", "c"]
    for s in ids:
        assert r.assign(s) == "canary"
    assert r.abort() == ["a", "b", "c"]
    assert r.assign("a") == "canary"   # session cũ giữ nguyên
    assert r.assign("new") == "stable"
