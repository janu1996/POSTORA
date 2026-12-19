import os
import uuid
import hashlib
import secrets
import smtplib

from datetime import datetime, timedelta
from email.message import EmailMessage
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, abort
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from werkzeug.utils import secure_filename
from sqlalchemy import func

from config import Config
from extensions import db

from models import (
    User, Brand, Post, Media,
    ContentCalendar, Approval, PostHistory,
    PasswordResetToken
)


app = Flask(__name__)
app.config.from_object(Config)

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

UPLOAD_FOLDER = os.path.join(
    app.root_path, "static", "uploads"
)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

ALLOWED_EXTENSIONS = {
    "png", "jpg", "jpeg", "webp", "gif"
}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

db.init_app(app)


# =====================================================
# COMMON HELPERS
# =====================================================

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login to continue.", "warning")
            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped


def current_user():
    user = db.session.get(
        User, session.get("user_id")
    )

    if not user:
        session.clear()
        abort(401)

    return user


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


def owned_brand(brand_id):
    return Brand.query.filter_by(
        id=brand_id,
        user_id=session["user_id"]
    ).first_or_404()


def owned_post(post_id):
    return Post.query.filter_by(
        id=post_id,
        user_id=session["user_id"]
    ).first_or_404()


def log_history(action, details="", post_id=None):
    entry = PostHistory(
        user_id=session["user_id"],
        post_id=post_id,
        action=action,
        details=details
    )

    db.session.add(entry)


def save_upload(file, prefix="media"):
    if not file or not file.filename:
        return None

    if not allowed_file(file.filename):
        raise ValueError("Unsupported file format.")

    original = secure_filename(file.filename)
    extension = original.rsplit(".", 1)[1].lower()

    filename = f"{prefix}_{uuid.uuid4().hex}.{extension}"

    file.save(
        os.path.join(
            app.config["UPLOAD_FOLDER"],
            filename
        )
    )

    return filename


def remove_upload(filename):
    if not filename:
        return

    path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    if os.path.isfile(path):
        os.remove(path)


# =====================================================
# EMAIL HELPERS
# =====================================================

def send_reset_email(recipient_email, reset_url):

    smtp_user = app.config.get("SMTP_USER")
    smtp_password = app.config.get("SMTP_PASSWORD")

    if not smtp_user or not smtp_password:
        raise RuntimeError(
            "SMTP credentials are not configured in .env"
        )

    message = EmailMessage()

    message["Subject"] = "POSTORA - Password Reset"
    message["From"] = (
        app.config.get("MAIL_FROM") or smtp_user
    )
    message["To"] = recipient_email

    message.set_content(
        f"""Hello,

We received a request to reset your POSTORA password.

Use the link below to create a new password:

{reset_url}

This link expires in 5 minutes and can only be used once.

If you did not request this reset, you can ignore this email.

POSTORA Team
"""
    )

    with smtplib.SMTP(
        app.config.get("SMTP_HOST", "smtp.gmail.com"),
        app.config.get("SMTP_PORT", 587),
        timeout=20
    ) as server:

        server.starttls()
        server.login(smtp_user, smtp_password)
        server.send_message(message)


def send_registration_otp_email(recipient_email, otp):

    smtp_user = app.config.get("SMTP_USER")
    smtp_password = app.config.get("SMTP_PASSWORD")

    if not smtp_user or not smtp_password:
        raise RuntimeError(
            "SMTP credentials are not configured in .env"
        )

    message = EmailMessage()

    message["Subject"] = "POSTORA - Email Verification OTP"
    message["From"] = (
        app.config.get("MAIL_FROM") or smtp_user
    )
    message["To"] = recipient_email

    message.set_content(
        f"""Hello,

Thank you for registering with POSTORA.

Your email verification OTP is:

{otp}

This OTP is valid for 5 minutes.

Do not share this OTP with anyone.

POSTORA Team
"""
    )

    with smtplib.SMTP(
        app.config.get("SMTP_HOST", "smtp.gmail.com"),
        app.config.get("SMTP_PORT", 587),
        timeout=20
    ) as server:

        server.starttls()
        server.login(smtp_user, smtp_password)
        server.send_message(message)


def generate_registration_otp(user):

    otp = f"{secrets.randbelow(1000000):06d}"

    user.otp_hash = hashlib.sha256(
        otp.encode("utf-8")
    ).hexdigest()

    user.otp_expires_at = (
        datetime.utcnow() + timedelta(minutes=5)
    )

    user.otp_attempts = 0
    user.otp_last_sent_at = datetime.utcnow()

    return otp


