import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'rural-learning-pass-secret-key'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'mysql+pymysql://root:123456@localhost:3306/rural_learning?charset=utf8mb4'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'app/static/uploads')
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB
    DEBUG = True
    # 千问模型配置
    QWEN_API_KEY = 'sk-0997462adaa043a8b754f91f557296c1'  # 请替换为你的 API Key
    QWEN_BASE_URL = 'https://dashscope.aliyuncs.com/compatible-mode/v1'
    QWEN_MODEL = 'qwen3.6-plus'
