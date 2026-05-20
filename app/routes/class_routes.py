from flask import render_template, request, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
import os

from . import main
from ..models import db, Classroom, Task, Schedule, User, HomeworkSubmission, Video, Resource, student_classroom
from ..utils.security import sanitize_html


@main.route('/my_classes')
@login_required
def my_classes():
    available_classes = []
    managed_classes = []
    student_classes = []

    if current_user.role == 'teacher':
        managed_classes = Classroom.query.filter_by(teacher_id=current_user.id).all()
    elif current_user.role == 'student':
        student_classes = list(current_user.classrooms)
        school_classes = Classroom.query.filter_by(school_id=current_user.school_id).all()
        student_class_ids = [c.id for c in student_classes]
        available_classes = [c for c in school_classes if c.id not in student_class_ids]

    return render_template('my_classes.html', title='我的班级',
                          available_classes=available_classes,
                          managed_classes=managed_classes,
                          student_classes=student_classes)


@main.route('/join_class', methods=['POST'])
@login_required
def join_class():
    if current_user.role != 'student':
        flash('只有学生可以加入班级', 'danger')
        return redirect(url_for('main.my_classes'))

    if current_user.classrooms:
        flash('每个学生只能加入一个班级', 'warning')
        return redirect(url_for('main.my_classes'))

    classroom_id = request.form.get('classroom_id')
    classroom = Classroom.query.get(classroom_id)

    if not classroom:
        flash('班级不存在', 'danger')
        return redirect(url_for('main.my_classes'))

    if classroom in current_user.classrooms:
        flash('您已经在该班级中', 'info')
        return redirect(url_for('main.my_classes'))

    current_user.classrooms.append(classroom)
    db.session.commit()
    flash('成功加入班级', 'success')
    return redirect(url_for('main.my_classes'))


@main.route('/join_by_code', methods=['POST'])
@login_required
def join_by_code():
    if current_user.role != 'student':
        flash('只有学生可以加入班级', 'danger')
        return redirect(url_for('main.my_classes'))

    if current_user.classrooms:
        flash('每个学生只能加入一个班级', 'warning')
        return redirect(url_for('main.my_classes'))

    invite_code = request.form.get('invite_code')
    classroom = Classroom.query.filter_by(invite_code=invite_code).first()

    if not classroom:
        flash('邀请码无效，请检查后重试', 'danger')
        return redirect(url_for('main.my_classes'))

    if classroom in current_user.classrooms:
        flash('您已经加入了该班级', 'info')
        return redirect(url_for('main.my_classes'))

    current_user.classrooms.append(classroom)
    db.session.commit()
    flash(f'成功加入班级: {classroom.name}', 'success')
    return redirect(url_for('main.my_classes'))


@main.route('/create_class', methods=['POST'])
@login_required
def create_class():
    if current_user.role != 'teacher':
        flash('只有教师可以创建班级', 'danger')
        return redirect(url_for('main.my_classes'))

    class_name = request.form.get('class_name')

    import random
    import string
    while True:
        invite_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        if not Classroom.query.filter_by(invite_code=invite_code).first():
            break

    new_class = Classroom(
        name=class_name,
        invite_code=invite_code,
        teacher_id=current_user.id,
        school_id=current_user.school_id
    )
    db.session.add(new_class)
    db.session.commit()
    flash(f'班级 {class_name} 创建成功，邀请码：{invite_code}', 'success')
    return redirect(url_for('main.my_classes'))


@main.route('/manage_class/<int:class_id>')
@login_required
def manage_class(class_id):
    classroom = Classroom.query.get_or_404(class_id)

    if current_user.role == 'teacher':
        if classroom.teacher_id != current_user.id:
            flash('无权管理该班级', 'danger')
            return redirect(url_for('main.my_classes'))
    else:
        if classroom not in current_user.classrooms:
            flash('无权访问该班级', 'danger')
            return redirect(url_for('main.my_classes'))

    students = classroom.students.all()
    videos = Video.query.filter_by(school_id=current_user.school_id).all()
    resources = Resource.query.filter_by(school_id=current_user.school_id).all()
    schedule = Schedule.query.filter_by(classroom_id=class_id).first()

    if not schedule:
        schedule = Schedule(classroom_id=class_id)
        db.session.add(schedule)
        db.session.commit()

    return render_template('manage_class.html', classroom=classroom, students=students,
                          videos=videos, resources=resources, schedule=schedule)


@main.route('/update_schedule/<int:class_id>', methods=['POST'])
@login_required
def update_schedule(class_id):
    classroom = Classroom.query.get_or_404(class_id)

    if classroom.teacher_id != current_user.id:
        flash('无权编辑课程表', 'danger')
        return redirect(url_for('main.manage_class', class_id=class_id))

    schedule = Schedule.query.filter_by(classroom_id=class_id).first()
    if not schedule:
        schedule = Schedule(classroom_id=class_id)
        db.session.add(schedule)

    days = ['mon', 'tue', 'wed', 'thu', 'fri']
    for day in days:
        for i in range(1, 8):
            field_name = f'{day}_{i}'
            setattr(schedule, field_name, request.form.get(field_name, ''))

    db.session.commit()
    flash('课程表已更新', 'success')
    return redirect(url_for('main.manage_class', class_id=class_id))


