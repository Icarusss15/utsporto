import os
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from database import init_db, get_db
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort, g

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "CHANGE-THIS-SECRET-KEY")
app.config["UPLOAD_FOLDER"] = os.path.join("static", "uploads")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
init_db()

@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_id"):
            flash("Silakan login sebagai admin terlebih dahulu.", "warning")
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


import cloudinary
import cloudinary.uploader

cloudinary.config(
    cloud_name=os.environ.get("CLOUDINARY_CLOUD_NAME"),
    api_key=os.environ.get("CLOUDINARY_API_KEY"),
    api_secret=os.environ.get("CLOUDINARY_API_SECRET"),
    secure=True
)

def save_image():
    file = request.files.get("photo")

    if not file or file.filename == "":
        return None

    result = cloudinary.uploader.upload(
        file,
        folder="utsporto"
    )

    return result["secure_url"]

def site_data():
    db = get_db()
    profile = db.execute("SELECT * FROM profile WHERE id=1").fetchone()
    skills = db.execute("SELECT * FROM skills ORDER BY id DESC").fetchall()
    projects = db.execute("SELECT * FROM projects ORDER BY id DESC").fetchall()
    experiences = db.execute("SELECT * FROM experiences ORDER BY id DESC").fetchall()
    return profile, skills, projects, experiences

@app.route("/")
def home():
    profile, skills, projects, experiences = site_data()
    return render_template("index.html", profile=profile, skills=skills, projects=projects,
                           experiences=experiences, active="home")

@app.route("/profile")
def profile_page():
    profile, skills, projects, experiences = site_data()
    return render_template("profile.html", profile=profile, active="profile")

@app.route("/about")
def about_page():
    profile, skills, projects, experiences = site_data()
    return render_template("about.html", profile=profile, active="about")

@app.route("/skills")
def skills_page():
    profile, skills, projects, experiences = site_data()
    return render_template("skills.html", profile=profile, skills=skills, active="skills")

@app.route("/projects")
def projects_page():
    profile, skills, projects, experiences = site_data()
    return render_template("projects.html", profile=profile, projects=projects, active="projects")

@app.route("/projects/<int:project_id>")
def project_detail(project_id):
    db = get_db()
    project = db.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
    if not project:
        abort(404)
    profile = db.execute("SELECT * FROM profile WHERE id=1").fetchone()
    return render_template("project_detail.html", profile=profile, project=project, active="projects")

@app.route("/experience")
def experience_page():
    profile, skills, projects, experiences = site_data()
    return render_template("experience.html", profile=profile, experiences=experiences, active="experience")

@app.route("/contact")
def contact_page():
    profile, skills, projects, experiences = site_data()
    return render_template("contact.html", profile=profile, active="contact")

@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("admin_id"):
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        db = get_db()
        admin = db.execute("SELECT * FROM admins WHERE username=?", (username,)).fetchone()
        if admin and check_password_hash(admin["password_hash"], password):
            session.clear()
            session["admin_id"] = admin["id"]
            session["admin_username"] = admin["username"]
            flash("Berhasil login. Selamat datang!", "success")
            return redirect(request.args.get("next") or url_for("dashboard"))
        flash("Username atau password salah.", "danger")
    return render_template("login.html", active="login")

@app.route("/logout")
@admin_required
def logout():
    session.clear()
    flash("Kamu sudah logout.", "success")
    return redirect(url_for("home"))

@app.route("/admin")
@admin_required
def dashboard():
    db = get_db()
    counts = {
    "skills": db.execute("SELECT COUNT(*) AS total FROM skills").fetchone()["total"],
    "projects": db.execute("SELECT COUNT(*) AS total FROM projects").fetchone()["total"],
    "experiences": db.execute("SELECT COUNT(*) AS total FROM experiences").fetchone()["total"],
}
    return render_template("admin/dashboard.html", counts=counts, active="dashboard")

@app.route("/admin/profile", methods=["GET", "POST"])
@admin_required

