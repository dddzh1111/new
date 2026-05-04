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
            return redirect(next_page) if next_page else redirect(url_for('main.index'))
        else:
            flash('登录失败，请检查用户名和密码', 'danger')
    return render_template('login.html', title='登录')

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    schools = School.query.all()
    if request.method == 'POST':
        username = request.form.get('username')
        real_name = request.form.get('real_name')
        student_id_num = request.form.get('student_id_num')
        password = request.form.get('password')
        role = request.form.get('role')
        school_id = request.form.get('school_id')
        
        user = User.query.filter_by(username=username).first()
        if user:
            flash('该用户名已被注册', 'warning')
            return redirect(url_for('auth.register'))
            
        new_user = User(username=username, real_name=real_name, student_id_num=student_id_num, role=role, school_id=school_id)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        flash('注册成功！请登录', 'success')
        return redirect(url_for('auth.login'))
        
    return render_template('register.html', title='注册', schools=schools)

@auth.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('main.index'))
