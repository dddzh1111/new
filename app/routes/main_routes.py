from flask import render_template, request, flash, redirect, url_for, current_app, jsonify
from flask_login import login_required, current_user
from . import main
from ..models import Video, Resource, db, Classroom, Task, User, HomeworkSubmission, Schedule, Message, student_classroom
from datetime import datetime
import os
from werkzeug.utils import secure_filename

@main.route('/')
@main.route('/index')
def index():
    return render_template('index.html', title='首页')

@main.route('/learning_center')
@login_required
def learning_center():
    # Search functionality
    query = request.args.get('q')
    
    if query:
        # Search by title, grade, or subject
        videos_list = Video.query.filter(
            Video.school_id == current_user.school_id,
            (Video.title.contains(query) | Video.grade.contains(query) | Video.subject.contains(query))
        ).all()
        resources_list = Resource.query.filter(
            Resource.school_id == current_user.school_id,
            (Resource.title.contains(query) | Resource.grade.contains(query) | Resource.subject.contains(query))
        ).all()
    else:
        # Show all resources from the same school
        videos_list = Video.query.filter_by(school_id=current_user.school_id).all()
        resources_list = Resource.query.filter_by(school_id=current_user.school_id).all()
        
    return render_template('learning_center.html', title='学习中心', videos=videos_list, resources=resources_list)

@main.route('/dashboard')
@login_required
def dashboard():
    # Today's Learning (今日学习)
    if current_user.role == 'teacher':
        # Teacher: Show published tasks and form to publish new ones
        managed_classes = current_user.managed_classrooms
        videos = Video.query.filter_by(school_id=current_user.school_id).all()
        resources = Resource.query.filter_by(school_id=current_user.school_id).all()
        # Get all tasks for the teacher's classrooms
        tasks = []
        for classroom in managed_classes:
            classroom_tasks = Task.query.filter_by(classroom_id=classroom.id).all()
            tasks.extend(classroom_tasks)
        # Sort tasks by creation time (newest first)
        tasks.sort(key=lambda x: x.created_at, reverse=True)
        return render_template('dashboard.html', 
                             title='今日学习', 
                             managed_classes=managed_classes,
                             videos=videos,
                             resources=resources,
                             tasks=tasks)
    else:
        # Student: Get all tasks for the student's classrooms
        classrooms = current_user.classrooms
        today_homework = []
        today_videos = []
        today_resources = []
        
        for classroom in classrooms:
            tasks = Task.query.filter_by(classroom_id=classroom.id).all()
            for task in tasks:
                if task.type == 'homework':
                    today_homework.append(task)
                elif task.type == 'video' and task.video:
                    # Append the task itself so we can access its title and the linked video
                    today_videos.append(task)
                elif task.type == 'resource' and task.resource:
                    # Append the task itself so we can access its title and the linked resource
                    today_resources.append(task)
                    
        return render_template('dashboard.html', 
                             title='今日学习', 
                             today_homework=today_homework,
                             today_videos=today_videos,
                             today_resources=today_resources)

@main.route('/messages')
@login_required
def messages():
    # Messages (消息)
    # 获取所有与当前用户相关的消息（发送的和接收的）
    all_messages = Message.query.filter(
        db.or_(
            Message.sender_id == current_user.id,
            Message.recipient_id == current_user.id
        )
    ).order_by(Message.timestamp.desc()).all()
    
    # 如果是学生，自动获取班级教师信息
    teacher = None
    if current_user.role == 'student' and current_user.classrooms:
        # 获取学生所在班级的教师
        classroom = current_user.classrooms[0]
        teacher = classroom.teacher_obj
    
    # 如果是教师，获取所管理班级的学生列表
    students = []
    if current_user.role == 'teacher':
        # 获取教师管理的所有班级的学生
        managed_classes = current_user.managed_classrooms
        for classroom in managed_classes:
            for student in classroom.students:
                students.append(student)
    
    return render_template('messages.html', title='消息', messages=all_messages, teacher=teacher, students=students)

@main.route('/send_message/<int:recipient_id>', methods=['POST'])
@login_required
def send_message(recipient_id):
    content = request.form.get('content')
    if content:
        msg = Message(sender_id=current_user.id, recipient_id=recipient_id, content=content)
        db.session.add(msg)
        db.session.commit()
        flash('消息已发送', 'success')
    return redirect(url_for('main.messages'))

