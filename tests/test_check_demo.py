import pytest

from scripts.check_demo import CHAIN, check, wait_for_report


def test_retries_until_the_api_answers():
    replies = [OSError(), OSError(), {"ok": True}]

    def get(url):
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    waits = []
    assert wait_for_report("url", 5, 2, get, waits.append) == {"ok": True}
    assert waits == [2, 2]


def test_gives_up_after_the_last_attempt():
    def get(url):
        raise OSError()

    waits = []
    with pytest.raises(SystemExit, match="did not become ready"):
        wait_for_report("url", 3, 1, get, waits.append)
    assert waits == [1, 1]


def test_only_the_expected_chain_passes():
    check({"causal_chain": CHAIN})
    with pytest.raises(SystemExit, match="unexpected diagnosis"):
        check({"causal_chain": ["web"]})
