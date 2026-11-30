import pytest
from execnb.minipy.interactiveshell import InteractiveShell


@pytest.fixture
def ip(): return InteractiveShell()
