from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.orm import backref

db = SQLAlchemy()

# ==================== 关联表定义 ====================

# Association table for User-Classroom (Student in Class)
student_classroom = db.Table('student_classroom',
    db.Column('student_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('classroom_id', db.Integer, db.ForeignKey('classroom.id'), primary_key=True)
)

# ==================== 学校模型 ====================
class School(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    users = db.relationship('User', backref='school', lazy=True)
    videos = db.relationship('Video', backref='school', lazy=True)
    resources = db.relationship('Resource', backref='school', lazy=True)
    classrooms = db.relationship('Classroom', backref='school', lazy=True)

# ==================== 班级模型 ====================
class Classroom(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    invite_code = db.Column(db.String(10), unique=True, nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    school_id = db.Column(db.Integer, db.ForeignKey('school.id'), nullable=False)
    students = db.relationship('User', secondary=student_classroom, backref='classrooms', lazy='dynamic')
    tasks = db.relationship('Task', backref='classroom', lazy=True)

# ==================== 用户模型 ====================
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    real_name = db.Column(db.String(50))
    email = db.Column(db.String(120), unique=False, nullable=True) # Now optional, removed unique constraint
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'student' or 'teacher'
    school_id = db.Column(db.Integer, db.ForeignKey('school.id'), nullable=True)
    
    # New profile fields
    gender = db.Column(db.String(10)) # '男' or '女'
    phone = db.Column(db.String(20))
    student_id_num = db.Column(db.String(30)) # 学号
    avatar = db.Column(db.String(100), default='default.jpg')
    
    # Relationships
    uploaded_videos = db.relationship('Video', backref='teacher', lazy=True)
    uploaded_resources = db.relationship('Resource', backref='teacher', lazy=True)
    managed_classrooms = db.relationship('Classroom', backref='teacher_obj', lazy=True) # Avoid name clash
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# ==================== 视频资源模型 ====================
class Video(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    filename = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    grade = db.Column(db.String(20), nullable=False)
    subject = db.Column(db.String(50), nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    school_id = db.Column(db.Integer, db.ForeignKey('school.id'), nullable=False)
    views = db.Column(db.Integer, default=0)

# ==================== 图书资料模型 ====================
class Resource(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    filename = db.Column(db.String(100), nullable=False)
    file_type = db.Column(db.String(20), nullable=False)
    grade = db.Column(db.String(20), nullable=False)
    subject = db.Column(db.String(50), nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    school_id = db.Column(db.Integer, db.ForeignKey('school.id'), nullable=False)
    downloads = db.Column(db.Integer, default=0)

# ==================== 任务模型（作业/视频/资料）====================
class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text) # Homework description
    type = db.Column(db.String(20)) # 'homework', 'video', 'resource'
    due_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    classroom_id = db.Column(db.Integer, db.ForeignKey('classroom.id'), nullable=False)
    
    # Optional links to specific video/resource
    video_id = db.Column(db.Integer, db.ForeignKey('video.id'))
    resource_id = db.Column(db.Integer, db.ForeignKey('resource.id'))
    
    video = db.relationship('Video', backref='tasks')
    resource = db.relationship('Resource', backref='tasks')

# ==================== 消息模型 ====================
class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    recipient_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)
    
    sender = db.relationship('User', foreign_keys=[sender_id], backref='sent_messages')
    recipient = db.relationship('User', foreign_keys=[recipient_id], backref='received_messages')

# ==================== 作业提交模型 ====================
class HomeworkSubmission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    classroom_id = db.Column(db.Integer, db.ForeignKey('classroom.id'), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text)  # 文字描述
    image_filename = db.Column(db.String(100))  # 图片文件
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='pending')  # pending, completed
    
    # 批改信息
    teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    feedback = db.Column(db.Text)  # 老师的批改意见
    graded_at = db.Column(db.DateTime)
    
    # 关系
    student = db.relationship('User', foreign_keys=[student_id], backref='submitted_homeworks')
    teacher = db.relationship('User', foreign_keys=[teacher_id], backref='graded_homeworks')
    classroom = db.relationship('Classroom', backref='homework_submissions')

# ==================== 课程表模型 ====================
class Schedule(db.Model):
    """课程表模型 - 每个班级有自己的课程表"""
    id = db.Column(db.Integer, primary_key=True)
    classroom_id = db.Column(db.Integer, db.ForeignKey('classroom.id'), nullable=False, unique=True)
    
    # 每天7节课
    mon_1 = db.Column(db.String(50), default='')
    mon_2 = db.Column(db.String(50), default='')
    mon_3 = db.Column(db.String(50), default='')
    mon_4 = db.Column(db.String(50), default='')
    mon_5 = db.Column(db.String(50), default='')
    mon_6 = db.Column(db.String(50), default='')
    mon_7 = db.Column(db.String(50), default='')
    
    tue_1 = db.Column(db.String(50), default='')
    tue_2 = db.Column(db.String(50), default='')
    tue_3 = db.Column(db.String(50), default='')
    tue_4 = db.Column(db.String(50), default='')
    tue_5 = db.Column(db.String(50), default='')
    tue_6 = db.Column(db.String(50), default='')
    tue_7 = db.Column(db.String(50), default='')
    
    wed_1 = db.Column(db.String(50), default='')
    wed_2 = db.Column(db.String(50), default='')
    wed_3 = db.Column(db.String(50), default='')
    wed_4 = db.Column(db.String(50), default='')
    wed_5 = db.Column(db.String(50), default='')
    wed_6 = db.Column(db.String(50), default='')
    wed_7 = db.Column(db.String(50), default='')
    
    thu_1 = db.Column(db.String(50), default='')
    thu_2 = db.Column(db.String(50), default='')
    thu_3 = db.Column(db.String(50), default='')
    thu_4 = db.Column(db.String(50), default='')
    thu_5 = db.Column(db.String(50), default='')
    thu_6 = db.Column(db.String(50), default='')
    thu_7 = db.Column(db.String(50), default='')
    
    fri_1 = db.Column(db.String(50), default='')
    fri_2 = db.Column(db.String(50), default='')
    fri_3 = db.Column(db.String(50), default='')
    fri_4 = db.Column(db.String(50), default='')
    fri_5 = db.Column(db.String(50), default='')
    fri_6 = db.Column(db.String(50), default='')
    fri_7 = db.Column(db.String(50), default='')
    
    # 通过backref在Classroom上创建schedule属性
    classroom = db.relationship('Classroom', backref=backref('schedule', uselist=False))
