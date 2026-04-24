from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_cors import CORS
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import os
import uuid

app = Flask(__name__)
CORS(app)

app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
app.config['JWT_SECRET_KEY'] = 'jwt-secret-key-change-in-production'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(days=1)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///memo.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
jwt = JWTManager(app)

class User(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4())[:8])
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    level = db.Column(db.Integer, default=1)
    experience = db.Column(db.Integer, default=0)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def get_level_up_exp(self):
        level = self.level if self.level is not None else 1
        level_requirements = {1: 2, 2: 5, 3: 10, 4: 20, 5: 50}
        return level_requirements.get(level, 50)
    
    def can_level_up(self):
        level = self.level if self.level is not None else 1
        return self.experience >= self.get_level_up_exp()
    
    def to_dict(self):
        level = self.level if self.level is not None else 1
        return {
            'id': self.id,
            'username': self.username,
            'level': level,
            'experience': self.experience or 0,
            'is_admin': self.is_admin or False,
            'level_up_exp': self.get_level_up_exp(),
            'can_level_up': self.can_level_up(),
            'created_at': self.created_at.isoformat()
        }

class Memo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    event_type = db.Column(db.String(50), default='普通')
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    urgency = db.Column(db.String(20), default='普通')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    assigned_by = db.Column(db.String(36), db.ForeignKey('user.id'), nullable=True)
    is_assigned = db.Column(db.Boolean, default=False)
    
    user = db.relationship('User', foreign_keys=[user_id], backref='memos')
    assigner = db.relationship('User', foreign_keys=[assigned_by], backref='assigned_memos')
    
    def to_dict(self):
        assigner_name = None
        if self.assigned_by:
            assigner = User.query.get(self.assigned_by)
            if assigner:
                assigner_name = assigner.username
        
        return {
            'id': self.id,
            'user_id': self.user_id,
            'title': self.title,
            'description': self.description,
            'event_type': self.event_type,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat(),
            'urgency': self.urgency,
            'created_at': self.created_at.isoformat(),
            'assigned_by': self.assigned_by,
            'assigner_name': assigner_name,
            'is_assigned': self.is_assigned
        }

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.String(36), db.ForeignKey('user.id'), nullable=False)
    receiver_id = db.Column(db.String(36), db.ForeignKey('user.id'), nullable=False)
    message_type = db.Column(db.String(20), default='text')
    content = db.Column(db.Text, nullable=True)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    task_title = db.Column(db.String(200), nullable=True)
    task_description = db.Column(db.Text, nullable=True)
    task_event_type = db.Column(db.String(50), nullable=True)
    task_start_time = db.Column(db.DateTime, nullable=True)
    task_end_time = db.Column(db.DateTime, nullable=True)
    task_urgency = db.Column(db.String(20), nullable=True)
    
    task_status = db.Column(db.String(20), default='pending')
    
    sender = db.relationship('User', foreign_keys=[sender_id], backref='sent_messages')
    receiver = db.relationship('User', foreign_keys=[receiver_id], backref='received_messages')
    
    def to_dict(self):
        sender = User.query.get(self.sender_id)
        receiver = User.query.get(self.receiver_id)
        
        return {
            'id': self.id,
            'sender_id': self.sender_id,
            'sender_name': sender.username if sender else None,
            'receiver_id': self.receiver_id,
            'receiver_name': receiver.username if receiver else None,
            'message_type': self.message_type,
            'content': self.content,
            'is_read': self.is_read,
            'created_at': self.created_at.isoformat(),
            'task_title': self.task_title,
            'task_description': self.task_description,
            'task_event_type': self.task_event_type,
            'task_start_time': self.task_start_time.isoformat() if self.task_start_time else None,
            'task_end_time': self.task_end_time.isoformat() if self.task_end_time else None,
            'task_urgency': self.task_urgency,
            'task_status': self.task_status
        }

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    publisher_id = db.Column(db.String(36), db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    event_type = db.Column(db.String(50), default='普通')
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    urgency = db.Column(db.String(20), default='普通')
    required_level = db.Column(db.Integer, default=1)
    is_accepted = db.Column(db.Boolean, default=False)
    accepter_id = db.Column(db.String(36), db.ForeignKey('user.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    accepted_at = db.Column(db.DateTime, nullable=True)
    
    publisher = db.relationship('User', foreign_keys=[publisher_id], backref='published_tasks')
    accepter = db.relationship('User', foreign_keys=[accepter_id], backref='accepted_tasks')
    
    def to_dict(self, current_user_id=None):
        publisher = User.query.get(self.publisher_id)
        accepter = User.query.get(self.accepter_id) if self.accepter_id else None
        
        is_publisher = current_user_id == self.publisher_id if current_user_id else False
        can_accept = False
        if current_user_id and not self.is_accepted and not is_publisher:
            current_user = User.query.get(current_user_id)
            if current_user:
                user_level = current_user.level if current_user.level is not None else 1
                required_level = self.required_level if self.required_level is not None else 1
                if user_level >= required_level:
                    can_accept = True
        
        return {
            'id': self.id,
            'publisher_id': self.publisher_id,
            'publisher_name': publisher.username if publisher else None,
            'title': self.title,
            'description': self.description,
            'event_type': self.event_type,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat(),
            'urgency': self.urgency,
            'required_level': self.required_level,
            'is_accepted': self.is_accepted,
            'accepter_id': self.accepter_id,
            'accepter_name': accepter.username if accepter else None,
            'created_at': self.created_at.isoformat(),
            'accepted_at': self.accepted_at.isoformat() if self.accepted_at else None,
            'is_publisher': is_publisher,
            'can_accept': can_accept,
            'is_long_unclaimed': False
        }

class LevelUpRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey('user.id'), nullable=False)
    current_level = db.Column(db.Integer, nullable=False)
    requested_level = db.Column(db.Integer, nullable=False)
    experience_at_request = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), default='pending')
    admin_id = db.Column(db.String(36), db.ForeignKey('user.id'), nullable=True)
    reject_reason = db.Column(db.Text, nullable=True)
    exp_deducted = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    processed_at = db.Column(db.DateTime, nullable=True)
    
    user = db.relationship('User', foreign_keys=[user_id], backref='level_up_requests')
    admin = db.relationship('User', foreign_keys=[admin_id], backref='processed_requests')
    
    def to_dict(self):
        user = User.query.get(self.user_id)
        admin = User.query.get(self.admin_id) if self.admin_id else None
        
        return {
            'id': self.id,
            'user_id': self.user_id,
            'user_name': user.username if user else None,
            'current_level': self.current_level,
            'requested_level': self.requested_level,
            'experience_at_request': self.experience_at_request,
            'status': self.status,
            'admin_id': self.admin_id,
            'admin_name': admin.username if admin else None,
            'reject_reason': self.reject_reason,
            'exp_deducted': self.exp_deducted,
            'created_at': self.created_at.isoformat(),
            'processed_at': self.processed_at.isoformat() if self.processed_at else None
        }

