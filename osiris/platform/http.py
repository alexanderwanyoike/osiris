"""Talking to local services over HTTP.

``HttpClient`` is the port, ``UrllibClient`` the real adapter (the standard
library, so nothing extra is installed), and ``FakeHttpClient`` serves canned
replies so the code above it is tested without a server running.
"""

from __future__ import annotations

import http.client
import json
import urllib.error
import urllib.request
from collections.abc import Iterator, Mapping
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from osiris.platform.no_redirects import NoRedirects
from osiris.platform.redirects import SameOriginCredentials

Body = object | None
_OPENER = urllib.request.build_opener(SameOriginCredentials)
_DIRECT = urllib.request.build_opener(NoRedirects)
# Cloudflare, in front of Osiris's downloads, refuses urllib's default.
_DOWNLOAD_HEADERS = {"User-Agent": "Osiris"}


class HttpError(RuntimeError):
    """A request answered with an error status, or not at all."""

    def __init__(self, status: int, body: str = "") -> None:
        self.status = status
        self.body = body
        super().__init__(f"HTTP {status}: {body[:300]}")


@runtime_checkable
class HttpClient(Protocol):
    def request(
        self,
        method: str,
        url: str,
        *,
        body: Body = None,
        headers: Mapping[str, str] | None = None,
    ) -> Body:
        """Send ``body`` as JSON and return the parsed reply, None when empty."""
        ...

    def lines(
        self, url: str, *, headers: Mapping[str, str] | None = None
    ) -> Iterator[str]:
        """Each line of a long-lived response, as it arrives."""
        ...

    def download(self, url: str, *, limit: int) -> bytes:
        """The file at ``url``, refused if redirected, cut off or over ``limit``."""
        ...


@contextmanager
def _as_http_error() -> Iterator[None]:
    try:
        yield
    except urllib.error.HTTPError as error:
        body = ""
        # The status arrived; a status of 0 would claim nothing answered.
        with suppress(OSError, http.client.HTTPException):
            body = error.read().decode(errors="replace")
        raise HttpError(error.code, body) from error
    except urllib.error.URLError as error:
        raise HttpError(0, str(error.reason)) from error
    except (OSError, http.client.HTTPException) as error:
        # urllib wraps only connect and send failures; a timeout, hang-up or
        # cut-off body while reading the reply comes through bare.
        raise HttpError(0, str(error)) from error


class UrllibClient:
    def __init__(self, timeout: float = 30.0) -> None:
        self._timeout = timeout

    def request(
        self,
        method: str,
        url: str,
        *,
        body: Body = None,
        headers: Mapping[str, str] | None = None,
    ) -> Body:
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(
            url,
            method=method,
            data=data,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                **(headers or {}),
            },
        )
        with (
            _as_http_error(),
            _OPENER.open(request, timeout=self._timeout) as response,
        ):
            text = response.read().decode()
        return json.loads(text) if text.strip() else None

    def lines(
        self, url: str, *, headers: Mapping[str, str] | None = None
    ) -> Iterator[str]:
        request = urllib.request.Request(url, headers=dict(headers or {}))
        # No read timeout: an event stream is quiet for as long as nothing
        # happens, and its heartbeats are the server's business.
        with _as_http_error(), _OPENER.open(request) as response:
            for raw in response:
                yield raw.decode().rstrip("\r\n")

    def download(self, url: str, *, limit: int) -> bytes:
        try:
            with (
                _as_http_error(),
                _DIRECT.open(
                    urllib.request.Request(url, headers=_DOWNLOAD_HEADERS),
                    timeout=self._timeout,
                ) as response,
            ):
                data: bytes = response.read(limit + 1)
                promised = response.headers.get("Content-Length", "")
        except ValueError as error:
            raise HttpError(0, str(error)) from error
        if len(data) > limit:
            raise HttpError(0, f"larger than {limit} bytes")
        if promised.isdigit() and len(data) != int(promised):
            raise HttpError(0, "the download was cut off")
        return data


@dataclass
class FakeHttpClient:
    replies: dict[tuple[str, str], Body] = field(default_factory=dict)
    streams: dict[str, list[str]] = field(default_factory=dict)
    requests: list[tuple[str, str, Body]] = field(default_factory=list)
    downloads: dict[str, bytes] = field(default_factory=dict)

    def download(self, url: str, *, limit: int) -> bytes:
        data = self.downloads.get(url)
        if data is None:
            raise HttpError(404, f"no canned download for {url}")
        if len(data) > limit:
            raise HttpError(0, f"larger than {limit} bytes")
        return data

    def request(
        self,
        method: str,
        url: str,
        *,
        body: Body = None,
        headers: Mapping[str, str] | None = None,  # noqa: ARG002
    ) -> Body:
        self.requests.append((method, url, body))
        if (method, url) not in self.replies:
            raise HttpError(404, f"no canned reply for {method} {url}")
        reply = self.replies[(method, url)]
        if isinstance(reply, HttpError):
            raise reply
        return reply

    def lines(
        self,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,  # noqa: ARG002
    ) -> Iterator[str]:
        if url not in self.streams:
            raise HttpError(404, f"no canned stream for {url}")
        yield from self.streams[url]
