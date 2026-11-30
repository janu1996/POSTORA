from datetime import datetime
from extensions import db


# =====================================================
# USER MODEL
# =====================================================

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    brands = db.relationship("Brand", backref="user", lazy=True)
    posts = db.relationship("Post", backref="user", lazy=True)
    media_files = db.relationship("Media", backref="user", lazy=True)


# =====================================================
# BRAND MODEL
# =====================================================

class Brand(db.Model):
    __tablename__ = "brands"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    brand_name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    logo = db.Column(db.String(255))


# =====================================================
# POST MODEL
# =====================================================

class Post(db.Model):
    __tablename__ = "posts"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    brand_id = db.Column(db.Integer, db.ForeignKey("brands.id"), nullable=True)

    title = db.Column(db.String(200), nullable=False)
    caption = db.Column(db.Text)
    hashtags = db.Column(db.Text)
    platform = db.Column(db.String(50))
    status = db.Column(db.String(50), default="Draft")

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    brand = db.relationship("Brand", backref="posts")
    media = db.relationship("Media", backref="post", uselist=False)
    calendar_entry = db.relationship(
        "ContentCalendar",
        backref="post",
        uselist=False
    )
    approvals = db.relationship("Approval", backref="post", lazy=True)


# =====================================================
# MEDIA MODEL
# =====================================================

class Media(db.Model):
    __tablename__ = "media"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    brand_id = db.Column(db.Integer, db.ForeignKey("brands.id"), nullable=True)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.id"), nullable=True)

    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)


# =====================================================
# CONTENT CALENDAR MODEL
# =====================================================

class ContentCalendar(db.Model):
    __tablename__ = "content_calendar"

    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(
        db.Integer,
        db.ForeignKey("posts.id"),
        unique=True,
        nullable=False
    )
    platform = db.Column(db.String(50))
    scheduled_at = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(50), default="Scheduled")


# =====================================================
# APPROVAL MODEL
# =====================================================

class Approval(db.Model):
    __tablename__ = "approvals"

    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.id"), nullable=False)
    reviewer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    status = db.Column(db.String(50), default="Pending")
    feedback = db.Column(db.Text)
    reviewed_at = db.Column(db.DateTime)


# =====================================================
# POST HISTORY MODEL
# =====================================================

class PostHistory(db.Model):
    __tablename__ = "post_history"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.id"), nullable=True)

    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# =====================================================
# PASSWORD RESET TOKEN MODEL
# =====================================================

class PasswordResetToken(db.Model):
    __tablename__ = "password_reset_tokens"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    token_hash = db.Column(
        db.String(64),
        unique=True,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    expires_at = db.Column(
        db.DateTime,
        nullable=False
    )

    used_at = db.Column(
        db.DateTime,
        nullable=True
    )

    user = db.relationship("User")