import pytest


def pytest_addoption(parser):
    parser.addoption("--runslow", action="store_true", default=False,
                     help="also run the long exact-geometry checks")


def pytest_collection_modifyitems(config, items):
    if config.getoption("--runslow"):
        return
    skip = pytest.mark.skip(reason="slow exact-geometry check: use --runslow")
    for item in items:
        if "slow" in item.keywords:
            item.add_marker(skip)
