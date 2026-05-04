from app import create_app, db

app = create_app()

with app.app_context():
    print("Checking database tables...")
    # 尝试创建所有表
    try:
        db.create_all()
        print("Database tables created successfully")
    except Exception as e:
        print(f"Error creating tables: {e}")
