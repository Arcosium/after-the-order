from decimal import Decimal as D
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from replay import exit_split, fit_rule, partial_buy, shared_exit


def test_cutoff_uses_training_labels():
    # Move the boundary away from the WLD example and leave a gap in the clock.
    cases = [(t, n, n + (t <= 70) >= 2) for t in (60, 65, 70, 80, 85) for n in range(3)]
    assert fit_rule(cases) == (0, 70, 2)
    assert fit_rule([row for row in cases if row[0] != 70]) == (0, 65, 2)


def test_separate_reductions_from_increases():
    net, leg = D("24.10"), D("61.78")
    assert exit_split(net, leg, None) is None
    for fill in [D(0), D(10), net]:
        assert exit_split(net, leg, fill) == (net - fill, D("37.68"))
    assert exit_split(-net, leg, D(0)) == (0, leg)
    assert exit_split(leg, net, net) == (0, 0)
    for bad in [D("-1"), D("24.11"), D("NaN")]:
        with pytest.raises(ValueError):
            exit_split(net, leg, bad)


def test_partial_buy_has_indistinguishable_pairs():
    q = [D(5000)/84/D(p) for p in ("-.8883", "-.8980", ".9635", "1.0319", "1.5693")]
    for fill in ("8.61", "9", "9.32"):
        assert partial_buy(q, 1052, D(fill)) == (993, 993)
    for fill in ("0", "8.60", "9.33", "10"):
        assert partial_buy(q, 1052, D(fill)) == (0, 0)
    for invalid in ("-1", "38", "NaN"):
        with pytest.raises(ValueError):
            partial_buy(q, 1052, D(invalid))


def test_one_position_cannot_be_spent_twice():
    net = D("24.10")
    for first, second in [(D(61), D(57)), (D(57), D(61))]:
        assert shared_exit(net, first, second, None) == (net, None)
        for fill in [D(0), D(10), net]:
            assert shared_exit(net, first, second, fill) == (net, net-fill)
    assert shared_exit(net, D(7), D(12), D(7)) == (7, 12)
    assert shared_exit(-net, D(7), D(12), D(0)) == (0, 0)
    with pytest.raises(ValueError):
        shared_exit(net, D(7), D(12), D(8))


def test_experiments_offline():
    url = (Path(__file__).parents[1] / "prototype/index.html").resolve().as_uri()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(offline=True, viewport={"width": 390, "height": 844})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url)
            assert "0 of 120" in page.inner_text("#coverage")
            page.click('[aria-controls="partial"]')
            assert "Inventory\tFull\tPartial" in page.inner_text("#pair").splitlines()
            assert "993 / 4,564" in page.inner_text("#floor")
            assert "1,986" in page.inner_text("#refit")
            page.click("#unknownBuy")
            assert page.is_disabled("#buy") and "paused" in page.inner_text("#floor")
            page.click("#ten")
            assert "Inventory\tFull\tFull" in page.inner_text("#pair").splitlines()
            assert page.inner_text("#floor").startswith("0 /")
            page.locator("#buy").press("Home")
            assert "Inventory\tPartial\tPartial" in page.inner_text("#pair").splitlines()
            assert "Original errors: 1,986" in page.inner_text("#refit")
            page.click('[aria-controls="shared"]')
            assert page.inner_text("#duplicated") == "48.20 WLD"
            assert page.inner_text("#pooled") == "24.10 WLD"
            for priority in ("7", "8"):
                page.select_option("#priority", priority)
                assert page.inner_text("#firstLabel") == f"Sep {priority} fill"
                for fill, left in [("max","0.00 WLD"), ("10","14.10 WLD"), ("unknown","Pending"), ("0","24.10 WLD")]:
                    page.select_option("#firstFill", fill)
                    assert page.inner_text("#remaining") == left
            page.click('[aria-controls="markets"]')
            assert "WLD" in page.inner_text("#sampleNet")
            assert page.inner_text("#sampleCap") == "0 WLD"
            page.select_option("#period", "1")
            assert page.locator("#sample option").count() == 4
            assert "NEAR" in page.inner_text("#sampleClaim")
            for gain, hits, full in [("50", 27, 27), ("25", 98, 89)]:
                page.select_option("#gain", gain)
                assert page.locator("#sample option").count() == hits
                assert page.inner_text("#marketRows .highlight td:last-child") == str(full)
            page.click("#proofLink")
            assert page.is_visible("#markets-proof") and page.url.endswith("#markets-proof")
            assert not errors
        finally:
            browser.close()


