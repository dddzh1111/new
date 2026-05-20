from flask import render_template, redirect, url_for, request
from flask_login import login_required, current_user
from datetime import datetime

from . import main
from ..models import Video, Resource, db, Task, Schedule, User, Message


@main.route('/')
@main.route('/index')
def index():
    if current_user.is_authenticated and current_user.role == 'admin':
        return redirect(url_for('main.admin_dashboard'))
    return render_template('index.html', title='首页')


@main.route('/learning_center')
@login_required
def learning_center():
    if current_user.role == 'admin':
        return redirect(url_for('main.admin_dashboard'))

    query = request.args.get('q')
    grade = request.args.get('grade')
    page = request.args.get('page', 1, type=int)
    video_page = request.args.get('video_page', page, type=int)
    resource_page = request.args.get('resource_page', 1, type=int)

    video_base = Video.query.filter_by(school_id=current_user.school_id)
    resource_base = Resource.query.filter_by(school_id=current_user.school_id)

    if grade:
        video_base = video_base.filter(Video.grade == grade)
        resource_base = resource_base.filter(Resource.grade == grade)

    if query:
        video_base = video_base.filter(Video.title.contains(query) | Video.grade.contains(query) | Video.subject.contains(query))
        resource_base = resource_base.filter(Resource.title.contains(query) | Resource.grade.contains(query) | Resource.subject.contains(query))

    videos = video_base.order_by(Video.upload_date.desc()).paginate(page=video_page, per_page=8, error_out=False)
    resources = resource_base.order_by(Resource.upload_date.desc()).paginate(page=resource_page, per_page=8, error_out=False)
    return render_template('learning_center.html', title='学习中心', videos=videos, resources=resources, query=query, grade=grade)


@main.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'admin':
        return redirect(url_for('main.admin_dashboard'))
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    Task.query.filter(Task.created_at < today_start).delete()
    db.session.commit()

    if current_user.role == 'teacher':
        managed_classes = current_user.managed_classrooms
        videos = Video.query.filter_by(school_id=current_user.school_id).all()
        resources = Resource.query.filter_by(school_id=current_user.school_id).all()
        tasks = []
        for classroom in managed_classes:
            tasks.extend(Task.query.filter(Task.classroom_id == classroom.id, Task.created_at >= today_start).all())
        tasks.sort(key=lambda x: x.created_at, reverse=True)
        today_homework = [t for t in tasks if t.type == 'homework']
        today_videos = [t for t in tasks if t.type == 'video' and t.video]
        today_resources = [t for t in tasks if t.type == 'resource' and t.resource]
        schedule = Schedule.query.filter_by(classroom_id=managed_classes[0].id).first() if managed_classes else None
        return render_template('dashboard.html', title='今日学习', managed_classes=managed_classes, videos=videos, resources=resources, today_homework=today_homework, today_videos=today_videos, today_resources=today_resources, schedule=schedule)

    classrooms = current_user.classrooms
    today_homework, today_videos, today_resources = [], [], []
    for classroom in classrooms:
        for task in Task.query.filter(Task.classroom_id == classroom.id, Task.created_at >= today_start).all():
            if task.type == 'homework': today_homework.append(task)
            elif task.type == 'video' and task.video: today_videos.append(task)
            elif task.type == 'resource' and task.resource: today_resources.append(task)
    schedule = Schedule.query.filter_by(classroom_id=classrooms[0].id).first() if classrooms else None
    return render_template('dashboard.html', title='今日学习', today_homework=today_homework, today_videos=today_videos, today_resources=today_resources, schedule=schedule)


@main.route('/about')
def about():
    return render_template('about.html', title='关于我们')


@main.route('/help')
def help_page():
    return render_template('help.html', title='帮助中心')
