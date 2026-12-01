from unittest.mock import Mock

from app.events import EventBus


def test_subscribers_receive_payload():
    bus, handler = EventBus(), Mock()
    bus.subscribe("x", handler)
    bus.publish("x", {"a": 1})
    handler.assert_called_once_with({"a": 1})


def test_other_events_are_not_delivered():
    bus, handler = EventBus(), Mock()
    bus.subscribe("x", handler)
    bus.publish("y", 1)
    handler.assert_not_called()


def test_broken_handler_does_not_stop_the_others():
    bus, good = EventBus(), Mock()
    bus.subscribe("x", Mock(side_effect=RuntimeError("boom")))
    bus.subscribe("x", good)
    bus.publish("x", 1)
    good.assert_called_once_with(1)