with app.app_context():
    db.create_all()
    
    inspector = db.inspect(db.engine)
    columns = [col['name'] for col in inspector.get_columns('user')]
    if 'level' not in columns:
        with db.engine.connect() as conn:
            conn.execute(db.text('ALTER TABLE user ADD COLUMN level INTEGER DEFAULT 1'))
            conn.commit()
        print('已添加 user.level 列')
    
    if 'experience' not in columns:
        with db.engine.connect() as conn:
            conn.execute(db.text('ALTER TABLE user ADD COLUMN experience INTEGER DEFAULT 0'))
            conn.commit()
        print('已添加 user.experience 列')
    
    if 'is_admin' not in columns:
        with db.engine.connect() as conn:
            conn.execute(db.text('ALTER TABLE user ADD COLUMN is_admin BOOLEAN DEFAULT FALSE'))
            conn.commit()
        print('已添加 user.is_admin 列')
    
    admin_user = User.query.filter_by(username='admin').first()
    if not admin_user:
        admin_user = User(username='admin')
        admin_user.set_password('admin123')
        admin_user.is_admin = True
        admin_user.level = 5
        admin_user.experience = 100
        db.session.add(admin_user)
        db.session.commit()
        print('已创建管理员账户: admin / admin123')

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'message': '请提供用户名和密码'}), 400
    
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'message': '用户名已存在'}), 400
    
    user = User(username=data['username'])
    user.set_password(data['password'])
    db.session.add(user)
    db.session.commit()
    
    return jsonify({
        'message': '注册成功',
        'user': user.to_dict()
    }), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'message': '请提供用户名和密码'}), 400
    
    user = User.query.filter_by(username=data['username']).first()
    
    if not user or not user.check_password(data['password']):
        return jsonify({'message': '用户名或密码错误'}), 401
    
    access_token = create_access_token(identity=user.id)
    
    return jsonify({
        'message': '登录成功',
        'access_token': access_token,
        'user': user.to_dict()
    }), 200

