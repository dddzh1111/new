"""
数据库迁移脚本：为classroom表添加invite_code列
"""
from app import create_app
from app.models import db, Classroom
import random
import string

def migrate():
    app = create_app()
    
    with app.app_context():
        # 检查invite_code列是否存在
        inspector = db.inspect(db.engine)
        columns = [col['name'] for col in inspector.get_columns('classroom')]
        
        if 'invite_code' not in columns:
            print('正在为classroom表添加invite_code列...')
            # 使用原生SQL添加列
            with db.engine.connect() as conn:
                conn.execute(db.text('ALTER TABLE classroom ADD COLUMN invite_code VARCHAR(10)'))
                conn.commit()
            
            # 为现有班级生成邀请码
            classrooms = Classroom.query.all()
            for classroom in classrooms:
                while True:
                    invite_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
                    if not Classroom.query.filter_by(invite_code=invite_code).first():
                        break
                classroom.invite_code = invite_code
                print(f'  为班级 "{classroom.name}" 生成邀请码: {invite_code}')
            
            db.session.commit()
            print(f'迁移完成！共更新 {len(classrooms)} 个班级')
        else:
            print('invite_code列已存在，无需迁移')

if __name__ == '__main__':
    migrate()
