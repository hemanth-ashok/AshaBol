from datetime import date, timedelta
import pytest
from backend.schemas import empty_record
from backend.validators import validate_record, missing_fields

TODAY=date(2026,11,29)

def put(record,key,value):
    record[key]={"value":value,"status":"heard","source":"test","reason":""}

@pytest.mark.parametrize("key,low,high", [
    ("age_years",12,50),("months_pregnant",1,9),("bp_systolic",70,250),
    ("bp_diastolic",40,150),("weight_kg",30,150),("haemoglobin_g_dl",3.0,18.0),
])
def test_range_boundaries_are_valid(key,low,high):
    for value in (low,high):
        record=empty_record(); put(record,key,value)
        issues=validate_record(record,TODAY)
        assert not any(issue["field"]==key for issue in issues)

@pytest.mark.parametrize("key,value", [
    ("age_years",11),("age_years",51),("months_pregnant",0),("months_pregnant",10),
    ("bp_systolic",69),("bp_systolic",251),("bp_diastolic",39),("bp_diastolic",151),
    ("weight_kg",29),("weight_kg",151),("haemoglobin_g_dl",2.9),("haemoglobin_g_dl",18.1),
])
def test_out_of_range_values_are_check_not_fixed(key,value):
    record=empty_record(); put(record,key,value)
    issues=validate_record(record,TODAY)
    assert record[key]["status"]=="check"
    assert any(issue["field"]==key for issue in issues)
    assert record[key]["value"]==value

def test_systolic_must_be_greater_than_diastolic():
    record=empty_record(); put(record,"bp_systolic",110); put(record,"bp_diastolic",110)
    assert any("greater than" in issue["reason"] for issue in validate_record(record,TODAY))
    assert record["bp_systolic"]["status"]=="check"

def test_bp_110_over_700_is_flagged_as_implausible():
    record=empty_record(); put(record,"bp_systolic",110); put(record,"bp_diastolic",700)
    issues=validate_record(record,TODAY)
    assert record["bp_diastolic"]["status"]=="check"
    assert any("700" in issue["reason"] for issue in issues)

def test_weight_520_is_flagged():
    record=empty_record(); put(record,"weight_kg",520)
    validate_record(record,TODAY)
    assert record["weight_kg"]["status"]=="check"

@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_measurements_are_flagged(value):
    record=empty_record(); put(record,"weight_kg",value)
    issues=validate_record(record,TODAY)
    assert record["weight_kg"]["status"]=="check"
    assert any(issue["field"]=="weight_kg" for issue in issues)

def after_validate(record,today):
    validate_record(record,today)
    return "check"

def test_visit_must_be_today_or_within_90_days():
    record=empty_record(); put(record,"next_visit_date",(TODAY+timedelta(days=91)).isoformat())
    assert validate_record(record,TODAY)
    assert record["next_visit_date"]["status"]=="check"

def test_required_fields_are_reported_missing_in_order():
    record=empty_record()
    assert missing_fields(record)==["name","age_years","months_pregnant","bp_systolic","bp_diastolic","weight_kg","haemoglobin_g_dl","iron_tablets_given","next_visit_date"]
