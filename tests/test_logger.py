from utils.logger import setup_logging, get_logger


def test_sensitive_data_is_redacted_from_console_and_file(
    tmp_path,
    capsys,
):
    logger = setup_logging(log_dir=str(tmp_path))
    child_logger = get_logger("privacy_test")

    fake_values = [
        "Aadhaar: 123456789012",
        "PAN: ABCDE1234F",
        "Mobile: 9876543210",
        "Bank Account: 1234567890123456",
    ]

    try:
        child_logger.info("Test sensitive data: %s", " | ".join(fake_values))

        for handler in logger.handlers:
            handler.flush()

        console_output = capsys.readouterr().err
        log_file = tmp_path / "app.log"
        file_output = log_file.read_text(encoding="utf-8")

        for secret in [
            "123456789012",
            "ABCDE1234F",
            "9876543210",
            "1234567890123456",
        ]:
            assert secret not in console_output
            assert secret not in file_output

    finally:
        for handler in logger.handlers[:]:
            handler.close()

        logger.handlers.clear()


def test_repeated_setup_closes_old_handlers(tmp_path):
    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"

    logger = setup_logging(log_dir=str(first_dir))
    old_handlers = logger.handlers[:]

    old_file_handlers = [
        handler
        for handler in old_handlers
        if isinstance(handler, __import__("logging").FileHandler)
    ]

    assert len(old_file_handlers) == 1

    setup_logging(log_dir=str(second_dir))

    try:
        assert len(logger.handlers) == 2

        for handler in old_file_handlers:
            assert handler.stream is None

        child_logger = get_logger("repeat_test")
        child_logger.info("Repeated initialization test")

        for handler in logger.handlers:
            handler.flush()

        assert (second_dir / "app.log").exists()

    finally:
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
            handler.close()


def test_exception_traceback_is_redacted_from_console_and_file(
    tmp_path,
    capsys,
):
    logger = setup_logging(log_dir=str(tmp_path))
    child_logger = get_logger("exception_privacy_test")

    secret = "ABCDE1234F"

    try:
        try:
            raise ValueError(f"Sensitive test value: {secret}")
        except ValueError:
            child_logger.exception("A test exception occurred")

        for handler in logger.handlers:
            handler.flush()

        console_output = capsys.readouterr().err
        file_output = (tmp_path / "app.log").read_text(
            encoding="utf-8"
        )

        assert secret not in console_output
        assert secret not in file_output

    finally:
        for handler in logger.handlers[:]:
            handler.close()
        logger.handlers.clear()