@main.route('/profile')
@login_required
def profile():
    return render_template('profile.html', title='个人中心')

@main.route('/my_classes')
@login_required
def my_classes():
    available_classes = []
    created_classes = []
    
    if current_user.role == 'teacher':
        # 教师查看自己创建的班级
        created_classes = Classroom.query.filter_by(teacher_id=current_user.id).all()
    elif current_user.role == 'student':
        # 获取学校内所有班级，排除学生已经加入的班级
        school_classes = Classroom.query.filter_by(school_id=current_user.school_id).all()
        student_class_ids = [c.id for c in current_user.classrooms]
        available_classes = [c for c in school_classes if c.id not in student_class_ids]
    
    return render_template('my_classes.html', title='我的班级', 
                          available_classes=available_classes,
                          created_classes=created_classes)

@main.route('/join_class', methods=['POST'])
@login_required
def join_class():
    if current_user.role != 'student':
        flash('只有学生可以加入班级', 'danger')
        return redirect(url_for('main.my_classes'))
    
    # 检查学生是否已经加入了一个班级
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
    
    # 检查学生是否已经加入了一个班级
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
        # Unique filename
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
    
    current_user.set_password(new_password)
    db.session.commit()
    flash('密码已成功修改', 'success')
    return redirect(url_for('main.profile'))

@main.route('/create_class', methods=['POST'])
@login_required
def create_class():
    if current_user.role != 'teacher':
        flash('只有教师可以创建班级', 'danger')
        return redirect(url_for('main.my_classes'))
    
    class_name = request.form.get('class_name')
    
    # 生成唯一的6位邀请码
    import random
    import string
    while True:
        invite_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        # 检查是否已存在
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
    
    # 检查用户是否有权限访问该班级
    if current_user.role == 'teacher':
        # 教师只能访问自己创建的班级
        if classroom.teacher_id != current_user.id:
            flash('无权管理该班级', 'danger')
            return redirect(url_for('main.my_classes'))
    else:
        # 学生只能访问自己所在的班级
        if classroom not in current_user.classrooms:
            flash('无权访问该班级', 'danger')
            return redirect(url_for('main.my_classes'))
    
    students = classroom.students.all()
    videos = Video.query.filter_by(school_id=current_user.school_id).all()
    resources = Resource.query.filter_by(school_id=current_user.school_id).all()
    
    # 获取课程表
    schedule = Schedule.query.filter_by(classroom_id=class_id).first()
    
    # 如果课程表不存在，创建一个新的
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
    
    # 只有教师可以编辑课程表
    if classroom.teacher_id != current_user.id:
        flash('无权编辑课程表', 'danger')
        return redirect(url_for('main.manage_class', class_id=class_id))
    
    # 获取或创建课程表
    schedule = Schedule.query.filter_by(classroom_id=class_id).first()
    if not schedule:
        schedule = Schedule(classroom_id=class_id)
        db.session.add(schedule)
    
    # 更新课程表数据
    days = ['mon', 'tue', 'wed', 'thu', 'fri']
    for day in days:
        for i in range(1, 8):
            field_name = f'{day}_{i}'
            value = request.form.get(field_name, '')
            setattr(schedule, field_name, value)
    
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

