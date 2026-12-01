"""Tell the task which connection a role is really on after a runtime switch.

A task freezes its model snapshot (``core.model_api_identity``) at start.  When
the failover engine (``core.failover_engine``) moves a role to a backup
connection mid-run, nothing used to reach the task itself: only Excel wrote a
log line, and the top-bar model pill kept showing the connection the task
started on.

Each runner thread enters ``connection_switch_reporting`` with a callback that
puts a ``ConnectionSwitchMsg`` on its own queue (``core.runner_base``).
``engine_dispatcher.build_role_engine`` captures the callback active on the
building thread, the same way it captures the task's key overrides, and calls
it on every switch — so every surface that goes through the failover engine
reports, without each runner wiring its own ``on_switch``.
"""

from __future__ import annotations

import threading
from contextlib import contextmanager
from typing import Callable, Iterator

# (role, connection_id, connection_label, model)
SwitchReporter = Callable[[str, str, str, str], None]

_LOCAL = threading.local()


@contextmanager
def connection_switch_reporting(reporter: SwitchReporter | None) -> Iterator[None]:
    """Report runtime connection switches made on this thread to ``reporter``."""
    previous = getattr(_LOCAL, "reporter", None)
    _LOCAL.reporter = reporter
    try:
        yield
    finally:
        _LOCAL.reporter = previous


def current_switch_reporter() -> SwitchReporter | None:
    """The reporter active on the calling thread, captured before work moves to a pool."""
    return getattr(_LOCAL, "reporter", None)