# =====================================================
# HOME
# =====================================================

@app.route("/")
def home():

    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    return render_template("index.html")


# =====================================================
# REGISTER
# =====================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get("password", "")

        confirm = request.form.get(
            "confirm_password", ""
        )

        if not all([name, email, password, confirm]):

            flash("Please fill all fields.", "danger")

        elif password != confirm:

            flash("Passwords do not match.", "danger")

        elif len(password) < 8:

            flash(
                "Password must contain at least 8 characters.",
                "danger"
            )

        elif User.query.filter_by(email=email).first():

            flash(
                "Email already registered.",
                "warning"
            )

        else:

            user = User(
                name=name,
                email=email,
                password_hash=generate_password_hash(password),
                is_verified=False
            )

            otp = generate_registration_otp(user)

            try:

                db.session.add(user)
                db.session.commit()

                session["pending_verification_user_id"] = user.id

                send_registration_otp_email(
                    user.email,
                    otp
                )

                flash(
                    "A 6-digit verification OTP has been sent to your email.",
                    "success"
                )

                return redirect(url_for("verify_otp"))

            except Exception:

                db.session.rollback()

                app.logger.exception(
                    "Registration or OTP email sending failed"
                )

                flash(
                    "Registration could not be completed. Please check your email configuration and try again.",
                    "danger"
                )

    return render_template("register.html")


# =====================================================
# VERIFY EMAIL OTP
# =====================================================

@app.route("/verify-otp", methods=["GET", "POST"])
def verify_otp():

    pending_user_id = session.get(
        "pending_verification_user_id"
    )

    if not pending_user_id:

        flash(
            "Please register first to verify your email.",
            "warning"
        )

        return redirect(url_for("register"))

    user = db.session.get(User, pending_user_id)

    if not user:

        session.pop(
            "pending_verification_user_id",
            None
        )

        flash(
            "User account not found. Please register again.",
            "danger"
        )

        return redirect(url_for("register"))

    if user.is_verified:

        session.pop(
            "pending_verification_user_id",
            None
        )

        flash(
            "Your email is already verified. Please login.",
            "success"
        )

        return redirect(url_for("login"))

    if request.method == "POST":

        entered_otp = request.form.get(
            "otp", ""
        ).strip()

        if (
            not entered_otp
            or len(entered_otp) != 6
            or not entered_otp.isdigit()
        ):

            flash(
                "Please enter a valid 6-digit OTP.",
                "danger"
            )

        elif not user.otp_hash or not user.otp_expires_at:

            flash(
                "No active OTP found. Please request a new OTP.",
                "warning"
            )

        elif datetime.utcnow() > user.otp_expires_at:

            flash(
                "OTP has expired. Please request a new OTP.",
                "warning"
            )

        elif user.otp_attempts >= 5:

            flash(
                "Maximum OTP attempts reached. Please request a new OTP.",
                "danger"
            )

        else:

            entered_hash = hashlib.sha256(
                entered_otp.encode("utf-8")
            ).hexdigest()

            user.otp_attempts += 1

            if not secrets.compare_digest(
                entered_hash,
                user.otp_hash
            ):

                db.session.commit()

                flash(
                    "Incorrect OTP. Please try again.",
                    "danger"
                )

            else:

                user.is_verified = True
                user.otp_hash = None
                user.otp_expires_at = None
                user.otp_attempts = 0
                user.otp_last_sent_at = None

                db.session.commit()

                session.pop(
                    "pending_verification_user_id",
                    None
                )

                flash(
                    "Email verified successfully. You can now login.",
                    "success"
                )

                return redirect(url_for("login"))

    return render_template(
    "verify_otp.html",
    otp_expires_at=(
        user.otp_expires_at.strftime("%Y-%m-%dT%H:%M:%SZ")
        if user.otp_expires_at else None
    )
)


# =====================================================
# RESEND OTP
# =====================================================

