from types import SimpleNamespace

import main


def test_dry_run_exits_before_browser_launch(monkeypatch):
    monkeypatch.setenv("DRY_RUN", "true")

    monkeypatch.setattr(
        main,
        "step1_load_config",
        lambda: SimpleNamespace(block_final_submit=True),
    )
    monkeypatch.setattr(main, "step2_read_txt", lambda: "Synthetic test data")
    monkeypatch.setattr(main, "step3_extract_non_sensitive", lambda text: {})
    monkeypatch.setattr(
        main,
        "step4_process_with_gemini",
        lambda text: SimpleNamespace(success=True),
    )
    monkeypatch.setattr(
        main,
        "step5_generate_structured_json",
        lambda result: {"synthetic": True},
    )
    monkeypatch.setattr(main, "step6_validate_information", lambda *args: {})
    monkeypatch.setattr(main, "step7_identify_missing_invalid", lambda value: [])
    monkeypatch.setattr(
        main,
        "step8_generate_nic_recommendations",
        lambda data: SimpleNamespace(success=True),
    )
    monkeypatch.setattr(main, "step9_request_nic_confirmation", lambda result: True)
    monkeypatch.setattr(main, "step10_generate_validation_report", lambda *args: None)
    monkeypatch.setattr(main, "step11_pause_if_missing", lambda value: False)

    class FakeReportGenerator:
        pass

    monkeypatch.setattr(main, "ReportGenerator", FakeReportGenerator)

    captured = {}

    def capture_execution_report(**kwargs):
        captured.update(kwargs)

    monkeypatch.setattr(
        main,
        "step23_generate_execution_report",
        capture_execution_report,
    )

    def forbidden_browser_launch(*args, **kwargs):
        raise AssertionError("Browser must not launch during dry run")

    monkeypatch.setattr(main, "BrowserManager", forbidden_browser_launch)

    assert main.main() == 0
    assert captured["status"] == "dry_run_completed"
    assert captured["browser"] is None
    assert captured["review_result"] is None
