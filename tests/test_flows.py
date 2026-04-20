import re

def get_csrf_token(client, url):
    """Extract CSRF token from a page's HTML."""
    rv = client.get(url)
    match = re.search(r'name="_csrf_token" value="([^"]+)"', rv.data.decode())
    return match.group(1) if match else None

def test_full_user_flow(client):
    """Test register -> login -> add slots -> generate plan -> manual entry."""
    
    # 1. Register
    token = get_csrf_token(client, '/register')
    rv = client.post('/register', data={
        '_csrf_token': token,
        'name': 'Test User',
        'email': 'test@example.com',
        'password': 'password123',
        'age': '20',
        'stream': 'CS',
        'role': 'Backend Software Engineer'
    }, follow_redirects=True)
    assert b"Welcome, Test User!" in rv.data
    
    # 2. Add Slots
    token = get_csrf_token(client, '/dashboard')
    rv = client.post('/add-slots', data={
        '_csrf_token': token,
        'morning_hours': '2',
        'morning_start': '08:00',
        'evening_hours': '2',
        'evening_start': '18:00',
        'night_hours': '2',
        'night_start': '22:00'
    }, follow_redirects=True)
    assert b"Study slots saved!" in rv.data
    
    # 3. Generate Plan
    token = get_csrf_token(client, '/dashboard')
    rv = client.post('/generate-plan', data={
        '_csrf_token': token,
    }, follow_redirects=True)
    assert b"Study Plan" in rv.data
    assert b"DSA" in rv.data or b"General Revision" in rv.data
    
    # 4. Add Manual Entry
    token = get_csrf_token(client, '/dashboard')
    rv = client.post('/add-plan', data={
        '_csrf_token': token,
        'slot': 'Manual',
        'subject': 'Physics',
        'topic': 'Mechanics',
        'hours': '1.5'
    }, follow_redirects=True)
    assert b"Physics" in rv.data
    assert b"1h 30min" in rv.data

def test_invalid_input_validation(client):
    """Test that strict validation works."""
    token = get_csrf_token(client, '/register')
    
    # Age too young
    rv = client.post('/register', data={
        '_csrf_token': token,
        'name': 'Young User',
        'email': 'young@example.com',
        'password': 'password123',
        'age': '10',
        'stream': 'CS'
    }, follow_redirects=True)
    assert b"Age must be between 15 and 40" in rv.data

    # Invalid study hours (>24)
    rv = client.post('/register', data={
        '_csrf_token': token,
        'name': 'Lazy User',
        'email': 'lazy@example.com',
        'password': 'password123',
        'age': '20',
        'stream': 'CS',
        'study_hours': '30'
    }, follow_redirects=True)
    assert b"Study hours must be a whole number between 0 and 24" in rv.data
