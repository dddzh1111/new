from flask import render_template, request, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
import os

from . import main
from ..models import Video, Resource, db, Classroom, User, HomeworkSubmission, Message, School


# ==================== 管理员后台 - 用户管理 ====================

@main.route('/admin')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        flash('无权访问管理后台', 'danger')
        return redirect(url_for('main.index'))

    # 统计数据
    total_users = User.query.count()
    total_teachers = User.query.filter_by(role='teacher').count()
    total_students = User.query.filter_by(role='student').count()
    total_schools = School.query.count()
    total_videos = Video.query.count()
    total_resources = Resource.query.count()
    total_classrooms = Classroom.query.count()
    total_submissions = HomeworkSubmission.query.count()

    # 最近注册的用户
    recent_users = User.query.order_by(User.id.desc()).limit(10).all()

    # 最近提交的作业
    recent_submissions = HomeworkSubmission.query.order_by(
        HomeworkSubmission.submitted_at.desc()
    ).limit(10).all()

    return render_template('admin/dashboard.html',
                         title='管理后台',
                         total_users=total_users,
                         total_teachers=total_teachers,
                         total_students=total_students,
                         total_schools=total_schools,
                         total_videos=total_videos,
                         total_resources=total_resources,
                         total_classrooms=total_classrooms,
                         total_submissions=total_submissions,
                         recent_users=recent_users,
                         recent_submissions=recent_submissions)

@main.route('/admin/users')
@login_required
def admin_users():
    if current_user.role != 'admin':
        flash('无权访问', 'danger')
        return redirect(url_for('main.index'))
    page = request.args.get('page', 1, type=int)
    users = User.query.order_by(User.id.asc()).paginate(page=page, per_page=20, error_out=False)
    schools = School.query.all()
    return render_template('admin/users.html', title='用户管理', users=users, schools=schools)