@main.route('/delete_class/<int:class_id>', methods=['POST'])
@login_required
def delete_class(class_id):
    try:
        classroom = Classroom.query.get_or_404(class_id)
        if classroom.teacher_id != current_user.id:
            flash('无权删除该班级', 'danger')
            return redirect(url_for('main.my_classes'))
        
        class_name = classroom.name
        
        # 删除班级相关的数据
        # 1. 删除班级中的所有任务
        Task.query.filter_by(classroom_id=class_id).delete()
        
        # 2. 删除班级中的所有作业提交
        HomeworkSubmission.query.filter_by(classroom_id=class_id).delete()
        
        # 3. 删除课程表
        Schedule.query.filter_by(classroom_id=class_id).delete()
        
        # 4. 解除所有学生与该班级的关联
        # 注意：students 是动态查询对象，需要使用 delete 操作
        db.session.execute(
            student_classroom.delete().where(
                student_classroom.c.classroom_id == class_id
            )
        )
        
        # 5. 最后删除班级
        db.session.delete(classroom)
        db.session.commit()
        
        flash(f'班级 {class_name} 已删除', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除班级失败：{str(e)}', 'danger')
    
    return redirect(url_for('main.my_classes'))

@main.route('/create_task/<int:class_id>', methods=['POST'])
@login_required
def create_task(class_id):
    classroom = Classroom.query.get_or_404(class_id)
    if classroom.teacher_id != current_user.id:
        flash('无权发布任务', 'danger')
        return redirect(url_for('main.my_classes'))
        
    title = request.form.get('title')
    task_type = request.form.get('type')
    content = request.form.get('content')
    video_id = request.form.get('video_id')
    resource_id = request.form.get('resource_id')
    
    new_task = Task(
        title=title,
        type=task_type,
        content=content,
        classroom_id=class_id,
        video_id=video_id if video_id else None,
        resource_id=resource_id if resource_id else None
    )
    db.session.add(new_task)
    db.session.commit()
    flash('今日任务已成功发布', 'success')
    return redirect(url_for('main.manage_class', class_id=class_id))

@main.route('/upload_resource', methods=['GET', 'POST'])
@login_required
def upload_resource():
    if current_user.role != 'teacher':
        flash('只有教师可以上传资源', 'danger')
        return redirect(url_for('main.learning_center'))
        
    if request.method == 'POST':
        title = request.form.get('title')
        grade = request.form.get('grade')
        subject = request.form.get('subject')
        file = request.files.get('resource_file')
        
        allowed_extensions = {'.pdf', '.doc', '.docx', '.txt'}
        if file:
            ext = os.path.splitext(file.filename)[1].lower()
            if ext in allowed_extensions:
                filename = secure_filename(file.filename)
                import time
                filename = f"{int(time.time())}_{filename}"
                
                upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(upload_path)
                
                new_resource = Resource(
                    title=title, 
                    filename=filename, 
                    file_type=ext[1:], # remove dot
                    grade=grade, 
                    subject=subject,
                    teacher_id=current_user.id,
                    school_id=current_user.school_id
                )
                db.session.add(new_resource)
                db.session.commit()
                flash('图书资源上传成功！', 'success')
                return redirect(url_for('main.learning_center'))
            else:
                flash('请上传有效的文档文件 (PDF, Word, TXT)', 'danger')
        else:
            flash('请选择文件', 'danger')
            
    return render_template('upload_resource.html', title='上传图书资源')
@main.route('/upload_video', methods=['GET', 'POST'])
@login_required
def upload_video():
    if current_user.role != 'teacher':
        flash('只有教师可以上传视频', 'danger')
        return redirect(url_for('main.learning_center'))
        
    if request.method == 'POST':
        title = request.form.get('title')
        grade = request.form.get('grade')
        subject = request.form.get('subject')
        file = request.files.get('video_file')
        
        if file and file.filename.endswith('.mp4'):
            filename = secure_filename(file.filename)
            # Add timestamp to filename to avoid duplicates
            import time
            filename = f"{int(time.time())}_{filename}"
            
            upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            file.save(upload_path)
            
            new_video = Video(
                title=title, 
                filename=filename, 
                grade=grade, 
                subject=subject,
                category=f"{grade}-{subject}",
                teacher_id=current_user.id,
                school_id=current_user.school_id
            )
            db.session.add(new_video)
            db.session.commit()
            flash('视频上传成功！', 'success')
            return redirect(url_for('main.learning_center'))
        else:
            flash('请选择有效的 MP4 视频文件', 'danger')
            
    return render_template('upload_video.html', title='上传视频')

@main.route('/video/<int:video_id>')
@login_required
def watch_video(video_id):
    video = Video.query.get_or_404(video_id)
    # Check if user belongs to the same school
    if video.school_id != current_user.school_id:
        flash('无权观看该视频', 'danger')
        return redirect(url_for('main.learning_center'))
        
    video.views += 1
    db.session.commit()
    return render_template('watch_video.html', title=video.title, video=video)

@main.route('/resource/<int:resource_id>')
@login_required
def view_resource(resource_id):
    resource = Resource.query.get_or_404(resource_id)
    # Check if user belongs to the same school
    if resource.school_id != current_user.school_id:
        flash('无权查看该资源', 'danger')
        return redirect(url_for('main.learning_center'))
        
    resource.downloads += 1
    db.session.commit()
    # Simple redirect to static file for "viewing"
    return redirect(url_for('static', filename='uploads/' + resource.filename))

@main.route('/download_resource/<int:resource_id>')
@login_required
def download_resource(resource_id):
    resource = Resource.query.get_or_404(resource_id)
    # Check if user belongs to the same school
    if resource.school_id != current_user.school_id:
        flash('无权下载该资源', 'danger')
        return redirect(url_for('main.learning_center'))
    
    resource.downloads += 1
    db.session.commit()
    # Download the file
    return redirect(url_for('static', filename='uploads/' + resource.filename))

@main.route('/delete_video/<int:video_id>', methods=['POST'])
@login_required
def delete_video(video_id):
    if current_user.role != 'teacher':
        return jsonify({'success': False, 'error': '只有教师可以删除视频'}), 403
    
    video = Video.query.get_or_404(video_id)
    
    # 检查权限：只能删除自己上传的视频
    if video.teacher_id != current_user.id:
        return jsonify({'success': False, 'error': '无权删除该视频'}), 403
    
    try:
        # 删除视频文件
        import os
        upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], video.filename)
        if os.path.exists(upload_path):
            os.remove(upload_path)
        
        # 删除数据库记录
        db.session.delete(video)
        db.session.commit()
        
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@main.route('/delete_resource/<int:resource_id>', methods=['POST'])
@login_required
def delete_resource(resource_id):
    if current_user.role != 'teacher':
        return jsonify({'success': False, 'error': '只有教师可以删除资源'}), 403
    
    resource = Resource.query.get_or_404(resource_id)
    
    # 检查权限：只能删除自己上传的资源
    if resource.teacher_id != current_user.id:
        return jsonify({'success': False, 'error': '无权删除该资源'}), 403
    
    try:
        # 删除资源文件
        import os
        upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], resource.filename)
        if os.path.exists(upload_path):
            os.remove(upload_path)
        
        # 删除数据库记录
        db.session.delete(resource)
        db.session.commit()
        
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@main.route('/about')
def about():
    return render_template('about.html', title='关于我们')