@app.route("/resend-otp", methods=["POST"])
def resend_otp():

    pending_user_id = session.get(
        "pending_verification_user_id"
    )

    if not pending_user_id:

        flash(
            "Please register first.",
            "warning"
        )

        return redirect(url_for("register"))

    user = db.session.get(User, pending_user_id)

    if not user or user.is_verified:

        session.pop(
            "pending_verification_user_id",
            None
        )

        flash(
            "No pending email verification found.",
            "warning"
        )

        return redirect(url_for("login"))

    now = datetime.utcnow()

    if user.otp_last_sent_at:

        elapsed = (
            now - user.otp_last_sent_at
        ).total_seconds()

        if elapsed < 60:

            remaining = int(60 - elapsed)

            flash(
                f"Please wait {remaining} seconds before requesting another OTP.",
                "warning"
            )

            return redirect(url_for("verify_otp"))

    try:

        otp = generate_registration_otp(user)

        db.session.commit()

        send_registration_otp_email(
            user.email,
            otp
        )

        flash(
            "A new OTP has been sent to your email.",
            "success"
        )

    except Exception:

        db.session.rollback()

        app.logger.exception(
            "Resending registration OTP failed"
        )

        flash(
            "Could not send OTP. Please try again later.",
            "danger"
        )

    return redirect(url_for("verify_otp"))


# =====================================================
# LOGIN
# =====================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get("password", "")

        user = User.query.filter_by(
            email=email
        ).first()

        if user and check_password_hash(
            user.password_hash, password
        ):

            if not user.is_verified:

                session["pending_verification_user_id"] = user.id

                flash(
                    "Please verify your email before logging in.",
                    "warning"
                )

                return redirect(url_for("verify_otp"))

            session.clear()

            session["user_id"] = user.id
            session["user_name"] = user.name

            flash("Welcome back!", "success")

            return redirect(url_for("dashboard"))

        flash(
            "Invalid email or password.",
            "danger"
        )

    return render_template("login.html")


# =====================================================
# LOGOUT
# =====================================================

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    session.clear()

    flash(
        "Logged out successfully.",
        "success"
    )

    return redirect(url_for("home"))


# =====================================================
# DASHBOARD
# =====================================================

@app.route("/dashboard")
@login_required
def dashboard():

    user = current_user()

    brands_count = Brand.query.filter_by(
        user_id=user.id
    ).count()

    posts_count = Post.query.filter_by(
        user_id=user.id
    ).count()

    draft_count = Post.query.filter_by(
        user_id=user.id,
        status="draft"
    ).count()

    published_count = Post.query.filter_by(
        user_id=user.id,
        status="published"
    ).count()

    scheduled_count = Post.query.filter_by(
        user_id=user.id,
        status="scheduled"
    ).count()

    recent_posts = (
        Post.query.filter_by(user_id=user.id)
        .order_by(Post.created_at.desc())
        .limit(6)
        .all()
    )

    return render_template(
        "dashboard.html",
        user=user,
        brands_count=brands_count,
        posts_count=posts_count,
        draft_count=draft_count,
        published_count=published_count,
        scheduled_count=scheduled_count,
        recent_posts=recent_posts
    )


# =====================================================
# BRAND MANAGEMENT
# =====================================================

@app.route("/brands")
@login_required
def brands():

    items = Brand.query.filter_by(
        user_id=session["user_id"]
    ).order_by(
        Brand.id.desc()
    ).all()

    return render_template(
        "brands.html",
        brands=items
    )


