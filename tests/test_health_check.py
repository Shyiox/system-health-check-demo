import health_check as hc

def test_summarize_ok():
    results = [hc.CheckResult("a", hc.STATUS_OK, "ok", {})]
    status, code = hc.summarize(results)
    assert status == hc.STATUS_OK
    assert code == hc.EXIT_OK

def test_summarize_warn():
    results = [
        hc.CheckResult("a", hc.STATUS_OK, "ok", {}),
        hc.CheckResult("b", hc.STATUS_WARN, "warn", {}),
    ]
    status, code = hc.summarize(results)
    assert status == hc.STATUS_WARN
    assert code == hc.EXIT_WARN

def test_summarize_fail():
    results = [
        hc.CheckResult("a", hc.STATUS_WARN, "warn", {}),
        hc.CheckResult("b", hc.STATUS_FAIL, "fail", {}),
    ]
    status, code = hc.summarize(results)
    assert status == hc.STATUS_FAIL
    assert code == hc.EXIT_FAIL

def test_run_checks_includes_disk():
    payload = hc.run_checks(min_disk_free_pct=0.1, url=None, timeout=1.0, file_path=None)
    assert "checks" in payload
    names = [c["name"] for c in payload["checks"]]
    assert "disk_free" in names

def test_check_url_with_fake_fetch_ok():
    def fake_fetch(url, timeout):
        return (200, 12.3)
    r = hc.check_url("https://example.com", 1.0, fetch=fake_fetch)
    assert r.status == hc.STATUS_OK