@app.route('/api/users/search', methods=['GET'])
@jwt_required()
def search_users():
    query = request.args.get('q', '')
    
    if not query:
        return jsonify([]), 200
    
    current_user_id = get_jwt_identity()
    
    users = User.query.filter(
        (User.id.ilike(f'%{query}%')) | 
        (User.username.ilike(f'%{query}%'))
    ).filter(User.id != current_user_id).limit(10).all()
    
    return jsonify([user.to_dict() for user in users]), 200

@app.route('/api/memos', methods=['GET'])
@jwt_required()
def get_memos():
    current_user_id = get_jwt_identity()
    
    memos = Memo.query.filter_by(user_id=current_user_id).all()
    
    def sort_key(memo):
        now = datetime.utcnow()
        time_diff = abs((memo.start_time - now).total_seconds())
        
        urgency_order = {
            '紧急': 0,
            '高': 1,
            '普通': 2,
            '低': 3
        }
        
        return (
            time_diff < 3600,
            -urgency_order.get(memo.urgency, 2),
            memo.created_at
        )
    
    sorted_memos = sorted(memos, key=sort_key, reverse=True)
    
    return jsonify([memo.to_dict() for memo in sorted_memos]), 200

@app.route('/api/memos', methods=['POST'])
@jwt_required()
def create_memo():
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    required_fields = ['title', 'start_time', 'end_time']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'message': f'缺少必要字段: {field}'}), 400
    
    try:
        start_time = datetime.fromisoformat(data['start_time'].replace('Z', '+00:00'))
        end_time = datetime.fromisoformat(data['end_time'].replace('Z', '+00:00'))
    except ValueError:
        return jsonify({'message': '时间格式错误'}), 400
    
    memo = Memo(
        user_id=current_user_id,
        title=data['title'],
        description=data.get('description', ''),
        event_type=data.get('event_type', '普通'),
        start_time=start_time,
        end_time=end_time,
        urgency=data.get('urgency', '普通')
    )
    
    db.session.add(memo)
    db.session.commit()
    
    return jsonify({
        'message': '备忘录创建成功',
        'memo': memo.to_dict()
    }), 201

