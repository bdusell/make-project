"""Look up the latest versions of everything that the generated project pins."""

import datetime
import json
import os
import re
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

# Fetches a URL and returns the parsed JSON response. Tests replace it with a fake.
FetchJson = Callable[[str], Any]

DEBIAN_TAGS_URL = (
    'https://hub.docker.com/v2/repositories/library/debian/tags'
    '?page_size=100&name=-slim&ordering=last_updated'
)
PYTHON_CYCLES_URL = 'https://endoflife.date/api/python.json'


class PinLookupError(Exception):
    """Raised when a version cannot be looked up."""


@dataclass(frozen=True)
class PythonPins:
    uv_version: str
    python_version: str
    pytest_version: str
    ruff_version: str
    ty_version: str
    # GitHub Actions release tags, including the leading "v".
    checkout_version: str
    setup_uv_version: str
    cache_version: str


@dataclass(frozen=True)
class Pins:
    # The base image, as tag@digest, such as "debian:13.8-slim@sha256:...".
    debian_image: str
    # This is None unless the project uses Python.
    python: PythonPins | None = None


def fetch_json(url: str) -> Any:
    headers = {'User-Agent': 'make-project', 'Accept': 'application/json'}
    # This raises the rate limit of the GitHub API, but is not required.
    token = os.environ.get('GITHUB_TOKEN')
    if token and url.startswith('https://api.github.com/'):
        headers['Authorization'] = f'Bearer {token}'
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except OSError as error:
        raise PinLookupError(f'could not fetch {url}: {error}') from error


def pypi_version(package: str, fetch: FetchJson) -> str:
    return str(fetch(f'https://pypi.org/pypi/{package}/json')['info']['version'])


def github_release_tag(repository: str, fetch: FetchJson) -> str:
    url = f'https://api.github.com/repos/{repository}/releases/latest'
    return str(fetch(url)['tag_name'])


def debian_image(fetch: FetchJson) -> str:
    """Return the newest "N.M-slim" tag of the debian image, pinned by digest."""
    best: tuple[tuple[int, ...], str, str] | None = None
    for tag in fetch(DEBIAN_TAGS_URL)['results']:
        match = re.fullmatch(r'(\d+)\.(\d+)-slim', tag['name'])
        if match is None or not tag.get('digest'):
            continue
        key = (int(match[1]), int(match[2]))
        if best is None or key > best[0]:
            best = (key, tag['name'], tag['digest'])
    if best is None:
        raise PinLookupError('found no N.M-slim tag of the debian image')
    return f'debian:{best[1]}@{best[2]}'


def python_version(fetch: FetchJson, today: datetime.date | None = None) -> str:
    """Return the newest patch release of the newest released Python version."""
    today = today or datetime.date.today()
    for cycle in fetch(PYTHON_CYCLES_URL):
        released = datetime.date.fromisoformat(cycle['releaseDate'])
        if released <= today and re.fullmatch(
            r'\d+\.\d+\.\d+', str(cycle.get('latest'))
        ):
            return str(cycle['latest'])
    raise PinLookupError('found no released Python version')


def lookup_pins(features: Sequence[str], fetch: FetchJson = fetch_json) -> Pins:
    """Look up only the versions that the selected features pin."""
    python = None
    if 'python' in features:
        python = PythonPins(
            uv_version=pypi_version('uv', fetch),
            python_version=python_version(fetch),
            pytest_version=pypi_version('pytest', fetch),
            ruff_version=pypi_version('ruff', fetch),
            ty_version=pypi_version('ty', fetch),
            checkout_version=github_release_tag('actions/checkout', fetch),
            setup_uv_version=github_release_tag('astral-sh/setup-uv', fetch),
            cache_version=github_release_tag('actions/cache', fetch),
        )
    return Pins(debian_image=debian_image(fetch), python=python)
