from flask import render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user

from . import main
from ..models import db, Classroom, User, Message


@main.route('/messages')
@login_required
def messages():
    # 获取联系人列表
    contacts = []
    selected_contact = None
    contact_id = request.args.get('contact_id', type=int)
    query = request.args.get('q')
    class_id = request.args.get('class_id', type=int)

    # 教师需要班级列表用于筛选
    managed_classrooms = current_user.managed_classrooms if current_user.role == 'teacher' else []

    if current_user.role == 'student' and current_user.classrooms:
        # 学生：联系人是所在班级的教师
        classroom = current_user.classrooms[0]
        teacher = classroom.teacher_obj
        if teacher:
            contacts = [teacher]
            if not contact_id:
                contact_id = teacher.id
    elif current_user.role == 'teacher':
        # 教师：联系人是所管理班级的所有学生（去重）
        if class_id:
            target_classrooms = [c for c in managed_classrooms if c.id == class_id]
        else:
            target_classrooms = managed_classrooms

        seen_ids = set()
        for classroom in target_classrooms:
            students_query = classroom.students
            if query:
                students_query = students_query.filter(
                    User.real_name.contains(query) | User.username.contains(query)
                )
            for student in students_query:
                if student.id not in seen_ids:
                    contacts.append(student)
                    seen_ids.add(student.id)

        if not contact_id and contacts:
            contact_id = contacts[0].id

    conversation = []
    if contact_id:
        valid_contact_ids = [c.id for c in contacts]
        if contact_id not in valid_contact_ids:
            contact_id = contacts[0].id if contacts else None

    if contact_id:
        selected_contact = User.query.get(contact_id)
        if selected_contact:
            conversation = Message.query.filter(
                db.or_(
                    db.and_(Message.sender_id == current_user.id, Message.recipient_id == contact_id),
                    db.and_(Message.sender_id == contact_id, Message.recipient_id == current_user.id)
                )
            ).order_by(Message.timestamp.asc()).all()

    return render_template('messages.html', title='消息',
                          contacts=contacts,
                          selected_contact=selected_contact,
                          conversation=conversation,
                          managed_classrooms=managed_classrooms,
                          query=query,
                          class_id=class_id)


@main.route('/send_message/<int:recipient_id>', methods=['POST'])
@login_required
def send_message(recipient_id):
    recipient = User.query.get(recipient_id)
    if not recipient:
        flash('消息接收者不存在', 'danger')
        return redirect(url_for('main.messages'))

    if current_user.role == 'student' and current_user.classrooms:
        classroom = current_user.classrooms[0]
        if classroom.teacher_id != recipient_id:
            flash('无权给该用户发送消息', 'danger')
            return redirect(url_for('main.messages'))
    elif current_user.role == 'teacher':
        student_class_ids = [c.id for c in current_user.managed_classrooms]
        is_my_student = User.query.filter(
            User.id == recipient_id,
            User.classrooms.any(Classroom.id.in_(student_class_ids))
        ).first()
        if not is_my_student:
            flash('无权给该用户发送消息', 'danger')
            return redirect(url_for('main.messages'))
    else:
        flash('当前用户角色无权发送消息', 'danger')
        return redirect(url_for('main.messages'))

    content = request.form.get('content')
    if content:
        msg = Message(sender_id=current_user.id, recipient_id=recipient_id, content=content)
        db.session.add(msg)
        db.session.commit()
        flash('消息已发送', 'success')
    return redirect(url_for('main.messages', contact_id=recipient_id))
