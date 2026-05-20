from flask import render_template, request, flash, redirect, url_for, current_app, jsonify
from flask_login import login_required, current_user
from datetime import datetime
import os
import re as re_module
import base64 as base64_module

from . import main
from ..models import db, HomeworkSubmission
from ..utils.security import sanitize_html


@main.route('/homework')
@login_required
def homework():
    page = request.args.get('page', 1, type=int)
    if current_user.role == 'student':
        submissions = HomeworkSubmission.query.filter(
            HomeworkSubmission.student_id == current_user.id
        ).order_by(HomeworkSubmission.submitted_at.desc()).paginate(page=page, per_page=10, error_out=False)
        return render_template('homework.html', title='作业提交', submissions=submissions, role='student')
    managed_classes = current_user.managed_classrooms
    class_ids = [c.id for c in managed_classes]
    submissions = HomeworkSubmission.query.filter(
        HomeworkSubmission.classroom_id.in_(class_ids)
    ).order_by(HomeworkSubmission.submitted_at.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template('homework.html', title='作业批改', submissions=submissions, role='teacher')


@main.route('/homework/<int:submission_id>')
@login_required
def homework_detail(submission_id):
    submission = HomeworkSubmission.query.get_or_404(submission_id)
    if current_user.role == 'student':
        if submission.student_id != current_user.id:
            flash('无权查看该作业', 'danger')
            return redirect(url_for('main.homework'))
    else:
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
    classroom = submission.classroom
    if classroom.teacher_id != current_user.id:
        flash('无权删除该作业', 'danger')
        return redirect(url_for('main.homework'))

    if submission.image_filename:
        upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'homework')
        image_path = os.path.join(upload_dir, submission.image_filename)
        if os.path.exists(image_path):
            os.remove(image_path)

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
        title = (request.form.get('title') or '').strip()
        content = sanitize_html(request.form.get('content'))

        if not title:
            flash('作业标题不能为空', 'danger')
            return redirect(url_for('main.submit_homework'))
        if len(title) > 100:
            flash('作业标题不能超过100个字符', 'danger')
            return redirect(url_for('main.submit_homework'))

        classrooms = current_user.classrooms
        if not classrooms:
            flash('您还没有加入任何班级', 'danger')
            return redirect(url_for('main.homework'))

        classroom_id = request.form.get('classroom_id')
        if classroom_id:
            classroom_id = int(classroom_id)
            if classroom_id not in [c.id for c in classrooms]:
                flash('无效的班级选择', 'danger')
                return redirect(url_for('main.submit_homework'))
        else:
            classroom_id = classrooms[0].id

        image_filename = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename:
                import time
                base_name = secure_filename(file.filename)
                max_base_len = 40
                if len(base_name) > max_base_len:
                    name, ext = os.path.splitext(base_name)
                    base_name = name[:max_base_len] + ext
                filename = f"homework_{current_user.id}_{int(time.time())}_{base_name}"

                upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'homework')
                if not os.path.exists(upload_dir):
                    os.makedirs(upload_dir)

                file.save(os.path.join(upload_dir, filename))
                image_filename = filename

        if not image_filename and content:
            img_pattern = r'<img[^>]+src=["\']data:image/(png|jpeg|jpg|gif);base64,([A-Za-z0-9+/=]+)["\']'
            match = re_module.search(img_pattern, content)
            if match:
                img_type = match.group(1)
                base64_data = match.group(2)
                try:
                    image_data = base64_module.b64decode(base64_data)
                    filename = f"homework_{current_user.id}_{int(time.time())}.{img_type}"
                    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'homework')
                    if not os.path.exists(upload_dir):
                        os.makedirs(upload_dir)
                    image_path = os.path.join(upload_dir, filename)
                    with open(image_path, 'wb') as f:
                        f.write(image_data)
                    image_filename = filename
                    content = re_module.sub(img_pattern, '<p>[图片已保存]</p>', content, count=1)
                except Exception as e:
                    current_app.logger.error(f"提取base64图片失败: {e}")

        if content:
            content = re_module.sub(
                r'<img[^>]+src=["\']data:image/(png|jpeg|jpg|gif);base64,[A-Za-z0-9+/=]+["\'][^>]*>',
                '<p>[图片已保存]</p>',
                content
            )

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

    classrooms = current_user.classrooms
    return render_template('submit_homework.html', title='提交作业', classrooms=classrooms)


