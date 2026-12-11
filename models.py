from datetime import datetime

from extensions import db


# =====================================================
# USER MODEL
# =====================================================

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(100),
        nullable=False
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    is_verified = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    # Registration OTP fields
    otp_hash = db.Column(
        db.String(255),
        nullable=True
    )

    otp_expires_at = db.Column(
        db.DateTime,
        nullable=True
    )

    otp_attempts = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    otp_last_sent_at = db.Column(
        db.DateTime,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    # Profile picture
    profile_image = db.Column(
        db.String(255),
        nullable=True
    )

    # Relationships
    brands = db.relationship(
        "Brand",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    posts = db.relationship(
        "Post",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    media_files = db.relationship(
        "Media",
        back_populates="user",
        cascade="all, delete-orphan"
    )


# =====================================================
# BRAND MODEL
# =====================================================

class Brand(db.Model):
    __tablename__ = "brands"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    brand_name = db.Column(
        db.String(120),
        nullable=False
    )

    description = db.Column(db.Text)

    logo = db.Column(
        db.String(255)
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    user = db.relationship(
        "User",
        back_populates="brands"
    )

    posts = db.relationship(
        "Post",
        back_populates="brand"
    )

    media_files = db.relationship(
        "Media",
        back_populates="brand"
    )


# =====================================================
# POST MODEL
# =====================================================

class Post(db.Model):
    __tablename__ = "posts"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    brand_id = db.Column(
        db.Integer,
        db.ForeignKey("brands.id"),
        nullable=False
    )

    title = db.Column(
        db.String(200),
        nullable=False
    )

    caption = db.Column(
        db.Text,
        nullable=False
    )

    hashtags = db.Column(db.Text)

    platform = db.Column(
        db.String(30),
        nullable=False
    )

    status = db.Column(
        db.String(30),
        default="draft"
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    user = db.relationship(
        "User",
        back_populates="posts"
    )

    brand = db.relationship(
        "Brand",
        back_populates="posts"
    )

    media = db.relationship(
        "Media",
        back_populates="post",
        lazy=True
    )

    calendar_entry = db.relationship(
        "ContentCalendar",
        back_populates="post",
        uselist=False,
        cascade="all, delete-orphan"
    )

    approvals = db.relationship(
        "Approval",
        back_populates="post",
        cascade="all, delete-orphan"
    )


# =====================================================
# MEDIA MODEL
# =====================================================

class Media(db.Model):
    __tablename__ = "media"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    brand_id = db.Column(
        db.Integer,
        db.ForeignKey("brands.id")
    )

    post_id = db.Column(
        db.Integer,
        db.ForeignKey("posts.id")
    )

    file_name = db.Column(
        db.String(255),
        nullable=False
    )

    file_path = db.Column(
        db.String(255),
        nullable=False
    )

    uploaded_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    user = db.relationship(
        "User",
        back_populates="media_files"
    )

    brand = db.relationship(
        "Brand",
        back_populates="media_files"
    )

    post = db.relationship(
        "Post",
        back_populates="media"
    )


# =====================================================
# CONTENT CALENDAR MODEL
# =====================================================

class ContentCalendar(db.Model):
    __tablename__ = "content_calendar"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    post_id = db.Column(
        db.Integer,
        db.ForeignKey("posts.id"),
        unique=True,
        nullable=False
    )

    platform = db.Column(
        db.String(30),
        nullable=False
    )

    scheduled_at = db.Column(
        db.DateTime,
        nullable=False
    )

    status = db.Column(
        db.String(30),
        default="scheduled"
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    post = db.relationship(
        "Post",
        back_populates="calendar_entry"
    )


# =====================================================
# APPROVAL MODEL
# =====================================================

class Approval(db.Model):
    __tablename__ = "approvals"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    post_id = db.Column(
        db.Integer,
        db.ForeignKey("posts.id"),
        nullable=False
    )

    reviewer_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id")
    )

    status = db.Column(
        db.String(30),
        default="pending"
    )

    feedback = db.Column(db.Text)

    reviewed_at = db.Column(
        db.DateTime
    )

    post = db.relationship(
        "Post",
        back_populates="approvals"
    )

    reviewer = db.relationship(
        "User"
    )


# =====================================================
# POST HISTORY MODEL
# =====================================================

class PostHistory(db.Model):
    __tablename__ = "post_history"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    post_id = db.Column(
        db.Integer,
        db.ForeignKey("posts.id"),
        nullable=True
    )

    action = db.Column(
        db.String(100),
        nullable=False
    )

    details = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    user = db.relationship("User")

    post = db.relationship("Post")


# =====================================================
# PASSWORD RESET TOKEN MODEL
# =====================================================

class PasswordResetToken(db.Model):
    __tablename__ = "password_reset_tokens"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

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