@app.route('/api/memos/<int:memo_id>', methods=['PUT'])
@jwt_required()
def update_memo(memo_id):
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    memo = Memo.query.filter_by(id=memo_id, user_id=current_user_id).first()
    
    if not memo:
        return jsonify({'message': '备忘录不存在'}), 404
    
    if data.get('title'):
        memo.title = data['title']
    if 'description' in data:
        memo.description = data['description']
    if data.get('event_type'):
        memo.event_type = data['event_type']
    if data.get('urgency'):
        memo.urgency = data['urgency']
    if data.get('start_time'):
        try:
            memo.start_time = datetime.fromisoformat(data['start_time'].replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'message': '时间格式错误'}), 400
    if data.get('end_time'):
        try:
            memo.end_time = datetime.fromisoformat(data['end_time'].replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'message': '时间格式错误'}), 400
    
    db.session.commit()
    
    return jsonify({
        'message': '备忘录更新成功',
        'memo': memo.to_dict()
    }), 200

@app.route('/api/memos/<int:memo_id>', methods=['DELETE'])
@jwt_required()
def delete_memo(memo_id):
    current_user_id = get_jwt_identity()
    
    memo = Memo.query.filter_by(id=memo_id, user_id=current_user_id).first()
    
    if not memo:
        return jsonify({'message': '备忘录不存在'}), 404
    
    db.session.delete(memo)
    db.session.commit()
    
    return jsonify({'message': '备忘录删除成功'}), 200

@app.route('/api/memos/user/<user_id>', methods=['GET'])
@jwt_required()
def get_user_memos(user_id):
    current_user_id = get_jwt_identity()
    
    target_user = User.query.filter_by(id=user_id).first()
    if not target_user:
        return jsonify({'message': '用户不存在'}), 404
    
    memos = Memo.query.filter_by(user_id=user_id).all()
    
    def sort_key(memo):
        now = datetime.utcnow()
        time_diff = abs((memo.start_time - now).total_seconds())
        
        urgency_order = {
            '紧急': 0,
            '高': 1,
            '普通': 2,
            '低': 3
        }
        
        return (
            time_diff < 3600,
            -urgency_order.get(memo.urgency, 2),
            memo.created_at
        )
    
    sorted_memos = sorted(memos, key=sort_key, reverse=True)
    
    return jsonify({
        'user': target_user.to_dict(),
        'memos': [memo.to_dict() for memo in sorted_memos]
    }), 200

@app.route('/api/messages', methods=['GET'])
@jwt_required()
def get_messages():
    current_user_id = get_jwt_identity()
    
    messages = Message.query.filter(
        (Message.sender_id == current_user_id) | 
        (Message.receiver_id == current_user_id)
    ).order_by(Message.created_at.desc()).all()
    
    unread_count = Message.query.filter_by(
        receiver_id=current_user_id,
        is_read=False
    ).count()
    
    return jsonify({
        'messages': [msg.to_dict() for msg in messages],
        'unread_count': unread_count
    }), 200

@app.route('/api/messages/unread', methods=['GET'])
@jwt_required()
def get_unread_count():
    current_user_id = get_jwt_identity()
    
    unread_count = Message.query.filter_by(
        receiver_id=current_user_id,
        is_read=False
    ).count()
    
    return jsonify({'unread_count': unread_count}), 200

@app.route('/api/messages/send', methods=['POST'])
@jwt_required()
def send_message():
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    target_identifier = data.get('target_user')
    if not target_identifier:
        return jsonify({'message': '请提供目标用户ID或用户名'}), 400
    
    target_user = User.query.filter(
        (User.id == target_identifier) | 
        (User.username == target_identifier)
    ).first()
    
    if not target_user:
        return jsonify({'message': '目标用户不存在'}), 404
    
    if target_user.id == current_user_id:
        return jsonify({'message': '不能给自己发送消息'}), 400
    
    message_type = data.get('message_type', 'text')
    
    message = Message(
        sender_id=current_user_id,
        receiver_id=target_user.id,
        message_type=message_type,
        content=data.get('content', '')
    )
    
    if message_type == 'task_request':
        required_fields = ['title', 'start_time', 'end_time']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'message': f'缺少必要字段: {field}'}), 400
        
        try:
            message.task_start_time = datetime.fromisoformat(data['start_time'].replace('Z', '+00:00'))
            message.task_end_time = datetime.fromisoformat(data['end_time'].replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'message': '时间格式错误'}), 400
        
        message.task_title = data.get('title')
        message.task_description = data.get('description', '')
        message.task_event_type = data.get('event_type', '普通')
        message.task_urgency = data.get('urgency', '普通')
        message.task_status = 'pending'
    
    db.session.add(message)
    db.session.commit()
    
    return jsonify({
        'message': '消息发送成功',
        'message_data': message.to_dict()
    }), 201

