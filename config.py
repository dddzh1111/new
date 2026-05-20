import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'rural-learning-pass-secret-key'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'mysql+pymysql://root:123456@localhost:3306/rural_learning?charset=utf8mb4'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'app/static/uploads')
    MAX_CONTENT_LENGTH = 500 * 1024 * 1024  # 500MB
    DEBUG = True
    # 千问模型配置（阿里云百炼 DashScope）
    # 获取 API Key：打开 https://dashscope.aliyun.com/ -> 登录 -> API Key 管理 -> 创建 API Key
    # 方式1：直接填写在这里（推荐新手用）
    QWEN_API_KEY = os.environ.get('QWEN_API_KEY') or 'sk-0997462adaa043a8b754f91f557296c1'
    # 方式2：设置环境变量（命令行执行：set QWEN_API_KEY=你的key）
    # 两种方式二选一即可

    QWEN_BASE_URL = os.environ.get('QWEN_BASE_URL') or 'https://dashscope.aliyuncs.com/compatible-mode/v1'
    # 可用模型：qwen-vl-plus（推荐，性价比高）、qwen2.5-vl-72b-instruct（更强）
    QWEN_MODEL = os.environ.get('QWEN_MODEL') or 'qwen-vl-plus'
