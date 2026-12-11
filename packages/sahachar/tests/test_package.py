"""The engine package exists and says which version it is."""

from importlib.metadata import version

import sahachar


def test_the_package_states_its_version():
    assert sahachar.__version__ == version("sahachar")
