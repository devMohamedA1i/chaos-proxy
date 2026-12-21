import pytest

from sec_chaos_proxy.core import ChaosConfig


def test_rejects_header_injection_and_nan_latency():
    with pytest.raises(ValueError):
        ChaosConfig(header_name="x-bad\r\nX-Injected: 1").validate()
    with pytest.raises(ValueError):
        ChaosConfig(latency_ms=float("nan")).validate()
