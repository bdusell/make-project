import datetime
from typing import Any

import pytest

from make_project import pins


def fake_fetch(url: str) -> Any:
    if url == pins.DEBIAN_TAGS_URL:
        return {
            'results': [
                {'name': '12.15-slim', 'digest': 'sha256:12'},
                {'name': '13.8-slim', 'digest': 'sha256:138'},
                {'name': '13.10-slim', 'digest': 'sha256:1310'},
                {'name': 'trixie-slim', 'digest': 'sha256:t'},
                {'name': '13.9-slim-foo', 'digest': 'sha256:x'},
            ]
        }
    if url == pins.PYTHON_CYCLES_URL:
        return [
            {'cycle': '3.16', 'releaseDate': '2027-10-01', 'latest': '3.16.0'},
            {'cycle': '3.15', 'releaseDate': '2026-10-09', 'latest': '3.15.3'},
        ]
    if url.startswith('https://pypi.org/pypi/'):
        return {'info': {'version': url.split('/')[-2] + '-1.0'}}
    if url.startswith('https://api.github.com/repos/'):
        return {'tag_name': 'v' + url.split('/')[-3]}
    raise AssertionError(url)


def test_lookup_pins() -> None:
    result = pins.lookup_pins(['python'], fake_fetch)
    assert result.debian_image == 'debian:13.10-slim@sha256:1310'
    assert result.python is not None
    assert result.python.uv_version == 'uv-1.0'
    assert result.python.checkout_version == 'vcheckout'


def test_lookup_pins_for_base_only_fetches_just_the_image() -> None:
    urls: list[str] = []

    def recording_fetch(url: str) -> Any:
        urls.append(url)
        return fake_fetch(url)

    result = pins.lookup_pins([], recording_fetch)
    assert result.python is None
    assert urls == [pins.DEBIAN_TAGS_URL]


def test_python_version_ignores_unreleased() -> None:
    assert pins.python_version(fake_fetch, datetime.date(2026, 12, 1)) == '3.15.3'


def test_missing_debian_tag() -> None:
    with pytest.raises(pins.PinLookupError):
        pins.debian_image(lambda url: {'results': []})
