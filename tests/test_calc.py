import pytest

from truerate.calc import (CalcError, Fee, compute_cost, cost_schedule, emi_flat, emi_reducing,
                           implied_reducing_rate_pct, monthly_irr, round_half_up, schedule)


# RBI circular RBI/2024-25/18, Annex B and Annex C worked example
def test_rbi_example_emi():
    assert emi_reducing(20000, 15, 24) == pytest.approx(969.73, abs=0.005)


def test_rbi_example_apr():
    # Fees 400 as given in the illustration (treated as all-in, no GST added).
    c = compute_cost(20000, 24, quoted_rate_pct=15, rate_type="reducing",
                     fees=[Fee("processing_fee", 400, gst_applicable=False)])
    assert round(c.emi, 2) == 969.73
    assert c.net_disbursed == 19600
    assert round(c.apr_pct, 2) == 17.07
    assert round(c.apr_no_fees_pct, 2) == 15.00
    assert c.emi_source == "computed_reducing"


def test_rbi_annex_c_schedule():
    rows = schedule(20000, 15, 24)
    assert len(rows) == 24
    r1, r2, r24 = rows[0], rows[1], rows[23]
    assert (r1["outstanding"], r1["principal"], r1["interest"], r1["instalment"]) == (20000, 720, 250, 970)
    assert (r2["outstanding"], r2["principal"], r2["interest"]) == (19280, 729, 241)
    assert (r24["outstanding"], r24["principal"], r24["interest"]) == (958, 958, 12)
    assert r24["instalment"] == 970


def test_flat_rate_example():
    assert emi_flat(50000, 18, 12) == pytest.approx(4916.67, abs=0.005)
    c = compute_cost(50000, 12, quoted_rate_pct=18, rate_type="flat")
    assert round(c.emi, 2) == 4916.67
    assert 31.5 < c.apr_pct < 32.5  # "about 32%"
    assert c.apr_pct == pytest.approx(c.apr_no_fees_pct)
    assert c.total_repayable == pytest.approx(59000)


def test_apr_is_monthly_irr_times_12_not_compounded():
    c = compute_cost(20000, 24, quoted_rate_pct=15, fees=[])
    r = monthly_irr(20000, [(m, c.emi) for m in range(1, 25)])
    assert c.apr_pct == pytest.approx(r * 1200)
    assert c.apr_pct == pytest.approx(15.0, abs=1e-6)


def test_gst_added_and_without_gst_apr():
    c = compute_cost(20000, 24, quoted_rate_pct=15, fees=[Fee("processing_fee", 400)])
    assert c.upfront_fees_gst == pytest.approx(72)
    assert c.net_disbursed == pytest.approx(19528)
    assert round(c.apr_without_gst_pct, 2) == 17.07
    assert c.apr_pct > c.apr_without_gst_pct


def test_gst_included_fee_not_double_counted():
    c = compute_cost(20000, 24, quoted_rate_pct=15, fees=[Fee("processing_fee", 472, gst_included=True)])
    assert c.upfront_fees_total == pytest.approx(472)
    assert c.upfront_fees_base == pytest.approx(400)
    assert round(c.apr_without_gst_pct, 2) == 17.07


def test_configurable_gst():
    c = compute_cost(20000, 24, quoted_rate_pct=15, fees=[Fee("x", 400)], gst_pct=0)
    assert round(c.apr_pct, 2) == 17.07


def test_third_party_fee_counted():
    c = compute_cost(20000, 24, quoted_rate_pct=15,
                     fees=[Fee("insurance_addon", 400, gst_applicable=False, third_party=True)])
    assert round(c.apr_pct, 2) == 17.07


def test_emi_input_takes_priority():
    c = compute_cost(50000, 12, quoted_rate_pct=18, rate_type="flat", emi=4917)
    assert c.emi == 4917 and c.emi_source == "input"
    assert implied_reducing_rate_pct(50000, 4917, 12) == pytest.approx(c.apr_no_fees_pct)


def test_bullet_model():
    c = compute_cost(100000, 12, quoted_rate_pct=12, payment_model="bullet")
    assert c.total_repayable == pytest.approx(112000)
    # one payment at month 12: (1+r)^12 = 1.12 -> r = 0.9489% -> APR 11.39%
    assert c.apr_pct == pytest.approx(((1.12 ** (1 / 12)) - 1) * 1200, rel=1e-9)
    assert cost_schedule(c)[0]["instalment"] == 112000


def test_zero_rate():
    c = compute_cost(12000, 12, quoted_rate_pct=0, fees=[Fee("processing_fee", 600, gst_applicable=False)])
    assert c.emi == pytest.approx(1000)
    assert c.apr_no_fees_pct == pytest.approx(0, abs=1e-6)
    assert c.apr_pct > 9  # "0% interest" with a fee still costs money


@pytest.mark.parametrize("kwargs,code", [
    (dict(principal=0, tenure_months=12, quoted_rate_pct=10), "bad_principal"),
    (dict(principal=1000, tenure_months=0, quoted_rate_pct=10), "bad_tenure"),
    (dict(principal=1000, tenure_months=12), "missing_emi_or_rate"),
    (dict(principal=1000, tenure_months=12, quoted_rate_pct=10, fees=[Fee("x", 2000)]), "fees_exceed_principal"),
    (dict(principal=1000, tenure_months=12, emi=-5), "bad_emi"),
])
def test_errors(kwargs, code):
    p, n = kwargs.pop("principal"), kwargs.pop("tenure_months")
    with pytest.raises(CalcError) as e:
        compute_cost(p, n, **kwargs)
    assert e.value.code == code


def test_schedule_sums_and_ends_at_zero():
    c = compute_cost(100000, 24, quoted_rate_pct=14)
    rows = cost_schedule(c)
    assert sum(r["principal"] for r in rows) == pytest.approx(100000, abs=12)
    assert rows[-1]["outstanding"] == rows[-1]["principal"]


def test_round_half_up():
    assert round_half_up(0.5) == 1 and round_half_up(1.5) == 2 and round_half_up(2.5) == 3
