"""
数据库迁移脚本：将schedule表从school_id改为classroom_id
为所有现有班级创建课程表，初始化除时间外的课程内容为空
"""
from app import create_app
from app.models import db, Schedule, Classroom
import sqlite3
import os

def migrate():
    app = create_app()
    
    # 获取数据库路径
    db_path = 'instance/site_v2.db'
    if not os.path.exists(db_path):
        db_path = os.path.join(app.root_path, '..', 'instance', 'site_v2.db')
    db_path = os.path.abspath(db_path)
    
    with app.app_context():
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 检查schedule表结构
        cursor.execute("PRAGMA table_info(schedule)")
        columns = cursor.fetchall()
        column_names = [col[1] for col in columns]
        
        print(f"当前schedule表包含的列: {column_names}")
        
        if 'classroom_id' not in column_names:
            print('正在迁移schedule表...')
            
            # 检查是否存在旧数据
            cursor.execute("SELECT COUNT(*) FROM schedule")
            old_count = cursor.fetchone()[0]
            if old_count > 0:
                print(f'警告: schedule表有 {old_count} 条旧数据，将被删除')
                cursor.execute("DROP TABLE IF EXISTS schedule")
                conn.commit()
                print('已删除旧表')
            else:
                cursor.execute("DROP TABLE IF EXISTS schedule")
                conn.commit()
                print('已删除空表')
            
            # 重新创建schedule表（使用正确的结构）
            cursor.execute('''
                CREATE TABLE schedule (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    classroom_id INTEGER NOT NULL UNIQUE,
                    mon_1 TEXT DEFAULT '', mon_2 TEXT DEFAULT '', mon_3 TEXT DEFAULT '',
                    mon_4 TEXT DEFAULT '', mon_5 TEXT DEFAULT '', mon_6 TEXT DEFAULT '',
                    mon_7 TEXT DEFAULT '',
                    tue_1 TEXT DEFAULT '', tue_2 TEXT DEFAULT '', tue_3 TEXT DEFAULT '',
                    tue_4 TEXT DEFAULT '', tue_5 TEXT DEFAULT '', tue_6 TEXT DEFAULT '',
                    tue_7 TEXT DEFAULT '',
                    wed_1 TEXT DEFAULT '', wed_2 TEXT DEFAULT '', wed_3 TEXT DEFAULT '',
                    wed_4 TEXT DEFAULT '', wed_5 TEXT DEFAULT '', wed_6 TEXT DEFAULT '',
                    wed_7 TEXT DEFAULT '',
                    thu_1 TEXT DEFAULT '', thu_2 TEXT DEFAULT '', thu_3 TEXT DEFAULT '',
                    thu_4 TEXT DEFAULT '', thu_5 TEXT DEFAULT '', thu_6 TEXT DEFAULT '',
                    thu_7 TEXT DEFAULT '',
                    fri_1 TEXT DEFAULT '', fri_2 TEXT DEFAULT '', fri_3 TEXT DEFAULT '',
                    fri_4 TEXT DEFAULT '', fri_5 TEXT DEFAULT '', fri_6 TEXT DEFAULT '',
                    fri_7 TEXT DEFAULT '',
                    FOREIGN KEY (classroom_id) REFERENCES classroom(id)
                )
            ''')
            conn.commit()
            print('已创建新的schedule表')
            
            # 为每个班级创建对应的课程表（默认空值）
            classrooms = Classroom.query.all()
            for classroom in classrooms:
                cursor.execute('INSERT INTO schedule (classroom_id) VALUES (?)', (classroom.id,))
                print(f'  为班级 "{classroom.name}" (ID:{classroom.id}) 初始化课程表')
            
            conn.commit()
            print(f'迁移完成！共创建 {len(classrooms)} 个班级课程表')
        elif 'school_id' in column_names:
            print('schedule表包含school_id列，正在重建...')
            cursor.execute("DROP TABLE IF EXISTS schedule")
            conn.commit()
            
            cursor.execute('''
                CREATE TABLE schedule (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    classroom_id INTEGER NOT NULL UNIQUE,
                    mon_1 TEXT DEFAULT '', mon_2 TEXT DEFAULT '', mon_3 TEXT DEFAULT '',
                    mon_4 TEXT DEFAULT '', mon_5 TEXT DEFAULT '', mon_6 TEXT DEFAULT '',
                    mon_7 TEXT DEFAULT '',
                    tue_1 TEXT DEFAULT '', tue_2 TEXT DEFAULT '', tue_3 TEXT DEFAULT '',
                    tue_4 TEXT DEFAULT '', tue_5 TEXT DEFAULT '', tue_6 TEXT DEFAULT '',
                    tue_7 TEXT DEFAULT '',
                    wed_1 TEXT DEFAULT '', wed_2 TEXT DEFAULT '', wed_3 TEXT DEFAULT '',
                    wed_4 TEXT DEFAULT '', wed_5 TEXT DEFAULT '', wed_6 TEXT DEFAULT '',
                    wed_7 TEXT DEFAULT '',
                    thu_1 TEXT DEFAULT '', thu_2 TEXT DEFAULT '', thu_3 TEXT DEFAULT '',
                    thu_4 TEXT DEFAULT '', thu_5 TEXT DEFAULT '', thu_6 TEXT DEFAULT '',
                    thu_7 TEXT DEFAULT '',
                    fri_1 TEXT DEFAULT '', fri_2 TEXT DEFAULT '', fri_3 TEXT DEFAULT '',
                    fri_4 TEXT DEFAULT '', fri_5 TEXT DEFAULT '', fri_6 TEXT DEFAULT '',
                    fri_7 TEXT DEFAULT '',
                    FOREIGN KEY (classroom_id) REFERENCES classroom(id)
                )
            ''')
            conn.commit()
            print('已重建schedule表')
            
            # 为每个班级创建对应的课程表
            classrooms = Classroom.query.all()
            for classroom in classrooms:
                cursor.execute('INSERT INTO schedule (classroom_id) VALUES (?)', (classroom.id,))
                print(f'  为班级 "{classroom.name}" (ID:{classroom.id}) 初始化课程表')
            
            conn.commit()
            print(f'迁移完成！共创建 {len(classrooms)} 个班级课程表')
        else:
            print('schedule表结构正确，检查是否有班级缺少课程表...')
            
            # 检查是否所有班级都有课程表
            cursor.execute("SELECT id, name FROM classroom")
            classrooms = cursor.fetchall()
            
            cursor.execute("SELECT classroom_id FROM schedule")
            scheduled_class_ids = set(row[0] for row in cursor.fetchall())
            
            for class_id, class_name in classrooms:
                if class_id not in scheduled_class_ids:
                    cursor.execute('INSERT INTO schedule (classroom_id) VALUES (?)', (class_id,))
                    print(f'  为班级 "{class_name}" (ID:{class_id}) 补充课程表')
            
            conn.commit()
            print('检查完成')
        
        conn.close()

if __name__ == '__main__':
    migrate()