@app.route('/api/messages/<int:message_id>/read', methods=['POST'])
@jwt_required()
def mark_message_read(message_id):
    current_user_id = get_jwt_identity()
    
    message = Message.query.filter_by(
        id=message_id,
        receiver_id=current_user_id
    ).first()
    
    if not message:
        return jsonify({'message': '消息不存在'}), 404
    
    message.is_read = True
    db.session.commit()
    
    return jsonify({'message': '已标记为已读'}), 200

@app.route('/api/messages/<int:message_id>/accept', methods=['POST'])
@jwt_required()
def accept_task_request(message_id):
    current_user_id = get_jwt_identity()
    
    message = Message.query.filter_by(
        id=message_id,
        receiver_id=current_user_id,
        message_type='task_request',
        task_status='pending'
    ).first()
    
    if not message:
        return jsonify({'message': '任务请求不存在或已处理'}), 404
    
    memo = Memo(
        user_id=current_user_id,
        title=message.task_title,
        description=message.task_description or '',
        event_type=message.task_event_type or '普通',
        start_time=message.task_start_time,
        end_time=message.task_end_time,
        urgency=message.task_urgency or '普通',
        assigned_by=message.sender_id,
        is_assigned=True
    )
    
    message.task_status = 'accepted'
    message.is_read = True
    
    db.session.add(memo)
    db.session.commit()
    
    return jsonify({
        'message': '任务已接受并添加到备忘录',
        'memo': memo.to_dict()
    }), 200

@app.route('/api/messages/<int:message_id>/reject', methods=['POST'])
@jwt_required()
def reject_task_request(message_id):
    current_user_id = get_jwt_identity()
    data = request.get_json() or {}
    
    message = Message.query.filter_by(
        id=message_id,
        receiver_id=current_user_id,
        message_type='task_request',
        task_status='pending'
    ).first()
    
    if not message:
        return jsonify({'message': '任务请求不存在或已处理'}), 404
    
    message.task_status = 'rejected'
    message.is_read = True
    
    reject_reason = data.get('reason', '')
    receiver_name = message.receiver.username if message.receiver else '未知用户'
    
    notification_to_sender = f"用户 {receiver_name} 拒绝了您的任务请求"
    if reject_reason:
        notification_to_sender += f"，原因：{reject_reason}"
    
    notification_to_assigner = Message(
        sender_id=current_user_id,
        receiver_id=message.sender_id,
        message_type='notification',
        content=notification_to_sender
    )
    
    db.session.add(notification_to_assigner)
    db.session.commit()
    
    return jsonify({
        'message': '任务已拒绝，已通知指派方'
    }), 200

