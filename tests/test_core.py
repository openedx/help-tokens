"""
Tests for the `help-tokens.core` module.
"""

import configparser
import threading

import pytest

# pylint: disable=unused-argument


def test_get_config_value(sample_expert):
    assert sample_expert.get_config_value("pages", "instructor") == "learner:SFD_instructor_dash_help.html"
    assert sample_expert.get_config_value("pages", "course") == "another_book:something_about_course.html"


def test_get_default_value(sample_expert):
    assert sample_expert.get_config_value("pages", "xyzzy") == "learner:index.html"


def test_missing_section(sample_expert):
    with pytest.raises(Exception):
        sample_expert.get_config_value("foobar", "help")


def test_no_token(sample_expert):
    assert sample_expert.get_config_value("pages", None) == "learner:index.html"


def test_url_for_token(sample_expert, book_settings):
    expected = "https://docs.openedx.org/en/latest/learners/SFD_instructor_dash_help.html"
    assert sample_expert.url_for_token("instructor") == expected


def test_no_version(sample_expert, book_settings):
    book_settings.HELP_TOKENS_VERSION = None
    expected = "https://docs.openedx.org/en/latest/learners/SFD_instructor_dash_help.html"
    assert sample_expert.url_for_token("instructor") == expected


def test_language_code(sample_expert, book_settings):
    book_settings.HELP_TOKENS_LANGUAGE_CODE = "fr_CA"
    expected = "https://docs.openedx.org/fr/latest/learners/SFD_instructor_dash_help.html"
    assert sample_expert.url_for_token("instructor") == expected


def test_unknown_language_code(sample_expert, book_settings):
    book_settings.HELP_TOKENS_LANGUAGE_CODE = "xx"
    expected = "https://docs.openedx.org/en/latest/learners/SFD_instructor_dash_help.html"
    assert sample_expert.url_for_token("instructor") == expected


def test_no_language_code(sample_expert, book_settings):
    book_settings.HELP_TOKENS_LANGUAGE_CODE = None
    expected = "https://docs.openedx.org/en/latest/learners/SFD_instructor_dash_help.html"
    assert sample_expert.url_for_token("instructor") == expected


def test_lookup_during_first_read(sample_expert, book_settings, monkeypatch):
    """A lookup made while another thread reads the ini file gets the right URL."""
    reading, done = threading.Event(), threading.Event()
    real_read = configparser.ConfigParser.read
    urls = []

    def blocked_read(self, *args, **kwargs):
        reading.set()
        done.wait(timeout=5)
        return real_read(self, *args, **kwargs)

    monkeypatch.setattr(configparser.ConfigParser, "read", blocked_read)
    reader = threading.Thread(target=lambda: urls.append(sample_expert.url_for_token("instructor")))
    reader.start()
    assert reading.wait(timeout=5)
    # Only the reader thread should block. This thread's lookup reads the file on its own
    # (the reader hasn't published its parser yet), so it needs the real read().
    monkeypatch.setattr(configparser.ConfigParser, "read", real_read)
    try:
        urls.append(sample_expert.url_for_token("instructor"))
    finally:
        done.set()
        reader.join(timeout=5)
    assert not reader.is_alive()
    expected = "https://docs.openedx.org/en/latest/learners/SFD_instructor_dash_help.html"
    assert urls == [expected, expected]
