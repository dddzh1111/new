from app import create_app, db
from app.models import Video, Resource, User

app = create_app()

with app.app_context():
    print("Checking database...")
    
    # 检查数据库连接
    try:
        db.session.execute('SELECT 1')
        print("Database connection successful")
    except Exception as e:
        print(f"Database connection error: {e}")
    
    # 检查Video表
    try:
        videos = Video.query.all()
        print(f"Video table exists, found {len(videos)} videos")
    except Exception as e:
        print(f"Error accessing Video table: {e}")
    
    # 检查Resource表
    try:
        resources = Resource.query.all()
        print(f"Resource table exists, found {len(resources)} resources")
    except Exception as e:
        print(f"Error accessing Resource table: {e}")
    
    # 检查User表
    try:
        users = User.query.all()
        print(f"User table exists, found {len(users)} users")
    except Exception as e:
        print(f"Error accessing User table: {e}")