@app.route('/api/memos/assign', methods=['POST'])
@jwt_required()
def assign_memo():
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    target_identifier = data.get('target_user')
    if not target_identifier:
        return jsonify({'message': '请提供目标用户ID或用户名'}), 400
    
    target_user = User.query.filter(
        (User.id == target_identifier) | 
        (User.username == target_identifier)
    ).first()
    
    if not target_user:
        return jsonify({'message': '目标用户不存在'}), 404
    
    if target_user.id == current_user_id:
        return jsonify({'message': '不能分派给自己'}), 400
    
    required_fields = ['title', 'start_time', 'end_time']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'message': f'缺少必要字段: {field}'}), 400
    
    try:
        start_time = datetime.fromisoformat(data['start_time'].replace('Z', '+00:00'))
        end_time = datetime.fromisoformat(data['end_time'].replace('Z', '+00:00'))
    except ValueError:
        return jsonify({'message': '时间格式错误'}), 400
    
    message = Message(
        sender_id=current_user_id,
        receiver_id=target_user.id,
        message_type='task_request',
        content=f"用户 {User.query.get(current_user_id).username} 向您发起了一个任务指派请求",
        task_title=data['title'],
        task_description=data.get('description', ''),
        task_event_type=data.get('event_type', '普通'),
        task_start_time=start_time,
        task_end_time=end_time,
        task_urgency=data.get('urgency', '普通'),
        task_status='pending'
    )
    
    db.session.add(message)
    db.session.commit()
    
    return jsonify({
        'message': f'任务请求已发送给用户 {target_user.username}，等待对方确认',
        'message_data': message.to_dict()
    }), 201

@app.route('/api/tasks', methods=['GET'])
@jwt_required(optional=True)
def get_tasks():
    current_user_id = get_jwt_identity()
    
    unaccepted_tasks = Task.query.filter_by(is_accepted=False).order_by(Task.created_at.asc()).all()
    
    unaccepted_task_ids = [task.id for task in unaccepted_tasks]
    
    all_tasks = Task.query.order_by(Task.created_at.desc()).all()
    
    task_list = []
    long_unclaimed_ids = set()
    
    if len(unaccepted_task_ids) >= 5:
        long_unclaimed_ids = set(unaccepted_task_ids[:3])
    
    for task in all_tasks:
        task_dict = task.to_dict(current_user_id)
        if task.id in long_unclaimed_ids:
            task_dict['is_long_unclaimed'] = True
        task_list.append(task_dict)
    
    return jsonify({
        'tasks': task_list,
        'total': len(all_tasks)
    }), 200

@app.route('/api/tasks', methods=['POST'])
@jwt_required()
def create_task():
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    required_fields = ['title', 'start_time', 'end_time']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'message': f'缺少必要字段: {field}'}), 400
    
    required_level = data.get('required_level', 1)
    if not isinstance(required_level, int) or required_level < 1 or required_level > 5:
        return jsonify({'message': '要求等级必须是1-5之间的整数'}), 400
    
    try:
        start_time = datetime.fromisoformat(data['start_time'].replace('Z', '+00:00'))
        end_time = datetime.fromisoformat(data['end_time'].replace('Z', '+00:00'))
    except ValueError:
        return jsonify({'message': '时间格式错误'}), 400
    
    task = Task(
        publisher_id=current_user_id,
        title=data['title'],
        description=data.get('description', ''),
        event_type=data.get('event_type', '普通'),
        start_time=start_time,
        end_time=end_time,
        urgency=data.get('urgency', '普通'),
        required_level=required_level
    )
    
    db.session.add(task)
    db.session.commit()
    
    return jsonify({
        'message': '任务发布成功',
        'task': task.to_dict(current_user_id)
    }), 201

@app.route('/api/tasks/<int:task_id>/accept', methods=['POST'])
@jwt_required()
def accept_task(task_id):
    current_user_id = get_jwt_identity()
    
    task = Task.query.filter_by(id=task_id, is_accepted=False).first()
    
    if not task:
        return jsonify({'message': '任务不存在或已被领取'}), 404
    
    if task.publisher_id == current_user_id:
        return jsonify({'message': '不能领取自己发布的任务'}), 400
    
    current_user = User.query.get(current_user_id)
    if current_user.level < task.required_level:
        return jsonify({'message': f'您的等级不足，需要等级{task.required_level}才能领取此任务'}), 403
    
    memo = Memo(
        user_id=current_user_id,
        title=task.title,
        description=task.description or '',
        event_type=task.event_type or '普通',
        start_time=task.start_time,
        end_time=task.end_time,
        urgency=task.urgency or '普通',
        assigned_by=task.publisher_id,
        is_assigned=True
    )
    
    task.is_accepted = True
    task.accepter_id = current_user_id
    task.accepted_at = datetime.utcnow()
    
    current_user = User.query.get(current_user_id)
    exp_gained = task.required_level
    current_user.experience += exp_gained
    
    db.session.add(memo)
    db.session.commit()
    
    return jsonify({
        'message': f'任务已领取并添加到您的备忘录，获得 {exp_gained} 经验值',
        'task': task.to_dict(current_user_id),
        'memo': memo.to_dict(),
        'experience_gained': exp_gained,
        'user': current_user.to_dict()
    }), 200

