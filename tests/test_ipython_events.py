# Adapted from IPython/tests/test_events.py (BSD-3-Clause).
import pytest
from unittest.mock import Mock


@pytest.fixture
def em(ip): return ip.events


@pytest.mark.parametrize('exc', [ValueError, KeyboardInterrupt])
def test_cb_error(em, exc, capsys):
    em.register('pre_execute', Mock(side_effect=exc))
    em.trigger('pre_execute')
    assert 'Error in callback' in capsys.readouterr().out


def test_register_unregister(em):
    cb = Mock()

    em.register("pre_execute", cb)
    em.trigger("pre_execute")
    assert cb.call_count == 1

    em.unregister("pre_execute", cb)
    em.trigger("pre_execute")
    assert cb.call_count == 1


def test_bare_function_missed_unregister(em):
    def cb1():
        ...

    def cb2():
        ...

    em.register("pre_execute", cb1)
    with pytest.raises(ValueError):
        em.unregister("pre_execute", cb2)
    em.unregister("pre_execute", cb1)

def test_unregister_during_callback(em):
    invoked = [False] * 3

    def func1(*_):
        invoked[0] = True
        em.unregister("pre_execute", func1)
        em.register("pre_execute", func3)

    def func2(*_):
        invoked[1] = True
        em.unregister("pre_execute", func2)

    def func3(*_):
        invoked[2] = True

    em.register("pre_execute", func1)
    em.register("pre_execute", func2)

    em.trigger("pre_execute")
    assert [True, True, False] == invoked
    assert [func3] == em.callbacks["pre_execute"]
