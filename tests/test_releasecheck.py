import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import releasecheck  # noqa: E402

KEY = b"s" + b"k-or-v1-" + b"0123456789abcdef" * 4  # made up, and split so the file holds no key-shaped text


def found(data: bytes, keys=(), names=None) -> bool:
    return bool(releasecheck.scan(data, list(keys), names))


def test_a_key_standing_alone_is_found():
    assert found(b"key: " + KEY + b"\n")
    assert found(b'{"k": "' + KEY + b'"}')
    assert found(b"token ghp_" + b"A" * 36 + b" x")
    assert found(b"API_KEY = " + b'"' + b"abcdefghijklmnop" + b'"')


def test_a_match_inside_base64_or_prose_is_not_a_key():
    assert not found(b"AAAAwJ2YST" + KEY + b"+/AAAA")
    assert not found(b"the tas" + b"k-relative-explicit-pair-0001 run")


def test_an_env_key_value_is_found_anywhere():
    assert found(b"AAAA" + KEY + b"AAAA", keys=[KEY])


def test_denylisted_words_match_whole_words_only():
    import re
    names = [re.compile(rb"(?i)(?<![a-z0-9])word(?![a-z0-9])")]
    assert found(b"a Word here", names=names)
    assert not found(b"swordfish", names=names)


def test_only_gitlab_and_github_no_reply_addresses_pass():
    assert releasecheck.NOREPLY.match("12345-someone@users.noreply.gitlab.com")
    assert releasecheck.NOREPLY.match("12345+someone@users.noreply.github.com")
    assert not releasecheck.NOREPLY.match("someone@example.com")
    assert not releasecheck.NOREPLY.match("someone@users.noreply.github.com.example.com")
