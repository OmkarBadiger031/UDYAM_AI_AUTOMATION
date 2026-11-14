"""Tests for NIC mapper (offline)."""

from ai.nic_mapper import NICMapper, NICRecommendation, NICMappingResult


def test_nic_recommendation_to_dict():
    rec = NICRecommendation(
        code="62011",
        description="Computer programming",
        confidence=0.9,
        reasoning="Fits software dev",
        is_primary=True,
        needs_confirmation=False,
        source="test",
    )
    d = rec.to_dict()
    assert d["code"] == "62011"
    assert d["is_primary"] is True


def test_nic_mapping_result_needs_confirmation():
    result = NICMappingResult()
    result.primary = NICRecommendation("62011", "desc", 0.9, "reason", True, True)
    mapper = NICMapper()
    assert mapper.needs_confirmation(result) is True

    result2 = NICMappingResult()
    result2.primary = NICRecommendation("62011", "desc", 0.9, "reason", True, False)
    assert mapper.needs_confirmation(result2) is False

    result3 = NICMappingResult()
    result3.additional.append(NICRecommendation("63111", "desc", 0.8, "reason", False, True))
    assert mapper.needs_confirmation(result3) is True
