import pytest

from src import engine

try:
    engine.setup()
    HAS_SDK = True
except FileNotFoundError:
    HAS_SDK = False


@pytest.fixture
def sdk():
    if not HAS_SDK:
        pytest.skip("competition simulator not downloaded")