@main.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@login_required
def admin_delete_user(user_id):
    if current_user.role != 'admin':
        flash('无权操作', 'danger')
        return redirect(url_for('main.index'))

    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('不能删除自己', 'danger')
        return redirect(url_for('main.admin_users'))

    try:
        # 检查是否有管理的班级（教师）
        if user.managed_classrooms:
            flash(f'用户 {user.username} 是教师且还有管理的班级，请先删除其管理的班级再删除用户', 'danger')
            return redirect(url_for('main.admin_users'))

        # 删除关联数据
        # 1. 删除用户上传的视频
        Video.query.filter_by(teacher_id=user.id).delete()
        # 2. 删除用户上传的资源
        Resource.query.filter_by(teacher_id=user.id).delete()
        # 3. 删除用户提交的作业（作为学生）
        HomeworkSubmission.query.filter_by(student_id=user.id).delete()
        # 4. 删除用户批改的作业（作为老师）
        HomeworkSubmission.query.filter_by(teacher_id=user.id).delete()
        # 5. 删除用户相关的消息
        Message.query.filter(
            db.or_(Message.sender_id == user.id, Message.recipient_id == user.id)
        ).delete()
        # 6. 解除用户与班级的关联
        user.classrooms = []

        # 最后删除用户
        db.session.delete(user)
        db.session.commit()
        flash(f'用户 {user.username} 已删除', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除用户失败：{str(e)}', 'danger')

    return redirect(url_for('main.admin_users'))

@main.route('/admin/edit_user/<int:user_id>', methods=['POST'])
@login_required
def admin_edit_user(user_id):
    if current_user.role != 'admin':
        flash('无权操作', 'danger')
        return redirect(url_for('main.index'))

    user = User.query.get_or_404(user_id)
    user.real_name = request.form.get('real_name', user.real_name)
    user.gender = request.form.get('gender', user.gender)
    user.phone = request.form.get('phone', user.phone)
    user.student_id_num = request.form.get('student_id_num', user.student_id_num)
    new_role = request.form.get('role')
    if new_role in ['admin', 'teacher', 'student']:
        user.role = new_role
    school_id = request.form.get('school_id', type=int)
    if school_id:
        school = School.query.get(school_id)
        if school:
            user.school_id = school_id
    db.session.commit()
    flash(f'用户 {user.username} 信息已更新', 'success')
    return redirect(url_for('main.admin_users'))

@main.route('/admin/reset_password/<int:user_id>', methods=['POST'])
@login_required
def admin_reset_password(user_id):
    if current_user.role != 'admin':
        flash('无权操作', 'danger')
        return redirect(url_for('main.index'))

    user = User.query.get_or_404(user_id)
    new_password = request.form.get('new_password')
    if not new_password or len(new_password) < 6:
        flash('密码长度至少为6位', 'danger')
        return redirect(url_for('main.admin_users'))

    user.set_password(new_password)
    db.session.commit()
    flash(f'用户 {user.username} 密码已重置', 'success')
    return redirect(url_for('main.admin_users'))

# ==================== 管理员后台 - 学校管理 ====================

@main.route('/admin/schools')
@login_required
def admin_schools():
    if current_user.role != 'admin':
        flash('无权访问', 'danger')
        return redirect(url_for('main.index'))
    schools = School.query.all()
    return render_template('admin/schools.html', title='学校管理', schools=schools)

@main.route('/admin/add_school', methods=['POST'])
@login_required
def admin_add_school():
    if current_user.role != 'admin':
        flash('无权操作', 'danger')
        return redirect(url_for('main.index'))

    name = request.form.get('name', '').strip()
    if not name:
        flash('学校名称不能为空', 'danger')
        return redirect(url_for('main.admin_schools'))

    if School.query.filter_by(name=name).first():
        flash('该学校名称已存在', 'warning')
        return redirect(url_for('main.admin_schools'))

    try:
        school = School(name=name)
        db.session.add(school)
        db.session.commit()
        flash(f'学校 {name} 已添加', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'添加学校失败：{str(e)}', 'danger')

    return redirect(url_for('main.admin_schools'))

@main.route('/admin/delete_school/<int:school_id>', methods=['POST'])
@login_required
def admin_delete_school(school_id):
    if current_user.role != 'admin':
        flash('无权操作', 'danger')
        return redirect(url_for('main.index'))

    school = School.query.get_or_404(school_id)

    # 检查是否有用户或班级关联该学校
    if school.users:
        flash(f'学校 {school.name} 下还有用户，无法删除', 'danger')
        return redirect(url_for('main.admin_schools'))
    if school.classrooms:
        flash(f'学校 {school.name} 下还有班级，无法删除', 'danger')
        return redirect(url_for('main.admin_schools'))

    try:
        db.session.delete(school)
        db.session.commit()
        flash(f'学校 {school.name} 已删除', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除学校失败：{str(e)}', 'danger')

    return redirect(url_for('main.admin_schools'))

# ==================== 管理员后台 - 资源管理 ====================

@main.route('/admin/resources')
@login_required
def admin_resources():
    if current_user.role != 'admin':
        flash('无权访问', 'danger')
        return redirect(url_for('main.index'))

    page = request.args.get('page', 1, type=int)
    video_page = request.args.get('video_page', page, type=int)
    resource_page = request.args.get('resource_page', page, type=int)

    videos = Video.query.order_by(Video.upload_date.desc()).paginate(page=video_page, per_page=15, error_out=False)
    resources = Resource.query.order_by(Resource.upload_date.desc()).paginate(page=resource_page, per_page=15, error_out=False)

    return render_template('admin/resources.html', title='资源管理',
                          videos=videos, resources=resources)

@main.route('/admin/edit_video/<int:video_id>', methods=['POST'])
@login_required
def admin_edit_video(video_id):
    if current_user.role != 'admin':
        flash('无权操作', 'danger')
        return redirect(url_for('main.index'))

    video = Video.query.get_or_404(video_id)
    video.title = request.form.get('title', video.title)
    video.grade = request.form.get('grade', video.grade)
    video.subject = request.form.get('subject', video.subject)
    db.session.commit()
    flash(f'视频 "{video.title}" 已更新', 'success')
    return redirect(url_for('main.admin_resources'))

@main.route('/admin/delete_video/<int:video_id>', methods=['POST'])
@login_required
def admin_delete_video(video_id):
    if current_user.role != 'admin':
        flash('无权操作', 'danger')
        return redirect(url_for('main.index'))

    video = Video.query.get_or_404(video_id)
    try:
        # 删除视频文件
        file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], video.filename)
        if os.path.exists(file_path):
            os.remove(file_path)
        db.session.delete(video)
        db.session.commit()
        flash(f'视频 "{video.title}" 已删除', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除视频失败：{str(e)}', 'danger')

    return redirect(url_for('main.admin_resources'))

@main.route('/admin/edit_resource/<int:resource_id>', methods=['POST'])
@login_required
def admin_edit_resource(resource_id):
    if current_user.role != 'admin':
        flash('无权操作', 'danger')
        return redirect(url_for('main.index'))

    resource = Resource.query.get_or_404(resource_id)
    resource.title = request.form.get('title', resource.title)
    resource.grade = request.form.get('grade', resource.grade)
    resource.subject = request.form.get('subject', resource.subject)
    db.session.commit()
    flash(f'资源 "{resource.title}" 已更新', 'success')
    return redirect(url_for('main.admin_resources'))

@main.route('/admin/delete_resource/<int:resource_id>', methods=['POST'])
@login_required
def admin_delete_resource(resource_id):
    if current_user.role != 'admin':
        flash('无权操作', 'danger')
        return redirect(url_for('main.index'))

    resource = Resource.query.get_or_404(resource_id)
    try:
        # 删除资源文件
        file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], resource.filename)
        if os.path.exists(file_path):
            os.remove(file_path)
        db.session.delete(resource)
        db.session.commit()
        flash(f'资源 "{resource.title}" 已删除', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除资源失败：{str(e)}', 'danger')

    return redirect(url_for('main.admin_resources'))
