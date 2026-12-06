import requests

BASE_URL = "https://jsonplaceholder.typicode.com"


def get(path: str, params: dict | None = None) -> requests.Response:
    """Fetch one relative endpoint with a finite timeout; expose HTTP errors to tests."""
    if not path.startswith("/") or path.startswith("//"):
        raise ValueError("path must start with one slash")
    url = f"{BASE_URL}{path}"
    return requests.get(url, params=params, timeout=10)
