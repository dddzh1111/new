from flask import render_template, url_for, flash, redirect, request
from flask_login import login_user, current_user, logout_user, login_required
from . import auth
from ..models import User, db, School

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user, remember=request.form.get('remember'))
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            # 管理员跳转到后台，其他用户跳转到工作台
            if user.role == 'admin':
                return redirect(url_for('main.admin_dashboard'))
            return redirect(url_for('main.dashboard'))
        else:
            flash('登录失败，请检查用户名和密码', 'danger')
    return render_template('login.html', title='登录')

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    schools = School.query.all()
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        real_name = request.form.get('real_name', '').strip()
        student_id_num = request.form.get('student_id_num', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role')
        school_id = request.form.get('school_id')

        # 表单验证
        if not username:
            flash('用户名不能为空', 'danger')
            return redirect(url_for('auth.register'))
        if not password:
            flash('密码不能为空', 'danger')
            return redirect(url_for('auth.register'))
        if len(password) < 6:
            flash('密码长度至少为6位', 'danger')
            return redirect(url_for('auth.register'))
        if role not in ('student', 'teacher'):
            flash('请选择有效的用户角色', 'danger')
            return redirect(url_for('auth.register'))
        if not school_id:
            flash('请选择学校', 'danger')
            return redirect(url_for('auth.register'))

        # 检查用户名是否已存在
        if User.query.filter_by(username=username).first():
            flash('该用户名已被注册', 'warning')
            return redirect(url_for('auth.register'))

        # 检查学号是否已被注册（如果填写了）
        if student_id_num and User.query.filter_by(student_id_num=student_id_num).first():
            flash('该学号已被注册', 'warning')
            return redirect(url_for('auth.register'))

        try:
            new_user = User(
                username=username,
                real_name=real_name or None,
                student_id_num=student_id_num or None,
                role=role,
                school_id=int(school_id)
            )
            new_user.set_password(password)
            db.session.add(new_user)
            db.session.commit()
            flash('注册成功！请登录', 'success')
            return redirect(url_for('auth.login'))
        except Exception as e:
            db.session.rollback()
            flash('注册失败，请稍后重试', 'danger')
            return redirect(url_for('auth.register'))
        
    return render_template('register.html', title='注册', schools=schools)

@auth.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('main.index'))