def edit_profile():
    db = get_db()

    if request.method == "POST":
        old = db.execute(
            "SELECT * FROM profile WHERE id=1"
        ).fetchone()

        old_photo = old["photo"] if old else ""

        image = save_image() or old_photo

        values = [
            request.form.get(k, "").strip()
            for k in (
                "name", "headline", "location", "email",
                "phone", "instagram", "linkedin", "about", "bio"
            )
        ]

        db.execute("""
            UPDATE profile SET
                name=?, headline=?, location=?, email=?,
                phone=?, instagram=?, linkedin=?, about=?,
                bio=?, photo=?
            WHERE id=1
        """, (*values, image))

        db.commit()
        flash("Profil berhasil diperbarui.", "success")
        return redirect(url_for("edit_profile"))

    profile = db.execute(
        "SELECT * FROM profile WHERE id=1"
    ).fetchone()

    return render_template(
        "admin/profile.html",
        profile=profile,
        active="profile"
    )


@app.route("/admin/<kind>", methods=["GET", "POST"])
@admin_required
def manage_items(kind):
    config = {
        "skills": ("skills", ["name", "level"], "Skill"),
        "projects": ("projects", ["title", "category", "description", "url"], "Project"),
        "experiences": ("experiences", ["role", "organization", "period", "description"], "Experience")
    }

    if kind not in config:
        abort(404)

    table, fields, label = config[kind]
    db = get_db()

    if request.method == "POST":
        item_id = request.form.get("id", "").strip()
        values = [request.form.get(field, "").strip() for field in fields]
        image = save_image()

        if kind == "projects":
            if item_id:
                old = db.execute(
                    "SELECT image FROM projects WHERE id=?",
                    (int(item_id),)
                ).fetchone()

                image = image or (old["image"] if old else None)

                db.execute("""
                    UPDATE projects
                    SET title=?, category=?, description=?, url=?, image=?
                    WHERE id=?
                """, (*values, image, int(item_id)))

            else:
                db.execute("""
                    INSERT INTO projects
                    (title, category, description, url, image)
                    VALUES (?, ?, ?, ?, ?)
                """, (*values, image))

        else:
            if item_id:
                placeholders = ", ".join(f"{f}=?" for f in fields)

                db.execute(
                    f"UPDATE {table} SET {placeholders} WHERE id=?",
                    (*values, int(item_id))
                )

            else:
                cols = ", ".join(fields)
                marks = ", ".join("?" for _ in fields)

                db.execute(
                    f"INSERT INTO {table} ({cols}) VALUES ({marks})",
                    values
                )

        db.commit()

        flash(f"{label} berhasil disimpan.", "success")
        return redirect(url_for("manage_items", kind=kind))

    items = db.execute(
        f"SELECT * FROM {table} ORDER BY id DESC"
    ).fetchall()

    return render_template(
        "admin/items.html",
        items=items,
        kind=kind,
        fields=fields,
        label=label,
        active=kind
    )

@app.route("/admin/<kind>/delete/<int:item_id>", methods=["POST"])
@admin_required
def delete_item(kind, item_id):
    tables = {"skills": "skills", "projects": "projects", "experiences": "experiences"}
    if kind not in tables:
        abort(404)
    db = get_db()
    db.execute(f"DELETE FROM {tables[kind]} WHERE id=?", (item_id,))
    db.commit()
    flash("Data berhasil dihapus.", "success")
    return redirect(url_for("manage_items", kind=kind))

@app.errorhandler(404)
def not_found(_):
    return render_template("404.html"), 404

@app.cli.command("create-admin")
def create_admin():
    username = "fahri"
    password = "admin12345"

    db = get_db()
    password_hash = generate_password_hash(password)

    db.execute("""
        INSERT INTO admins (username, password_hash)
        VALUES (?, ?)
    """, (username, password_hash))

    db.commit()
    print("Admin berhasil dibuat.")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