@main.route('/help')
def help():
    return render_template('help.html', title='帮助中心')

# 作业批改相关路由
@main.route('/homework')
@login_required
def homework():
    if current_user.role == 'student':
        # 学生查看自己的作业
        submissions = HomeworkSubmission.query.filter(
            HomeworkSubmission.student_id == current_user.id
        ).order_by(HomeworkSubmission.submitted_at.desc()).all()
        return render_template('homework.html', title='作业提交', submissions=submissions, role='student')
    else:
        # 老师查看待批改的作业
        # 获取老师管理的所有班级的作业
        managed_classes = current_user.managed_classrooms
        class_ids = [c.id for c in managed_classes]
        submissions = HomeworkSubmission.query.filter(
            HomeworkSubmission.classroom_id.in_(class_ids),
            HomeworkSubmission.status == 'pending'
        ).order_by(HomeworkSubmission.submitted_at.desc()).all()
        return render_template('homework.html', title='作业批改', submissions=submissions, role='teacher')

@main.route('/homework/<int:submission_id>')
@login_required
def homework_detail(submission_id):
    submission = HomeworkSubmission.query.get_or_404(submission_id)
    
    # 检查权限
    if current_user.role == 'student':
        # 学生只能查看自己的作业
        if submission.student_id != current_user.id:
            flash('无权查看该作业', 'danger')
            return redirect(url_for('main.homework'))
    else:
        # 老师只能查看自己班级的作业
        classroom = submission.classroom
        if classroom.teacher_id != current_user.id:
            flash('无权查看该作业', 'danger')
            return redirect(url_for('main.homework'))
    
    return render_template('homework_detail.html', title='作业详情', submission=submission)

