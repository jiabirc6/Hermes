"""Tests for HermesClient."""
import pytest

from hermes_client import HermesClient, HermesClientError


def test_client_builds_payload():
    c = HermesClient(base_url="http://x", api_key="k", model="m")
    p = c._build_payload(prompt="hi", system_prompt="sys", max_tokens=100, temperature=0.5)
    assert p["model"] == "m"
    assert len(p["messages"]) == 2
    assert p["messages"][0]["content"] == "sys"
    assert p["max_tokens"] == 100


def test_client_no_system_prompt():
    c = HermesClient(base_url="http://x", api_key="k", model="m")
    p = c._build_payload(prompt="hi")
    assert len(p["messages"]) == 1


def test_client_error_attributes():
    e = HermesClientError("msg", status=404)
    assert e.message == "msg"
    assert e.status == 404
