"""Tests for business rules engine."""

from validation.business_rules import BusinessRulesEngine
from validation.models import Enterprise, UdyamRegistrationData


def test_business_rules_pan_mandatory():
    data = UdyamRegistrationData()  # no PAN
    engine = BusinessRulesEngine(data)
    violations = engine.evaluate_all()
    assert any(v.rule == "PAN_MANDATORY" for v in violations)


def test_business_rules_nic_required():
    data = UdyamRegistrationData()  # no NIC
    engine = BusinessRulesEngine(data)
    violations = engine.evaluate_all()
    assert any(v.rule == "NIC_REQUIRED" for v in violations)


def test_business_rules_employee_required():
    data = UdyamRegistrationData()  # no employees
    engine = BusinessRulesEngine(data)
    violations = engine.evaluate_all()
    assert any(v.rule == "EMPLOYEE_COUNT_REQUIRED" for v in violations)


def test_business_rules_one_registration_warning():
    data = UdyamRegistrationData(
        enterprise=Enterprise(previous_registration="EM-II-12345")
    )
    engine = BusinessRulesEngine(data)
    violations = engine.evaluate_all()
    assert any(v.rule == "ONE_REGISTRATION" for v in violations)


def test_business_rules_to_dict():
    data = UdyamRegistrationData()
    engine = BusinessRulesEngine(data)
    engine.evaluate_all()
    d = engine.to_dict()
    assert isinstance(d, list)
    if d:
        assert "rule" in d[0]
        assert "message" in d[0]
        assert "severity" in d[0]