@main.route('/delete_homework/<int:submission_id>', methods=['POST'])
@login_required
def delete_homework(submission_id):
    if current_user.role != 'teacher':
        flash('只有老师可以删除作业', 'danger')
        return redirect(url_for('main.homework'))
    
    submission = HomeworkSubmission.query.get_or_404(submission_id)
    
    # 检查是否是该班级的老师
    classroom = submission.classroom
    if classroom.teacher_id != current_user.id:
        flash('无权删除该作业', 'danger')
        return redirect(url_for('main.homework'))
    
    # 删除作业图片文件（如果存在）
    if submission.image_filename:
        import os
        from flask import current_app
        upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'homework')
        image_path = os.path.join(upload_dir, submission.image_filename)
        if os.path.exists(image_path):
            os.remove(image_path)
    
    # 删除作业记录
    db.session.delete(submission)
    db.session.commit()
    
    flash('作业已删除', 'success')
    return redirect(url_for('main.homework'))

@main.route('/submit_homework', methods=['GET', 'POST'])
@login_required
def submit_homework():
    if current_user.role != 'student':
        flash('只有学生可以提交作业', 'danger')
        return redirect(url_for('main.homework'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        
        # 自动获取学生的第一个班级
        classrooms = current_user.classrooms
        if not classrooms:
            flash('您还没有加入任何班级', 'danger')
            return redirect(url_for('main.homework'))
        classroom_id = classrooms[0].id
        
        # 处理图片上传（优先使用文件上传）
        image_filename = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename:
                filename = secure_filename(file.filename)
                import time
                filename = f"homework_{current_user.id}_{int(time.time())}_{filename}"
                
                upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'homework')
                if not os.path.exists(upload_dir):
                    os.makedirs(upload_dir)
                    
                file.save(os.path.join(upload_dir, filename))
                image_filename = filename
        
        # 如果没有文件上传，尝试从content中提取base64图片
        if not image_filename and content:
            import re as re_module
            import base64 as base64_module
            import time
            
            # 匹配base64图片 - 使用更宽松的匹配
            # 匹配 <img src="data:image/...;base64,...">
            img_pattern = r'<img[^>]+src=["\']data:image/(png|jpeg|jpg|gif);base64,([A-Za-z0-9+/=]+)["\']'
            match = re_module.search(img_pattern, content)
            
            if match:
                img_type = match.group(1)
                base64_data = match.group(2)
                
                try:
                    # 解码base64并保存图片
                    image_data = base64_module.b64decode(base64_data)
                    filename = f"homework_{current_user.id}_{int(time.time())}.{img_type}"
                    
                    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'homework')
                    if not os.path.exists(upload_dir):
                        os.makedirs(upload_dir)
                    
                    image_path = os.path.join(upload_dir, filename)
                    with open(image_path, 'wb') as f:
                        f.write(image_data)
                    
                    image_filename = filename
                    
                except Exception as e:
                    current_app.logger.error(f"提取base64图片失败: {e}")
        
        # 创建作业提交记录
        new_submission = HomeworkSubmission(
            student_id=current_user.id,
            classroom_id=classroom_id,
            title=title,
            content=content,
            image_filename=image_filename
        )
        db.session.add(new_submission)
        db.session.commit()
        flash('作业提交成功', 'success')
        return redirect(url_for('main.homework'))
    
    # GET请求，显示提交表单
    return render_template('submit_homework.html', title='提交作业')

@main.route('/grade_homework/<int:submission_id>', methods=['GET', 'POST'])
@login_required
def grade_homework(submission_id):
    if current_user.role != 'teacher':
        flash('只有老师可以批改作业', 'danger')
        return redirect(url_for('main.homework'))
    
    submission = HomeworkSubmission.query.get_or_404(submission_id)
    
    # 检查是否是该班级的老师
    classroom = submission.classroom
    if classroom.teacher_id != current_user.id:
        flash('无权批改该作业', 'danger')
        return redirect(url_for('main.homework'))
    
    if request.method == 'POST':
        feedback = request.form.get('feedback')
        submission.feedback = feedback
        submission.teacher_id = current_user.id
        submission.status = 'completed'
        submission.graded_at = datetime.utcnow()
        db.session.commit()
        flash('作业批改完成', 'success')
        return redirect(url_for('main.homework'))
    
    return render_template('grade_homework.html', title='批改作业', submission=submission)

