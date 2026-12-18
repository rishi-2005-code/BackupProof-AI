import pytest
from backend.engine.additional_temporal_validation import DATA,EXTRA,DELHI,additional,validate,external

def test_new_sources():
    r=additional(EXTRA.read_bytes())
    assert len(r)==16 and sum(x["chest"] is not None for x in r)==15
    assert r[-1]["chest"] is None and r[-1]["total"]==54150
    assert external(DELHI.read_bytes())["lok_nayak"]["casualty_total"]==217349

def test_frozen_temporal_evaluation():
    r=validate(DATA.read_bytes(),EXTRA.read_bytes())
    for field,n in (("chest",15),("total",16)):
        o=r["outcomes"][field]
        assert o["selected_metrics"]["n"]==n
        assert o["frozen_selected"]=="persistence"
        assert o["last_target_sentinel_passed"]
        assert o["bands"][-1]["status"]=="insufficient_calibration"
        assert o["rows"][0]["month"]=="2025-03"
        assert o["bands"][0]["covered"]<=o["bands"][1]["covered"]<=n

def test_reject_modified_source():
    with pytest.raises(ValueError,match="Frozen dataset changed"):
        validate(DATA.read_bytes()+b"\n",EXTRA.read_bytes())
    with pytest.raises(ValueError,match="disagree"):
        additional(EXTRA.read_bytes().replace(b"56991,56991",b"56991,56990",1))
