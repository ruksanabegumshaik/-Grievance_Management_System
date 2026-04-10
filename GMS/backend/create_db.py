from backend.app import create_app, db
from backend.models import User, Grievance # Import models to ensure they are registered with SQLAlchemy

app = create_app()

with app.app_context():
    db.create_all()
    print("Database tables created successfully.")

    # Check if a super admin already exists
    super_admin = User.query.filter_by(email='super@admin.com').first()
    if not super_admin:
        # Check if any admin exists at all
        any_admin_exists = User.query.filter_by(is_admin=True).first()
        if not any_admin_exists:
            print("No admin user found. Creating default super admin...")
            super_admin = User(username='superadmin',
                                email='super@admin.com',
                                full_name='Super Administrator',
                                roll_number='SA001',
                                section='ADM',
                                branch='ADM',
                                is_admin=True,
                                department=None) # No specific department for super admin
            super_admin.set_password('admin123')
            db.session.add(super_admin)
            db.session.commit()
            print("Default super admin created: Email 'super@admin.com', Password 'admin123'")
        else:
            print("An admin user already exists, not creating default super admin.")
    else:
        print("Super admin already exists.")

    # Create department-specific admins if they don't exist
    department_admins_data = [
        {'username': 'hostel_admin', 'email': 'hostel@admin.com', 'full_name': 'Hostel Administrator', 'roll_number': 'HA001', 'section': 'ADM', 'branch': 'ADM', 'department': 'Hostel'},
        {'username': 'infra_admin', 'email': 'infra@admin.com', 'full_name': 'Infrastructure Administrator', 'roll_number': 'IA001', 'section': 'ADM', 'branch': 'ADM', 'department': 'Infrastructure'},
        {'username': 'academic_admin', 'email': 'academic@admin.com', 'full_name': 'Academic Administrator', 'roll_number': 'AA001', 'section': 'ADM', 'branch': 'ADM', 'department': 'Academic'},
        {'username': 'transport_admin', 'email': 'transport@admin.com', 'full_name': 'Transport Administrator', 'roll_number': 'TA001', 'section': 'ADM', 'branch': 'ADM', 'department': 'Transport'},
    ]

    for admin_data in department_admins_data:
        admin_exists = User.query.filter_by(email=admin_data['email']).first()
        if not admin_exists:
            print(f"Creating default {admin_data['department']} admin...")
            new_admin = User(username=admin_data['username'],
                             email=admin_data['email'],
                             full_name=admin_data['full_name'],
                             roll_number=admin_data['roll_number'],
                             section=admin_data['section'],
                             branch=admin_data['branch'],
                             is_admin=True,
                             department=admin_data['department'])
            new_admin.set_password('admin123')
            db.session.add(new_admin)
            db.session.commit()
            print(f"Default {admin_data['department']} admin created: Email '{admin_data['email']}', Password 'admin123'")
        else:
            print(f"{admin_data['department']} admin already exists.")
