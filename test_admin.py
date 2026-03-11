from app import app

with app.test_client() as client:
    # First login as admin
    with client.session_transaction() as sess:
        sess['user_id'] = 1
        sess['role'] = 'admin'
        sess['name'] = 'Admin'
    
    # Then access admin dashboard
    response = client.get('/admin_dashboard')
    print('Status:', response.status_code)
    html = response.data.decode()
    
    # Check what's in the response
    print('\n--- Checking HTML content ---')
    print('Contains "Total Patients":', 'Total Patients' in html)
    print('Contains "total_patients":', 'total_patients' in html)
    print('Contains "2":', '"2"' in html)
    print('Contains "Amar" or "arun":', 'Amar' in html or 'arun' in html)
    print('Contains "No bookings":', 'No bookings' in html)
    
    # Print relevant sections
    if 'stat-card' in html:
        print('\n--- Stats section found ---')
        import re
        stats = re.findall(r'<div class="stat-card">.*?</div>', html, re.DOTALL)
        for s in stats:
            print(s[:200])
    
    if 'Blood Test' in html:
        print('\n--- Booking data found in table ---')
    else:
        print('\n--- No booking data in table ---')