@app.route("/brands/add", methods=["GET", "POST"])
@login_required
def add_brand():

    if request.method == "POST":

        name = request.form.get(
            "brand_name", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        logo_file = request.files.get("logo")

        if not name:

            flash(
                "Brand name is required.",
                "danger"
            )

            return render_template("add_brand.html")

        try:

            logo = save_upload(
                logo_file, "brand"
            )

            brand = Brand(
                user_id=session["user_id"],
                brand_name=name,
                description=description,
                logo=logo
            )

            db.session.add(brand)
            db.session.commit()

            flash(
                "Brand created successfully.",
                "success"
            )

            return redirect(url_for("brands"))

        except ValueError as error:

            flash(str(error), "danger")

        except Exception:

            db.session.rollback()

            app.logger.exception(
                "Brand creation failed"
            )

            flash(
                "Could not create brand.",
                "danger"
            )

    return render_template("add_brand.html")


@app.route("/brands/<int:brand_id>/edit", methods=["GET", "POST"])
@login_required
def edit_brand(brand_id):

    brand = owned_brand(brand_id)

    if request.method == "POST":

        name = request.form.get(
            "brand_name", ""
        ).strip()

        if not name:

            flash(
                "Brand name is required.",
                "danger"
            )

            return render_template(
                "add_brand.html",
                brand=brand
            )

        brand.brand_name = name

        brand.description = request.form.get(
            "description", ""
        ).strip()

        file = request.files.get("logo")

        if file and file.filename:

            try:

                new_logo = save_upload(
                    file, "brand"
                )

                remove_upload(brand.logo)
                brand.logo = new_logo

            except ValueError as error:

                flash(str(error), "danger")

                return render_template(
                    "add_brand.html",
                    brand=brand
                )

        db.session.commit()

        flash(
            "Brand updated successfully.",
            "success"
        )

        return redirect(url_for("brands"))

    return render_template(
        "add_brand.html",
        brand=brand
    )


@app.route("/brands/<int:brand_id>/delete", methods=["POST"])
@login_required
def delete_brand(brand_id):

    brand = owned_brand(brand_id)

    if brand.posts:

        flash(
            "This brand has posts. Delete or reassign those posts first.",
            "warning"
        )

        return redirect(url_for("brands"))

    remove_upload(brand.logo)

    db.session.delete(brand)
    db.session.commit()

    flash(
        "Brand deleted successfully.",
        "success"
    )

    return redirect(url_for("brands"))


# =====================================================
# CONTENT STUDIO
# =====================================================

@app.route("/content")
@login_required
def content():

    user_id = session["user_id"]

    posts = Post.query.filter_by(
        user_id=user_id
    ).order_by(
        Post.updated_at.desc()
    ).all()

    reviewers = User.query.filter(
        User.id != user_id,
        User.is_verified.is_(True)
    ).order_by(
        User.name.asc()
    ).all()

    return render_template(
        "content.html",
        posts=posts,
        reviewers=reviewers
    )
# =====================================================
# CREATE POST
# =====================================================

@app.route("/content/create", methods=["GET", "POST"])
@login_required
def create_post():

    user_id = session["user_id"]

    brands = Brand.query.filter_by(
        user_id=user_id
    ).order_by(
        Brand.brand_name
    ).all()

    if not brands:

        flash(
            "Create a brand before creating posts.",
            "warning"
        )

        return redirect(url_for("add_brand"))

    if request.method == "POST":

        title = request.form.get(
            "title", ""
        ).strip()

        caption = request.form.get(
            "caption", ""
        ).strip()

        hashtags = request.form.get(
            "hashtags", ""
        ).strip()

        platform = request.form.get(
            "platform", ""
        ).strip().lower()

        brand_id = request.form.get(
            "brand_id", type=int
        )

        status = request.form.get(
            "status", "draft"
        ).strip().lower()

        brand = Brand.query.filter_by(
            id=brand_id,
            user_id=user_id
        ).first()

        if not title or not caption or not brand:

            flash(
                "Complete all required fields and select a valid brand.",
                "danger"
            )

        elif platform not in {
            "instagram",
            "facebook",
            "linkedin"
        }:

            flash(
                "Select a valid social platform.",
                "danger"
            )

        elif status not in {
            "draft",
            "pending",
            "published"
        }:

            flash(
                "Invalid post status.",
                "danger"
            )

        else:

            try:

                post = Post(
                    user_id=user_id,
                    brand_id=brand.id,
                    title=title,
                    caption=caption,
                    hashtags=hashtags,
                    platform=platform,
                    status=status
                )

                db.session.add(post)
                db.session.flush()

                upload = request.files.get("media_file")

                if upload and upload.filename:

                    filename = save_upload(
                        upload,
                        "post"
                    )

                    media = Media(
                        user_id=user_id,
                        brand_id=brand.id,
                        post_id=post.id,
                        file_name=secure_filename(
                            upload.filename
                        ),
                        file_path=filename
                    )

                    db.session.add(media)

                if status == "pending":

                    approval = Approval(
                        post_id=post.id,
                        status="pending"
                    )

                    db.session.add(approval)

                    log_history(
                        "Submitted for approval",
                        post.title,
                        post.id
                    )

                else:

                    log_history(
                        "Post created",
                        post.title,
                        post.id
                    )

                db.session.commit()

                if status == "pending":

                    flash(
                        "Post created and submitted for approval successfully.",
                        "success"
                    )

                    return redirect(
                        url_for("approvals")
                    )

                elif status == "published":

                    flash(
                        "Post created successfully.",
                        "success"
                    )

                else:

                    flash(
                        "Post saved as draft successfully.",
                        "success"
                    )

                return redirect(
                    url_for("content")
                )

            except ValueError as error:

                db.session.rollback()

                flash(
                    str(error),
                    "danger"
                )

            except Exception:

                db.session.rollback()

                app.logger.exception(
                    "Post creation failed"
                )

                flash(
                    "Could not create post. Please try again.",
                    "danger"
                )

    return render_template(
        "create_post.html",
        brands=brands,
        post=None
    )


# =====================================================
# EDIT POST
# =====================================================

@app.route("/content/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
def edit_post(post_id):

    post = owned_post(post_id)

    brands = Brand.query.filter_by(
        user_id=session["user_id"]
    ).all()

    if request.method == "POST":

        brand_id = request.form.get(
            "brand_id", type=int
        )

        brand = Brand.query.filter_by(
            id=brand_id,
            user_id=session["user_id"]
        ).first()

        title = request.form.get(
            "title", ""
        ).strip()

        caption = request.form.get(
            "caption", ""
        ).strip()

        platform = request.form.get(
            "platform", ""
        ).strip().lower()

        status = request.form.get(
            "status", "draft"
        )

        if not title or not caption or not brand:

            flash(
                "Please complete all required fields.",
                "danger"
            )

        elif platform not in {
            "instagram",
            "facebook",
            "linkedin"
        }:

            flash(
                "Invalid platform.",
                "danger"
            )

        elif status not in {
            "draft",
            "pending",
            "published",
            "scheduled",
            "rejected"
        }:

            flash(
                "Invalid status.",
                "danger"
            )

        else:

            post.title = title
            post.caption = caption

            post.hashtags = request.form.get(
                "hashtags", ""
            ).strip()

            post.platform = platform
            post.status = status
            post.brand_id = brand.id

            log_history(
                "Post updated",
                title,
                post.id
            )

            db.session.commit()

            flash(
                "Post updated successfully.",
                "success"
            )

            return redirect(
                url_for("content")
            )

    return render_template(
        "edit_post.html",
        post=post,
        brands=brands
    )


# =====================================================
# DELETE POST
# =====================================================

@app.route("/content/<int:post_id>/delete", methods=["POST"])
@login_required
def delete_post(post_id):

    post = owned_post(post_id)

    log_history(
        "Post deleted",
        post.title,
        None
    )

    db.session.delete(post)
    db.session.commit()

    flash(
        "Post deleted successfully. Media files are preserved in your Media Library.",
        "success"
    )

    return redirect(
        url_for("content")
    )


# =====================================================
# MEDIA LIBRARY
# =====================================================

@app.route("/media", methods=["GET", "POST"])
@login_required
def media_library():

    user_id = session["user_id"]

    if request.method == "POST":

        file = request.files.get("media_file")

        brand_id = request.form.get(
            "brand_id", type=int
        )

        if not file or not file.filename:

            flash(
                "Choose a file to upload.",
                "danger"
            )

        else:

            brand = None

            if brand_id:

                brand = Brand.query.filter_by(
                    id=brand_id,
                    user_id=user_id
                ).first()

            if brand_id and not brand:

                flash(
                    "Invalid brand selection.",
                    "danger"
                )

                return redirect(
                    url_for("media_library")
                )

            try:

                filename = save_upload(file)

                item = Media(
                    user_id=user_id,
                    brand_id=brand.id if brand else None,
                    file_name=secure_filename(file.filename),
                    file_path=filename
                )

                db.session.add(item)
                db.session.commit()

                flash(
                    "Media uploaded successfully.",
                    "success"
                )

                return redirect(
                    url_for("media_library")
                )

            except ValueError as error:

                flash(
                    str(error),
                    "danger"
                )

    media_items = Media.query.filter_by(
        user_id=user_id
    ).order_by(
        Media.uploaded_at.desc()
    ).all()

    brands_list = Brand.query.filter_by(
        user_id=user_id
    ).all()

    return render_template(
        "media.html",
        media_items=media_items,
        brands=brands_list
    )


# =====================================================
# DELETE MEDIA
# =====================================================

@app.route("/media/<int:media_id>/delete", methods=["POST"])
@login_required
def delete_media(media_id):

    item = Media.query.filter_by(
        id=media_id,
        user_id=session["user_id"]
    ).first_or_404()

    remove_upload(item.file_path)

    db.session.delete(item)
    db.session.commit()

    flash(
        "Media deleted successfully.",
        "success"
    )

    return redirect(
        url_for("media_library")
    )


# =====================================================
# CONTENT CALENDAR
# =====================================================

@app.route("/calendar", methods=["GET", "POST"])
@login_required
def calendar():

    user_id = session["user_id"]

    if request.method == "POST":

        post_id = request.form.get(
            "post_id", type=int
        )

        scheduled_value = request.form.get(
            "scheduled_at", ""
        )

        post = Post.query.filter_by(
            id=post_id,
            user_id=user_id
        ).first()

        if not post or not scheduled_value:

            flash(
                "Select a valid post and schedule date.",
                "danger"
            )

            return redirect(
                url_for("calendar")
            )

        try:

            scheduled_at = datetime.fromisoformat(
                scheduled_value
            )

            if scheduled_at <= datetime.now():

                flash(
                    "Choose a future date and time.",
                    "warning"
                )

                return redirect(
                    url_for("calendar")
                )

            entry = ContentCalendar.query.filter_by(
                post_id=post.id
            ).first()

            if entry:

                entry.scheduled_at = scheduled_at
                entry.platform = post.platform
                entry.status = "scheduled"

            else:

                entry = ContentCalendar(
                    post_id=post.id,
                    platform=post.platform,
                    scheduled_at=scheduled_at,
                    status="scheduled"
                )

                db.session.add(entry)

            post.status = "scheduled"

            log_history(
                "Post scheduled",
                scheduled_at.strftime(
                    "%d %b %Y %I:%M %p"
                ),
                post.id
            )

            db.session.commit()

            flash(
                "Post scheduled successfully.",
                "success"
            )

            return redirect(
                url_for("calendar")
            )

        except ValueError:

            flash(
                "Invalid date format.",
                "danger"
            )

    entries = (
        ContentCalendar.query.join(Post)
        .filter(Post.user_id == user_id)
        .order_by(
            ContentCalendar.scheduled_at.asc()
        )
        .all()
    )

    available_posts = Post.query.filter(
        Post.user_id == user_id,
        Post.status.in_([
            "draft",
            "pending",
            "scheduled"
        ])
    ).order_by(
        Post.title
    ).all()

    return render_template(
        "calendar.html",
        entries=entries,
        available_posts=available_posts
    )


# =====================================================
# DELETE SCHEDULE
# =====================================================

@app.route("/calendar/<int:entry_id>/delete", methods=["POST"])
@login_required
def delete_schedule(entry_id):

    entry = (
        ContentCalendar.query.join(Post)
        .filter(
            ContentCalendar.id == entry_id,
            Post.user_id == session["user_id"]
        )
        .first_or_404()
    )

    entry.post.status = "draft"

    db.session.delete(entry)
    db.session.commit()

    flash(
        "Schedule removed.",
        "success"
    )

    return redirect(
        url_for("calendar")
    )


# =====================================================
# APPROVALS
# =====================================================

@app.route("/approvals")
@login_required
def approvals():

    user_id = session["user_id"]

    items = (
        Approval.query.join(Post)
        .filter(
            (Post.user_id == user_id) |
            (Approval.reviewer_id == user_id)
        )
        .order_by(
            Approval.id.desc()
        )
        .all()
    )

    post_ids = [item.post_id for item in items]

    review_history = []

    if post_ids:
        review_history = (
            PostHistory.query
            .filter(
                PostHistory.post_id.in_(post_ids),
                PostHistory.action.in_([
                    "Post approved",
                    "Post rejected"
                ])
            )
            .order_by(
                PostHistory.created_at.desc()
            )
            .all()
        )

    return render_template(
        "approvals.html",
        approvals=items,
        review_history=review_history,
        current_user_id=user_id
    )


# =====================================================
# SUBMIT FOR APPROVAL
# =====================================================

@app.route(
    "/approvals/submit/<int:post_id>",
    methods=["POST"]
)
@login_required
def submit_approval(post_id):

    post = owned_post(post_id)

    reviewer_id = request.form.get(
        "reviewer_id",
        type=int
    )

    # Reviewer must be selected
    if not reviewer_id:

        flash(
            "Please select a reviewer.",
            "warning"
        )

        return redirect(url_for("content"))

    # Owner cannot review their own post
    if reviewer_id == session["user_id"]:

        flash(
            "You cannot assign yourself as reviewer.",
            "danger"
        )

        return redirect(url_for("content"))

    # Check whether reviewer exists and is verified
    reviewer = User.query.filter_by(
        id=reviewer_id,
        is_verified=True
    ).first()

    if not reviewer:

        flash(
            "Selected reviewer is not available.",
            "danger"
        )

        return redirect(url_for("content"))

    approval = Approval.query.filter_by(
        post_id=post.id
    ).first()

    if approval:

        # Re-submit existing approval
        approval.reviewer_id = reviewer.id
        approval.status = "pending"

        # Do not clear old feedback or reviewed_at.
        # Previous review details remain available in history.

    else:

        approval = Approval(
            post_id=post.id,
            reviewer_id=reviewer.id,
            status="pending"
        )

        db.session.add(approval)

    post.status = "pending"

    if post.calendar_entry:
        db.session.delete(post.calendar_entry)

    log_history(
        "Submitted for approval",
        f"Assigned reviewer: {reviewer.name}",
        post.id
    )

    db.session.commit()

    flash(
        "Post submitted to reviewer successfully.",
        "success"
    )

    return redirect(url_for("approvals"))


# =====================================================
# REVIEW APPROVAL
# =====================================================

@app.route(
    "/approvals/<int:approval_id>/review",
    methods=["POST"]
)
@login_required
def review_approval(approval_id):

    # Only the assigned reviewer can review
    approval = (
        Approval.query
        .filter(
            Approval.id == approval_id,
            Approval.reviewer_id == session["user_id"],
            Approval.status == "pending"
        )
        .first_or_404()
    )

    action = request.form.get("action")

    feedback = request.form.get(
        "feedback",
        ""
    ).strip()

    if action not in {"approved", "rejected"}:

        flash(
            "Invalid approval action.",
            "danger"
        )

        return redirect(url_for("approvals"))

    approval.status = action
    approval.feedback = feedback
    approval.reviewed_at = datetime.utcnow()

    approval.post.status = action

    if approval.post.calendar_entry:
        db.session.delete(
            approval.post.calendar_entry
        )

    log_history(
        f"Post {action}",
        feedback or approval.post.title,
        approval.post.id
    )

    db.session.commit()

    flash(
        f"Post {action} successfully.",
        "success"
    )

    return redirect(url_for("approvals"))
# =====================================================
# HISTORY
# =====================================================

@app.route("/history")
@login_required
def history():

    entries = PostHistory.query.filter_by(
        user_id=session["user_id"]
    ).order_by(
        PostHistory.created_at.desc()
    ).all()

    return render_template(
        "history.html",
        history=entries
    )


# =====================================================
# ANALYTICS
# =====================================================

@app.route("/analytics")
@login_required
def analytics():

    user_id = session["user_id"]

    total_posts = Post.query.filter_by(
        user_id=user_id
    ).count()

    statuses = (
        db.session.query(
            Post.status,
            func.count(Post.id)
        )
        .filter(Post.user_id == user_id)
        .group_by(Post.status)
        .all()
    )

    platforms = (
        db.session.query(
            Post.platform,
            func.count(Post.id)
        )
        .filter(Post.user_id == user_id)
        .group_by(Post.platform)
        .all()
    )

    brands_count = Brand.query.filter_by(
        user_id=user_id
    ).count()

    media_count = Media.query.filter_by(
        user_id=user_id
    ).count()

    status_data = [
        {
            "label": label.title(),
            "count": count
        }
        for label, count in statuses
    ]

    platform_data = [
        {
            "label": label.title(),
            "count": count
        }
        for label, count in platforms
    ]

    return render_template(
        "analytics.html",
        total_posts=total_posts,
        brands_count=brands_count,
        media_count=media_count,
        status_data=status_data,
        platform_data=platform_data
    )


# =====================================================
# PROFILE & SETTINGS
# =====================================================

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():

    user = current_user()

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()

        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        profile_file = request.files.get("profile_image")
        remove_photo = request.form.get("remove_profile_image") == "yes"

        new_image_filename = None

        if not name or not email:
            flash("Name and email are required.", "danger")

        elif (
            email != user.email
            and User.query.filter_by(email=email).first()
        ):
            flash("That email is already in use.", "danger")

        elif new_password and not check_password_hash(
            user.password_hash, current_password
        ):
            flash("Current password is incorrect.", "danger")

        elif new_password and len(new_password) < 8:
            flash("New password must contain at least 8 characters.", "danger")

        elif new_password and new_password != confirm_password:
            flash("New passwords do not match.", "danger")

        else:

            try:

                if profile_file and profile_file.filename:

                    if not allowed_file(profile_file.filename):
                        raise ValueError(
                            "Only PNG, JPG, JPEG, WEBP and GIF images are allowed."
                        )

                    new_image_filename = save_upload(
                        profile_file,
                        "profile"
                    )

                old_image = user.profile_image

                user.name = name
                user.email = email

                if new_password:
                    user.password_hash = generate_password_hash(
                        new_password
                    )

                if new_image_filename:
                    user.profile_image = new_image_filename

                elif remove_photo:
                    user.profile_image = None

                session["user_name"] = name

                db.session.commit()

                if (new_image_filename or remove_photo) and old_image:
                    remove_upload(old_image)

                flash(
                    "Profile updated successfully.",
                    "success"
                )

                return redirect(url_for("profile"))

            except ValueError as error:

                if new_image_filename:
                    remove_upload(new_image_filename)

                flash(str(error), "danger")

            except Exception:

                db.session.rollback()

                if new_image_filename:
                    remove_upload(new_image_filename)

                app.logger.exception("Profile update failed")

                flash(
                    "Unable to update profile. Please try again.",
                    "danger"
                )

    return render_template(
        "profile.html",
        user=user
    )


# =====================================================
# DATABASE HEALTH
# =====================================================

@app.route("/health/db")
def database_check():

    try:

        db.session.execute(
            db.text("SELECT 1")
        )

        return (
            "POSTORA Database Connected Successfully!"
        )

    except Exception:

        app.logger.exception(
            "Database connection failed"
        )

        return "Database connection failed.", 500


# =====================================================
# FORGOT PASSWORD
# =====================================================

@app.route(
    "/forgot-password",
    methods=["GET", "POST"]
)
def forgot_password():

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        user = User.query.filter_by(
            email=email
        ).first()

        generic_message = (
            "If an account exists for that email, "
            "a password reset link will be sent."
        )

        if user:

            now = datetime.utcnow()

            previous_tokens = (
                PasswordResetToken.query.filter_by(
                    user_id=user.id,
                    used_at=None
                ).all()
            )

            for old_token in previous_tokens:
                old_token.used_at = now

            raw_token = secrets.token_urlsafe(32)

            token_hash = hashlib.sha256(
                raw_token.encode("utf-8")
            ).hexdigest()

            reset_record = PasswordResetToken(
                user_id=user.id,
                token_hash=token_hash,
                expires_at=now + timedelta(
                    seconds=app.config.get(
                        "RESET_TTL_SECONDS",
                        300
                    )
                )
            )

            db.session.add(reset_record)
            db.session.commit()

            reset_url = url_for(
                "reset_password",
                token=raw_token,
                _external=True
            )

            try:

                send_reset_email(
                    user.email,
                    reset_url
                )

            except Exception:

                app.logger.exception(
                    "Password reset email could not be sent"
                )

                reset_record.used_at = datetime.utcnow()

                db.session.commit()

        flash(
            generic_message,
            "info"
        )

        return redirect(
            url_for("login")
        )

    return render_template(
        "forgot_password.html"
    )


# =====================================================
# RESET PASSWORD
# =====================================================

@app.route(
    "/reset-password/<token>",
    methods=["GET", "POST"]
)
def reset_password(token):

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    reset_record = (
        PasswordResetToken.query.filter_by(
            token_hash=token_hash
        ).first()
    )

    now = datetime.utcnow()

    if (
        reset_record is None
        or reset_record.used_at is not None
        or reset_record.expires_at <= now
    ):

        flash(
            "This password reset link is invalid or has expired.",
            "danger"
        )

        return redirect(
            url_for("forgot_password")
        )

    if request.method == "POST":

        password = request.form.get(
            "password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if not password or not confirm_password:

            flash(
                "Please fill in both password fields.",
                "danger"
            )

        elif len(password) < 8:

            flash(
                "Password must contain at least 8 characters.",
                "danger"
            )

        elif password != confirm_password:

            flash(
                "Passwords do not match. Please try again.",
                "danger"
            )

        else:

            user = db.session.get(
                User,
                reset_record.user_id
            )

            if user is None:

                flash(
                    "Invalid password reset request.",
                    "danger"
                )

                return redirect(
                    url_for("forgot_password")
                )

            user.password_hash = generate_password_hash(
                password
            )

            reset_record.used_at = datetime.utcnow()

            other_tokens = PasswordResetToken.query.filter(
                PasswordResetToken.user_id == user.id,
                PasswordResetToken.id != reset_record.id,
                PasswordResetToken.used_at.is_(None)
            ).all()

            for item in other_tokens:
                item.used_at = datetime.utcnow()

            db.session.commit()

            flash(
                "Password reset successfully. Please login with your new password.",
                "success"
            )

            return redirect(
                url_for("login")
            )

    return render_template(
        "reset_password.html",
        token=token
    )


# =====================================================
# RUN APPLICATION
# =====================================================

if __name__ == "__main__":

    app.run(debug=True)