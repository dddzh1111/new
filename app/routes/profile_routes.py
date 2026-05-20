from flask import render_template, request, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import os

from . import main
from ..models import db, Classroom, Schedule, User, Task, HomeworkSubmission, student_classroom
from ..utils.security import sanitize_html


@main.route('/profile')
@login_required
def profile():
    return render_template('profile.html', title='个人中心')


@main.route('/update_profile', methods=['POST'])
@login_required
def update_profile():
    current_user.real_name = request.form.get('real_name')
    current_user.student_id_num = request.form.get('student_id_num')
    current_user.gender = request.form.get('gender')
    current_user.phone = request.form.get('phone')
    db.session.commit()
    flash('个人资料已更新', 'success')
    return redirect(url_for('main.profile'))


@main.route('/update_avatar', methods=['POST'])
@login_required
def update_avatar():
    if 'avatar' not in request.files:
        flash('未选择图片', 'danger')
        return redirect(url_for('main.profile'))

    file = request.files['avatar']
    if file.filename == '':
        flash('未选择图片', 'danger')
        return redirect(url_for('main.profile'))

    if file:
        filename = secure_filename(file.filename)
        import time
        filename = f"avatar_{current_user.id}_{int(time.time())}_{filename}"

        avatar_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'avatars')
        if not os.path.exists(avatar_dir):
            os.makedirs(avatar_dir)

        file.save(os.path.join(avatar_dir, filename))
        current_user.avatar = filename
        db.session.commit()
        flash('头像已更新', 'success')

    return redirect(url_for('main.profile'))


@main.route('/change_password', methods=['POST'])
@login_required
def change_password():
    old_password = request.form.get('old_password')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')

    if not current_user.check_password(old_password):
        flash('当前密码错误', 'danger')
        return redirect(url_for('main.profile'))

    if new_password != confirm_password:
        flash('两次输入的新密码不一致', 'danger')
        return redirect(url_for('main.profile'))

    if len(new_password) < 6:
        flash('新密码长度至少为6位', 'danger')
        return redirect(url_for('main.profile'))

    current_user.set_password(new_password)
    db.session.commit()
    flash('密码已成功修改', 'success')
    return redirect(url_for('main.profile'))