@app.route('/api/users/current', methods=['GET'])
@jwt_required()
def get_current_user():
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({'message': '用户不存在'}), 404
    
    return jsonify(user.to_dict()), 200

@app.route('/api/users/level-up-request', methods=['POST'])
@jwt_required()
def request_level_up():
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({'message': '用户不存在'}), 404
    
    existing_request = LevelUpRequest.query.filter_by(
        user_id=current_user_id,
        status='pending'
    ).first()
    
    if existing_request:
        return jsonify({'message': '您已有一个待处理的升级申请'}), 400
    
    if not user.can_level_up():
        return jsonify({
            'message': '经验值不足，无法申请升级',
            'current_exp': user.experience,
            'required_exp': user.get_level_up_exp()
        }), 400
    
    level_up_request = LevelUpRequest(
        user_id=current_user_id,
        current_level=user.level,
        requested_level=user.level + 1,
        experience_at_request=user.experience,
        status='pending'
    )
    
    db.session.add(level_up_request)
    db.session.commit()
    
    return jsonify({
        'message': '升级申请已提交，请等待管理员审核',
        'request': level_up_request.to_dict()
    }), 201

@app.route('/api/users/my-requests', methods=['GET'])
@jwt_required()
def get_my_level_up_requests():
    current_user_id = get_jwt_identity()
    
    requests = LevelUpRequest.query.filter_by(
        user_id=current_user_id
    ).order_by(LevelUpRequest.created_at.desc()).all()
    
    return jsonify({
        'requests': [req.to_dict() for req in requests]
    }), 200

@app.route('/api/admin/users', methods=['GET'])
@jwt_required()
def admin_get_all_users():
    current_user_id = get_jwt_identity()
    current_user = User.query.get(current_user_id)
    
    if not current_user or not current_user.is_admin:
        return jsonify({'message': '权限不足，需要管理员权限'}), 403
    
    users = User.query.order_by(User.created_at.desc()).all()
    
    return jsonify({
        'users': [user.to_dict() for user in users],
        'total': len(users)
    }), 200

@app.route('/api/admin/users/<user_id>/memos', methods=['GET'])
@jwt_required()
def admin_get_user_memos(user_id):
    current_user_id = get_jwt_identity()
    current_user = User.query.get(current_user_id)
    
    if not current_user or not current_user.is_admin:
        return jsonify({'message': '权限不足，需要管理员权限'}), 403
    
    target_user = User.query.filter_by(id=user_id).first()
    if not target_user:
        return jsonify({'message': '用户不存在'}), 404
    
    memos = Memo.query.filter_by(user_id=user_id).all()
    
    def sort_key(memo):
        now = datetime.utcnow()
        time_diff = abs((memo.start_time - now).total_seconds())
        
        urgency_order = {
            '紧急': 0,
            '高': 1,
            '普通': 2,
            '低': 3
        }
        
        return (
            time_diff < 3600,
            -urgency_order.get(memo.urgency, 2),
            memo.created_at
        )
    
    sorted_memos = sorted(memos, key=sort_key, reverse=True)
    
    return jsonify({
        'user': target_user.to_dict(),
        'memos': [memo.to_dict() for memo in sorted_memos]
    }), 200

