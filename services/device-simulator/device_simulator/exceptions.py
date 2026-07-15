class ProviderError(Exception):
    """Base class for simulated provider/vendor-API failures.

    Adapters and the telemetry pipeline catch these the same way they would
    catch a real HTTP client's exceptions, which is the point: the rest of
    the system cannot tell a simulated failure from a real one.
    """


class ProviderAuthError(ProviderError):
    """Simulates the provider API returning HTTP 401 (expired credentials)."""


class ProviderTimeoutError(ProviderError):
    """Simulates the provider API timing out / being unreachable."""