def test_replay_offline():
    url = (Path(__file__).parents[1] / "prototype/index.html").resolve().as_uri()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(offline=True)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url)
        assert page.inner_text("#cap") == "0.00"
        assert page.inner_text("#hold") == "Long 24.10 WLD"
        assert page.inner_text("#retire") == "Short 37.68 WLD"
        page.select_option("#fill", "unknown")
        assert page.inner_text("#hold") == "Unconfirmed"
        assert "paused" in page.inner_text("#effect")
        page.select_option("#fill", "10")
        assert "exceeds" in page.inner_text("#effect")
        page.click("#edge")
        assert page.inner_text("#summary").startswith("39.01%")
        assert page.inner_text("#overlap").startswith("453 ")
        assert page.inner_text("#hold") == "Long 14.10 WLD"
        assert page.inner_text("#retire") == "Short 37.68 WLD"
        page.select_option("#fill", "max")
        assert page.inner_text("#hold") == "0.00 WLD"
        assert "37.68 WLD" in page.inner_text("#effect")
        page.click("#next")
        assert page.inner_text("#cap") == "0.00"
        page.click("#reset")
        assert page.input_value("#fill") == "0"
        page.click("#single")
        assert page.inner_text("#cap") == "53.18"
        page.click("#solve")
        assert page.inner_text("#cap") == "61.78"
        assert page.inner_text("#edits") == "2 changes"
        assert page.is_checked("#sep3") and page.input_value("#activation") == "1052"
        assert page.is_visible("#miss") and page.is_visible("#gapMiss")
        page.click("#back")
        assert not page.is_visible("#miss") and page.is_visible("#gapMiss")
        assert page.inner_text("#cap") == "61.78"
        page.click("#challenge")
        assert page.input_value("#activation") == "1048" and page.is_visible("#gapMiss")
        page.locator("#activation").press("End")
        assert not page.is_visible("#gapMiss")
        page.click("#edge")
        page.click("#next")
        assert page.is_visible("#uncertain") and page.inner_text("#cap") == "53.18"
        assert page.evaluate("[even,odd,gap].map(x=>[x.count,x.simple,x.errors,x.deferred,x.wrong])") == [
            [2284,74,2,2,0], [2280,74,0,2,0], [240,27,66,120,0]]
        assert page.evaluate("[even,odd,gap].map(x=>x.rules.map(r=>r.cutoff))") == [
            [1051,1052], [1052,1053], list(range(1019,1080))]
        page.click("#reset")
        assert page.inner_text("#cap") == "0.00"
        assert page.evaluate("results.map(x=>[x.total,x.full])") == [[1,0], [1142,0], [2281,1987], [1140,1140]]
        # Independently check every JS state by allocating each wall-clock second in sequence.
        states = page.evaluate("""() => Array.from({length:4564},(_,i)=>
            replay(60+Math.floor(i/4),!!(i&1),!!(i&2)).capacity)""")
        unit = D(5000) / 84
        for i, actual in enumerate(states):
            left = unit / D(".9635")
            net = left + unit / D("1.0319")
            if not i & 1:
                net -= unit / D(".8883")
            if not i & 2:
                net -= unit / D(".8980")
            sold = D(0)
            for sec in range(1048, 1053):
                if sec == max(1048, 60 + i // 4):
                    net += unit / D("1.5693")
                take = min(left, max(D(0), net))
                sold, left, net = sold + take, left - take, net - take
            assert abs(float(sold) - actual) < 1e-10
        for width in [320, 390, 768, 1024, 1440]:
            page.set_viewport_size({"width": width, "height": 844})
            page.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
            for control in ["#edge", "#solve", "#challenge", "#reset"]:
                page.click(control)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors
        browser.close()
