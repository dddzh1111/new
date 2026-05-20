from app import create_app, db
from app.models import School
import os
from sqlalchemy import text, inspect

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {'db': db, 'School': School}

if __name__ == '__main__':
    with app.app_context():
        # 创建上传目录
        avatar_path = os.path.join(app.config['UPLOAD_FOLDER'], 'avatars')
        if not os.path.exists(avatar_path):
            os.makedirs(avatar_path)

        # 创建所有表
        db.create_all()

        # 检查并添加缺失的列（针对已有数据库的迁移兼容）
        inspector = inspect(db.engine)
        if 'homework_submission' in inspector.get_table_names():
            columns = [col['name'] for col in inspector.get_columns('homework_submission')]

            if 'ai_feedback' not in columns:
                try:
                    db.session.execute(text("ALTER TABLE homework_submission ADD COLUMN ai_feedback TEXT"))
                    db.session.commit()
                except Exception:
                    db.session.rollback()

            if 'ai_graded_at' not in columns:
                try:
                    db.session.execute(text("ALTER TABLE homework_submission ADD COLUMN ai_graded_at DATETIME"))
                    db.session.commit()
                except Exception:
                    db.session.rollback()

        # 创建默认学校（如果没有）
        if School.query.count() == 0:
            school1 = School(name="乡村小学1")
            school2 = School(name="乡村小学2")
            db.session.add_all([school1, school2])
            db.session.commit()

    app.run(debug=True)