@main.route('/ai_grade/<int:submission_id>', methods=['POST'])
@login_required
def ai_grade(submission_id):
    debug_log = []  # 用于记录调试信息并返回前端
    
    def log(message):
        """记录日志到debug_log"""
        try:
            print(message, flush=True)
        except:
            pass
        debug_log.append(message)
    
    try:
        log("="*50)
        log(f"AI批改接口被调用！submission_id={submission_id}")
        log(f"当前用户: {current_user.username}, 角色: {current_user.role}")
        log("="*50)
        
        submission = HomeworkSubmission.query.get_or_404(submission_id)
        
        if current_user.role == 'teacher':
            # 老师批改：检查是否是该班级的老师
            classroom = submission.classroom
            if classroom.teacher_id != current_user.id:
                return jsonify({'error': '无权批改该作业', 'debug_log': debug_log}), 403
        elif current_user.role == 'student':
            # 学生自批：检查是否是该作业的提交者
            if submission.student_id != current_user.id:
                return jsonify({'error': '无权批改该作业', 'debug_log': debug_log}), 403
        else:
            log("错误：用户不是老师或学生")
            return jsonify({'error': '只有老师和学生可以使用AI批改', 'debug_log': debug_log}), 403
        
        log(f"步骤1: 开始AI批改，submission_id: {submission_id}")
        log(f"步骤2: 图片文件名: {submission.image_filename}")
        log(f"步骤3: 作业标题: {submission.title}")
        
        # 准备图片数据（两种来源：已保存的文件 或 content中的base64）
        image_data_for_ai = None
        mime_type_for_ai = None
        
        # 来源1：已保存的图片文件
        if submission.image_filename:
            import os
            from flask import current_app
            
            log("步骤4: 使用已保存的图片文件")
            upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'homework')
            image_path = os.path.join(upload_dir, submission.image_filename)
            
            log(f"步骤5: 图片路径: {image_path}")
            
            if os.path.exists(image_path):
                log("步骤6: 读取图片文件...")
                import base64
                with open(image_path, 'rb') as img_file:
                    image_data_for_ai = base64.b64encode(img_file.read()).decode('utf-8')
                
                mime_type_for_ai = 'image/png' if submission.image_filename.lower().endswith('.png') else 'image/jpeg'
                log(f"步骤7: 图片读取成功，Base64长度: {len(image_data_for_ai)}")
            else:
                log(f"步骤6: 图片文件不存在: {image_path}")
        
        # 来源2：如果没有保存的文件，尝试从content中提取base64图片
        if not image_data_for_ai and submission.content:
            log("步骤8: 尝试从content中提取base64图片")
            import re as re_module
            import base64 as base64_module
            
            # 匹配 <img src="data:image/...;base64,...">
            img_pattern = r'<img[^>]+src=["\']data:image/(png|jpeg|jpg|gif);base64,([A-Za-z0-9+/=]+)["\']'
            match = re_module.search(img_pattern, submission.content)
            
            if match:
                log("步骤9: 从content中找到base64图片")
                img_type = match.group(1)
                image_data_for_ai = match.group(2)
                mime_type_for_ai = f'image/{img_type}'
                log(f"步骤10: 图片提取成功，Base64长度: {len(image_data_for_ai)}")
            else:
                log("步骤9: content中未找到base64图片")
        
        # 准备调用千问模型的参数
        messages = [
            {
                "role": "system", 
                "content": "你是一位专业的教师助手，负责批改作业。请根据学生提交的作业内容，给出正确答案和简要解析。直接给出结果，不要重复题目内容。"
            }
        ]
        
        # 构建用户消息内容
        user_message_content = "请仔细看图片中的题目，给出正确答案和简要计算步骤。\n"
        user_message_content += f"标题：{submission.title}\n"
        if image_data_for_ai:
            user_message_content += "\n图片是学生的作业题目，请识别图片中的数学题并解答。"
        elif submission.content:
            # 如果只有文字，去除HTML标签
            import re
            clean_content = re.sub(r'<[^>]+>', '', submission.content)
            user_message_content += f"\n题目内容：{clean_content}\n请解答这道题。"
        
        # 构建消息
        if image_data_for_ai:
            log("步骤11: 构建多模态消息（文本+图片）")
            user_message = {
                "role": "user",
                "content": [
                    {"type": "text", "text": user_message_content},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type_for_ai};base64,{image_data_for_ai}",
                            "detail": "high"  # 提高图片识别精度
                        }
                    }
                ]
            }
            log("步骤12: 图片已添加到消息中")
        else:
            log("步骤11: 无图片，使用纯文本模式")
            user_message = {
                "role": "user",
                "content": user_message_content
            }
        
        messages.append(user_message)
        log("步骤13: 消息构建完成")
        
        # 调用千问模型API
        from openai import OpenAI
        from flask import current_app
        
        log("步骤14: 准备调用千问API...")
        api_key = current_app.config.get('QWEN_API_KEY', '')
        base_url = current_app.config.get('QWEN_BASE_URL')
        log(f"步骤15: API Key: {api_key[:10] if api_key else '未设置'}...")
        log(f"步骤16: Base URL: {base_url}")
        
        if not api_key:
            raise Exception('千问API Key未配置，请在config.py中设置QWEN_API_KEY')
        
        client = OpenAI(
            api_key=api_key,
            base_url=base_url
        )

        log("步骤17: 发送请求到千问API...")
        completion = client.chat.completions.create(
            model='qwen-vl-max',  # 使用视觉模型
            messages=messages,
            timeout=60  # 设置超时时间
        )
        
        log("步骤18: 收到API响应")

        raw_response = completion.choices[0].message.content
        log(f"步骤19: 原始响应长度: {len(raw_response)}")
        # 安全打印，避免编码错误
        try:
            log(f"步骤19: 原始响应内容: {raw_response[:500]}")
        except:
            log("步骤19: 原始响应内容: [包含特殊字符，已跳过打印]")

        # 处理AI回复，直接使用AI返回的答案
        ai_response = "【批改意见】\n" + raw_response.strip()
        log("步骤20: 处理AI返回答案")

        # 去除作业内容部分和图片数据
        import re
        # 1. 移除所有base64编码的图片数据（包括可能的格式变体）
        ai_response = re.sub(r'src=["\']data:image/[a-zA-Z0-9]+;base64,[^"\']*["\']', '', ai_response)
        # 2. 移除所有可能的图片标签
        ai_response = re.sub(r'<img[^>]*>', '', ai_response)
        # 3. 移除LaTeX数学公式标记 $$
        ai_response = re.sub(r'\$\$', '', ai_response)
        # 4. 移除LaTeX命令如 \cdot, \frac 等，保留内容
        ai_response = re.sub(r'\\[a-zA-Z]+\{([^}]*)\}', r'\1', ai_response)
        ai_response = re.sub(r'\\[a-zA-Z]+', '', ai_response)
        # 5. 移除Markdown加粗标记 **
        ai_response = re.sub(r'\*\*', '', ai_response)
        # 6. 移除多余的空行
        ai_response = re.sub(r'\n{3,}', '\n\n', ai_response)
        # 7. 移除首尾空白
        ai_response = ai_response.strip()
        
        log("步骤21: 清理响应内容完成")
        log("步骤22: 保存AI批改结果到数据库...")
        
        # 保存AI批改结果到数据库
        submission.ai_feedback = ai_response
        submission.ai_graded_at = datetime.utcnow()
        db.session.commit()
        
        log("步骤23: AI批改成功！")

        return jsonify({'feedback': ai_response, 'debug_log': debug_log})
        
    except FileNotFoundError as e:
        import traceback
        error_msg = str(e)
        log(f"错误: 文件未找到 - {error_msg}")
        log(traceback.format_exc())
        return jsonify({'error': f'图片文件不存在，请重新提交作业', 'debug_log': debug_log}), 404
    except Exception as e:
        import traceback
        error_msg = str(e)
        error_type = type(e).__name__
        
        log(f"\n{'='*60}")
        log(f"AI批改发生错误！")
        log(f"错误类型: {error_type}")
        log(f"错误信息: {error_msg}")
        log(f"详细堆栈:")
        log(traceback.format_exc())
        log(f"{'='*60}\n")
        
        # 根据错误类型提供更友好的错误信息
        if 'API' in error_msg or 'api' in error_msg.lower():
            friendly_error = '千问API调用失败，请检查API配置和网络连接'
        elif 'timeout' in error_msg.lower():
            friendly_error = '请求超时，请稍后重试'
        elif 'image' in error_msg.lower() or 'base64' in error_msg.lower():
            friendly_error = '图片处理失败，请检查图片格式'
        else:
            friendly_error = f'AI批改失败：{error_msg}'
        
        return jsonify({'error': friendly_error, 'debug_log': debug_log}), 500
