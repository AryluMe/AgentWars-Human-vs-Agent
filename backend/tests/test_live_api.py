"""
Live API Integration Test
"""
import urllib.request
import json

def test_api():
    """Test API endpoints"""
    BASE_URL = "http://localhost:8000"
    
    # Test root
    try:
        response = urllib.request.urlopen(f"{BASE_URL}/")
        data = json.loads(response.read())
        assert "message" in data
        print("✓ Root endpoint works")
    except Exception as e:
        print(f"✗ Root endpoint failed: {e}")
        return False
    
    # Test create match
    try:
        req = urllib.request.Request(f"{BASE_URL}/match/create?seed=12345", method="POST")
        response = urllib.request.urlopen(req)
        data = json.loads(response.read())
        assert "match_id" in data
        assert "blue_token" in data
        print(f"✓ Create match works: {data['match_id']}")
        match_id = data["match_id"]
        blue_token = data["blue_token"]
    except Exception as e:
        print(f"✗ Create match failed: {e}")
        return False
    
    # Test get state
    try:
        url = f"{BASE_URL}/api/state?match_id={match_id}&side=BLUE&token={blue_token}"
        response = urllib.request.urlopen(url)
        data = json.loads(response.read())
        assert data["turn"] == 1
        assert len(data["self"]["units"]) == 2
        print(f"✓ Get state works: turn={data['turn']}, units={len(data['self']['units'])}")
    except Exception as e:
        print(f"✗ Get state failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Test submit action
    try:
        actions = [{"type": "MOVE", "unitId": "1", "target": {"x": 3, "y": 5}}]
        req = urllib.request.Request(
            f"{BASE_URL}/api/action?match_id={match_id}&side=BLUE&token={blue_token}",
            data=json.dumps(actions).encode('utf-8'),
            headers={'Content-Type': 'application/json'},
            method="POST"
        )
        response = urllib.request.urlopen(req)
        data = json.loads(response.read())
        assert data["accepted"] == True
        print(f"✓ Submit action works: turn={data['server_turn']}")
    except Exception as e:
        print(f"✗ Submit action failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print("\n✅ All API tests passed!")
    return True

if __name__ == "__main__":
    test_api()