@app.route('/api/admin/level-up-requests', methods=['GET'])
@jwt_required()
def admin_get_level_up_requests():
    current_user_id = get_jwt_identity()
    current_user = User.query.get(current_user_id)
    
    if not current_user or not current_user.is_admin:
        return jsonify({'message': '权限不足，需要管理员权限'}), 403
    
    status = request.args.get('status', None)
    
    query = LevelUpRequest.query
    if status:
        query = query.filter_by(status=status)
    
    requests = query.order_by(LevelUpRequest.created_at.desc()).all()
    
    return jsonify({
        'requests': [req.to_dict() for req in requests],
        'total': len(requests)
    }), 200

@app.route('/api/admin/level-up-requests/<int:request_id>/approve', methods=['POST'])
@jwt_required()
def admin_approve_level_up(request_id):
    current_user_id = get_jwt_identity()
    current_user = User.query.get(current_user_id)
    
    if not current_user or not current_user.is_admin:
        return jsonify({'message': '权限不足，需要管理员权限'}), 403
    
    level_up_request = LevelUpRequest.query.filter_by(
        id=request_id,
        status='pending'
    ).first()
    
    if not level_up_request:
        return jsonify({'message': '申请不存在或已处理'}), 404
    
    user = User.query.get(level_up_request.user_id)
    if not user:
        return jsonify({'message': '用户不存在'}), 404
    
    level_up_request.status = 'approved'
    level_up_request.admin_id = current_user_id
    level_up_request.processed_at = datetime.utcnow()
    
    user.level += 1
    user.experience = 0
    
    notification = Message(
        sender_id=current_user_id,
        receiver_id=user.id,
        message_type='notification',
        content=f'恭喜！您的升级申请已通过，当前等级为 {user.level} 级。'
    )
    
    db.session.add(notification)
    db.session.commit()
    
    return jsonify({
        'message': '升级申请已通过',
        'request': level_up_request.to_dict(),
        'user': user.to_dict()
    }), 200

@app.route('/api/admin/level-up-requests/<int:request_id>/reject', methods=['POST'])
@jwt_required()
def admin_reject_level_up(request_id):
    current_user_id = get_jwt_identity()
    current_user = User.query.get(current_user_id)
    
    if not current_user or not current_user.is_admin:
        return jsonify({'message': '权限不足，需要管理员权限'}), 403
    
    data = request.get_json() or {}
    reject_reason = data.get('reason', '')
    exp_deducted = data.get('exp_deducted', 0)
    
    if exp_deducted < 0:
        return jsonify({'message': '扣除的经验值不能为负数'}), 400
    
    level_up_request = LevelUpRequest.query.filter_by(
        id=request_id,
        status='pending'
    ).first()
    
    if not level_up_request:
        return jsonify({'message': '申请不存在或已处理'}), 404
    
    user = User.query.get(level_up_request.user_id)
    if not user:
        return jsonify({'message': '用户不存在'}), 404
    
    level_up_request.status = 'rejected'
    level_up_request.admin_id = current_user_id
    level_up_request.reject_reason = reject_reason
    level_up_request.exp_deducted = exp_deducted
    level_up_request.processed_at = datetime.utcnow()
    
    if exp_deducted > 0:
        user.experience = max(0, user.experience - exp_deducted)
    
    notification_content = f'很遗憾，您的升级申请被拒绝了。'
    if reject_reason:
        notification_content += f' 原因：{reject_reason}'
    if exp_deducted > 0:
        notification_content += f' 已扣除经验值：{exp_deducted}'
    
    notification = Message(
        sender_id=current_user_id,
        receiver_id=user.id,
        message_type='notification',
        content=notification_content
    )
    
    db.session.add(notification)
    db.session.commit()
    
    return jsonify({
        'message': '升级申请已拒绝',
        'request': level_up_request.to_dict(),
        'user': user.to_dict()
    }), 200

if __name__ == '__main__':
    app.run(debug=True, port=5000)
