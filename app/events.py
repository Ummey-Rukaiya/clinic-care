"""Observer pattern (behavioral): a tiny publish/subscribe event bus."""
import logging

log = logging.getLogger(__name__)


class EventBus:
    """The Subject. Handlers are the Observers."""

    def __init__(self):
        self._handlers = {}

    def subscribe(self, event_name, handler):
        self._handlers.setdefault(event_name, []).append(handler)

    def publish(self, event_name, payload):
        for handler in self._handlers.get(event_name, []):
            try:
                handler(payload)
            except Exception:  # one broken observer must not break a booking
                log.exception("handler failed for %s", event_name)
