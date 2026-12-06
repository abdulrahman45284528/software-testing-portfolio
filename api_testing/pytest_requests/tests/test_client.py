"""Deterministic client tests; these do not prove the external API is available."""

from unittest.mock import Mock

import pytest
import requests

from src.client import BASE_URL, get


def test_get_forwards_path_query_and_finite_timeout(monkeypatch):
    response = requests.Response()
    response.status_code = 200
    response._content = b'[{"id": 7, "userId": 1}]'
    request = Mock(return_value=response)
    monkeypatch.setattr("src.client.requests.get", request)

    actual = get("/posts", params={"userId": 1})

    request.assert_called_once_with(
        f"{BASE_URL}/posts", params={"userId": 1}, timeout=10
    )
    assert actual is response
    assert actual.json() == [{"id": 7, "userId": 1}]


def test_http_404_is_preserved_for_callers(monkeypatch):
    response = requests.Response()
    response.status_code = 404
    response._content = b"{}"
    monkeypatch.setattr("src.client.requests.get", Mock(return_value=response))

    actual = get("/todos/999999")

    assert actual.status_code == 404
    assert actual.json() == {}


@pytest.mark.parametrize("error_type", [requests.Timeout, requests.ConnectionError])
def test_transport_errors_are_not_silently_converted(monkeypatch, error_type):
    request = Mock(side_effect=error_type("simulated transport failure"))
    monkeypatch.setattr("src.client.requests.get", request)

    with pytest.raises(error_type, match="simulated transport failure"):
        get("/todos/1")


@pytest.mark.parametrize("path", ["todos/1", "https://example.invalid", "//host/path", ""])
def test_invalid_relative_path_is_rejected_without_network(monkeypatch, path):
    request = Mock()
    monkeypatch.setattr("src.client.requests.get", request)

    with pytest.raises(ValueError, match="one slash"):
        get(path)

    request.assert_not_called()
