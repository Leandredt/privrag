import numpy as np
import pytest

from privrag.crypto import make_context


@pytest.fixture(scope="session")
def ctx():
    """One private context for the whole test session (keygen takes a few seconds)."""
    return make_context()


@pytest.fixture
def rng():
    return np.random.default_rng(42)
