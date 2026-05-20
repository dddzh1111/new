from flask import render_template, request, flash, redirect, url_for, current_app, jsonify, send_from_directory
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import os

from . import main
from ..models import db, Video, Resource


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
                    file_type=ext[1:],
                    grade=grade,
                    subject=subject,
                    teacher_id=current_user.id,
                    school_id=current_user.school_id
                )
                db.session.add(new_resource)
                db.session.commit()
                flash('图书资源上传成功！', 'success')
                return redirect(url_for('main.learning_center'))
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
        flash('请选择有效的 MP4 视频文件', 'danger')

    return render_template('upload_video.html', title='上传视频')


@main.route('/video/<int:video_id>')
@login_required
def watch_video(video_id):
    video = Video.query.get_or_404(video_id)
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
    if resource.school_id != current_user.school_id:
        flash('无权查看该资源', 'danger')
        return redirect(url_for('main.learning_center'))

    resource.downloads += 1
    db.session.commit()
    return redirect(url_for('static', filename='uploads/' + resource.filename))


@main.route('/download_resource/<int:resource_id>')
@login_required
def download_resource(resource_id):
    resource = Resource.query.get_or_404(resource_id)
    if resource.school_id != current_user.school_id:
        flash('无权下载该资源', 'danger')
        return redirect(url_for('main.learning_center'))

    resource.downloads += 1
    db.session.commit()
    return redirect(url_for('static', filename='uploads/' + resource.filename))


@main.route('/preview_resource/<int:resource_id>')
@login_required
def preview_resource(resource_id):
    resource = Resource.query.get_or_404(resource_id)
    if resource.school_id != current_user.school_id:
        flash('无权预览该资源', 'danger')
        return redirect(url_for('main.learning_center'))

    upload_dir = current_app.config['UPLOAD_FOLDER']

    if resource.file_type == 'pdf':
        return send_from_directory(upload_dir, resource.filename, mimetype='application/pdf')
    if resource.file_type == 'txt':
        return send_from_directory(upload_dir, resource.filename, mimetype='text/plain; charset=utf-8')
    return redirect(url_for('main.download_resource', resource_id=resource.id))


@main.route('/delete_video/<int:video_id>', methods=['POST'])
@login_required
def delete_video(video_id):
    if current_user.role != 'teacher':
        return jsonify({'success': False, 'error': '只有教师可以删除视频'}), 403

    video = Video.query.get_or_404(video_id)
    if video.teacher_id != current_user.id:
        return jsonify({'success': False, 'error': '无权删除该视频'}), 403

    try:
        upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], video.filename)
        if os.path.exists(upload_path):
            os.remove(upload_path)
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
    if resource.teacher_id != current_user.id:
        return jsonify({'success': False, 'error': '无权删除该资源'}), 403

    try:
        upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], resource.filename)
        if os.path.exists(upload_path):
            os.remove(upload_path)
        db.session.delete(resource)
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500
