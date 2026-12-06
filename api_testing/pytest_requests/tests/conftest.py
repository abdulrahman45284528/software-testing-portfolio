import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--run-live",
        action="store_true",
        default=False,
        help="Execute JSONPlaceholder tests that require internet access.",
    )


def pytest_collection_modifyitems(config, items):
    if config.getoption("--run-live"):
        return
    skip_live = pytest.mark.skip(reason="external service: opt in with --run-live")
    for item in items:
        if "live" in item.keywords:
            item.add_marker(skip_live)