@main.route('/add_student/<int:class_id>', methods=['POST'])
@login_required
def add_student(class_id):
    classroom = Classroom.query.get_or_404(class_id)
    if classroom.teacher_id != current_user.id:
        flash('无权管理该班级', 'danger')
        return redirect(url_for('main.my_classes'))

    student_id_num = request.form.get('student_id_num')
    student = User.query.filter_by(student_id_num=student_id_num, role='student').first()
    if student:
        if student not in classroom.students:
            classroom.students.append(student)
            db.session.commit()
            flash(f'学生 {student.username} 已成功加入班级', 'success')
        else:
            flash('该学生已在班级中', 'info')
    else:
        flash('未找到该学号对应的学生账号', 'warning')
    return redirect(url_for('main.manage_class', class_id=class_id))


@main.route('/remove_student/<int:class_id>/<int:student_id>', methods=['POST'])
@login_required
def remove_student(class_id, student_id):
    classroom = Classroom.query.get_or_404(class_id)
    student = User.query.get_or_404(student_id)
    if classroom.teacher_id != current_user.id:
        flash('无权管理该班级', 'danger')
        return redirect(url_for('main.my_classes'))

    if student in classroom.students:
        classroom.students.remove(student)
        db.session.commit()
        flash(f'学生 {student.username} 已从班级移除', 'info')
    return redirect(url_for('main.manage_class', class_id=class_id))


@main.route('/update_student_info/<int:student_id>', methods=['POST'])
@login_required
def update_student_info(student_id):
    if current_user.role != 'teacher':
        flash('无权修改学生资料', 'danger')
        return redirect(url_for('main.my_classes'))

    student = User.query.get_or_404(student_id)
    student.real_name = request.form.get('real_name')
    student.student_id_num = request.form.get('student_id_num')
    student.gender = request.form.get('gender')
    student.phone = request.form.get('phone')
    db.session.commit()
    flash(f'学生 {student.username} 的资料已更新', 'success')
    return redirect(request.referrer)


@main.route('/create_task/<int:class_id>', methods=['POST'])
@login_required
def create_task(class_id):
    classroom = Classroom.query.get_or_404(class_id)
    if classroom.teacher_id != current_user.id:
        flash('无权向该班级发布任务', 'danger')
        return redirect(url_for('main.dashboard'))

    task_type = (request.form.get('type') or '').strip()
    title = (request.form.get('title') or '').strip()
    content = (request.form.get('content') or '').strip()

    if not title:
        flash('任务标题不能为空', 'danger')
        return redirect(url_for('main.dashboard'))

    task = Task(title=title, content=content, type=task_type, classroom_id=class_id)

    if task_type == 'video':
        video_id = request.form.get('video_id', type=int)
        video = Video.query.filter_by(id=video_id, school_id=current_user.school_id).first() if video_id else None
        if not video:
            flash('请选择有效的视频', 'danger')
            return redirect(url_for('main.dashboard'))
        task.video = video
    elif task_type == 'resource':
        resource_id = request.form.get('resource_id', type=int)
        resource = Resource.query.filter_by(id=resource_id, school_id=current_user.school_id).first() if resource_id else None
        if not resource:
            flash('请选择有效的讲义', 'danger')
            return redirect(url_for('main.dashboard'))
        task.resource = resource
    elif task_type != 'homework':
        flash('不支持的任务类型', 'danger')
        return redirect(url_for('main.dashboard'))

    db.session.add(task)
    db.session.commit()
    flash('任务发布成功', 'success')
    return redirect(url_for('main.dashboard'))


@main.route('/delete_task/<int:task_id>', methods=['POST'])
@login_required
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)
    classroom = Classroom.query.get(task.classroom_id)

    if not classroom or classroom.teacher_id != current_user.id:
        flash('无权删除该任务', 'danger')
        return redirect(url_for('main.dashboard'))

    db.session.delete(task)
    db.session.commit()
    flash('任务已删除', 'success')
    return redirect(url_for('main.dashboard'))


@main.route('/delete_class/<int:class_id>', methods=['POST'])
@login_required
def delete_class(class_id):
    try:
        classroom = Classroom.query.get_or_404(class_id)
        if classroom.teacher_id != current_user.id:
            flash('无权删除该班级', 'danger')
            return redirect(url_for('main.my_classes'))

        class_name = classroom.name
        Task.query.filter_by(classroom_id=class_id).delete()
        HomeworkSubmission.query.filter_by(classroom_id=class_id).delete()
        Schedule.query.filter_by(classroom_id=class_id).delete()
        db.session.execute(
            student_classroom.delete().where(
                student_classroom.c.classroom_id == class_id
            )
        )
        db.session.delete(classroom)
        db.session.commit()

        flash(f'班级 {class_name} 已删除', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除班级失败：{str(e)}', 'danger')

    return redirect(url_for('main.my_classes'))
