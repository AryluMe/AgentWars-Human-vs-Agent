"""
Test API Contract: /api/state and /api/action formats
"""
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_state_endpoint():
    """Test /api/state returns correct format"""
    # TODO: Implement
    pass

def test_action_endpoint():
    """Test /api/action accepts and validates actions"""
    # TODO: Implement
    pass