@main.route('/grade_homework/<int:submission_id>', methods=['GET', 'POST'])
@login_required
def grade_homework(submission_id):
    if current_user.role != 'teacher':
        flash('只有老师可以批改作业', 'danger')
        return redirect(url_for('main.homework'))

    submission = HomeworkSubmission.query.get_or_404(submission_id)
    classroom = submission.classroom
    if classroom.teacher_id != current_user.id:
        flash('无权批改该作业', 'danger')
        return redirect(url_for('main.homework'))

    if request.method == 'POST':
        feedback = sanitize_html(request.form.get('feedback'))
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
    debug_log = []

    def log(message):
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
            classroom = submission.classroom
            if classroom.teacher_id != current_user.id:
                return jsonify({'error': '无权批改该作业', 'debug_log': debug_log}), 403
        elif current_user.role == 'student':
            if submission.student_id != current_user.id:
                return jsonify({'error': '无权批改该作业', 'debug_log': debug_log}), 403
        else:
            return jsonify({'error': '只有老师和学生可以使用AI批改', 'debug_log': debug_log}), 403

        image_data_for_ai = None
        mime_type_for_ai = None

        if submission.image_filename:
            upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'homework')
            image_path = os.path.join(upload_dir, submission.image_filename)
            if os.path.exists(image_path):
                import base64
                with open(image_path, 'rb') as img_file:
                    image_data_for_ai = base64.b64encode(img_file.read()).decode('utf-8')
                mime_type_for_ai = 'image/png' if submission.image_filename.lower().endswith('.png') else 'image/jpeg'

        if not image_data_for_ai and submission.content:
            img_pattern = r'<img[^>]+src=["\']data:image/(png|jpeg|jpg|gif);base64,([A-Za-z0-9+/=]+)["\']'
            match = re_module.search(img_pattern, submission.content)
            if match:
                img_type = match.group(1)
                image_data_for_ai = match.group(2)
                mime_type_for_ai = f'image/{img_type}'

        messages = [{"role": "system", "content": "你是一位智能学习助手，耐心、专业、友好。学生可能会向你请教任何学科的问题，请认真分析并给出清晰、准确的回答。回答时请直接针对问题作答，保持简洁易懂。如果图片中有题目或内容，请仔细识别并完整回答。"}]

        user_message_content = f"标题：{submission.title}\n"
        if image_data_for_ai:
            user_message_content += "请查看图片中的内容，帮助学生解答问题。如果图片中有题目，请完整回答。"
        elif submission.content:
            import re
            clean_content = re.sub(r'<[^>]+>', '', submission.content)
            user_message_content += f"\n学生的问题：{clean_content}\n请帮助学生解答这个问题。"

        if image_data_for_ai:
            user_message = {
                "role": "user",
                "content": [
                    {"type": "text", "text": user_message_content},
                    {"type": "image_url", "image_url": {"url": f"data:{mime_type_for_ai};base64,{image_data_for_ai}", "detail": "high"}}
                ]
            }
        else:
            user_message = {"role": "user", "content": user_message_content}

        messages.append(user_message)

        from openai import OpenAI
        api_key = current_app.config.get('QWEN_API_KEY', '')
        base_url = current_app.config.get('QWEN_BASE_URL')
        if not api_key:
            raise Exception('千问API Key未配置，请在config.py中设置QWEN_API_KEY')

        client = OpenAI(api_key=api_key, base_url=base_url)
        completion = client.chat.completions.create(
            model='qwen-vl-max',
            messages=messages,
            timeout=60
        )

        raw_response = completion.choices[0].message.content
        ai_response = "【批改意见】\n" + raw_response.strip()

        import re
        ai_response = re.sub(r'src=["\']data:image/[a-zA-Z0-9]+;base64,[^"\']*["\']', '', ai_response)
        ai_response = re.sub(r'<img[^>]*>', '', ai_response)
        ai_response = re.sub(r'\$\$', '', ai_response)
        ai_response = re.sub(r'\\[a-zA-Z]+\{([^}]*)\}', r'\1', ai_response)
        ai_response = re.sub(r'\\[a-zA-Z]+', '', ai_response)
        ai_response = re.sub(r'\*\*', '', ai_response)
        ai_response = re.sub(r'\n{3,}', '\n\n', ai_response)
        ai_response = ai_response.strip()

        submission.ai_feedback = ai_response
        submission.ai_graded_at = datetime.utcnow()
        db.session.commit()

        return jsonify({'feedback': ai_response, 'debug_log': debug_log})

    except FileNotFoundError:
        return jsonify({'error': '图片文件不存在，请重新提交作业', 'debug_log': debug_log}), 404
    except Exception as e:
        error_msg = str(e)
        if 'API' in error_msg or 'api' in error_msg.lower():
            friendly_error = '千问API调用失败，请检查API配置和网络连接'
        elif 'timeout' in error_msg.lower():
            friendly_error = '请求超时，请稍后重试'
        elif 'image' in error_msg.lower() or 'base64' in error_msg.lower():
            friendly_error = '图片处理失败，请检查图片格式'
        else:
            friendly_error = f'AI批改失败：{error_msg}'

        return jsonify({'error': friendly_error, 'debug_log': debug_log}), 500
