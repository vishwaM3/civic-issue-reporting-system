import requests

def test_grama_panchayats_api():
    """Test the Grama Panchayats API endpoint"""
    try:
        # Test Soraba assembly
        response = requests.get('http://localhost:5000/api/grama-panchayats/Soraba')
        if response.status_code == 200:
            panchayats = response.json()
            print(f"API working! Found {len(panchayats)} Grama Panchayats for Soraba:")
            for i, panchayat in enumerate(panchayats[:5], 1):  # Show first 5
                print(f"  {i}. {panchayat}")
            if len(panchayats) > 5:
                print(f"  ... and {len(panchayats) - 5} more")
        else:
            print(f"API failed with status {response.status_code}")
            print(f"Response: {response.text}")
    except Exception as e:
        print(f"Error connecting to API: {e}")

if __name__ == "__main__":
    test_grama_panchayats_api()
