from app import create_app, db
from app.models import School
import os

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {'db': db, 'School': School}

if __name__ == '__main__':
    with app.app_context():
        # Force recreate database if needed by checking a column
        try:
            from app.models import User
            # Try to query a user, if it fails or column missing, we might need to recreate
            User.query.first()
        except Exception:
            db.drop_all()
            
        # Create upload folders
        avatar_path = os.path.join(app.config['UPLOAD_FOLDER'], 'avatars')
        if not os.path.exists(avatar_path):
            os.makedirs(avatar_path)
            
        db.create_all()
        
        # 添加缺失的列（如果不存在）
        try:
            from sqlalchemy import text
            # 检查并添加 ai_feedback 列
            db.session.execute(text("ALTER TABLE homework_submission ADD COLUMN ai_feedback TEXT"))
            db.session.commit()
        except Exception:
            db.session.rollback()
            pass  # 列已存在
        
        try:
            from sqlalchemy import text
            # 检查并添加 ai_graded_at 列
            db.session.execute(text("ALTER TABLE homework_submission ADD COLUMN ai_graded_at DATETIME"))
            db.session.commit()
        except Exception:
            db.session.rollback()
            pass  # 列已存在
        
        # Create some default schools if not exists
        if School.query.count() == 0:
            school1 = School(name="乡村小学1")
            school2 = School(name="乡村小学2")
            db.session.add_all([school1, school2])
            db.session.commit()
    app.run(debug=True)
