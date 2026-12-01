import os
from flask import Flask, render_template, request, redirect, url_for
import mysql.connector
import os
import uuid
from werkzeug.utils import secure_filename


ADMIN_PIN = "123456"

app = Flask(__name__)

UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQLHOST"),
        port=int(os.getenv("MYSQLPORT", "3306")),
        user=os.getenv("MYSQLUSER"),
        password=os.getenv("MYSQLPASSWORD"),
        database=os.getenv("MYSQL_DATABASE")
    )


@app.route("/")
def home():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT * FROM items
            ORDER BY created_at DESC
        """)
        items = cursor.fetchall()

        cursor.execute(
            "SELECT DISTINCT college_name FROM items ORDER BY college_name"
        )
        colleges = [row["college_name"] for row in cursor.fetchall()]

        cursor.execute(
            "SELECT DISTINCT city FROM items ORDER BY city"
        )
        cities = [row["city"] for row in cursor.fetchall()]
    finally:
        cursor.close()
        connection.close()

    return render_template(
        "index.html",
        items=items,
        colleges=colleges,
        cities=cities
    )


@app.route("/report", methods=["GET", "POST"])
def report():
    if request.method == "POST":
        title = request.form["title"]
        description = request.form["description"]
        category = request.form["category"]
        item_type = request.form["item_type"]
        location = request.form["location"]
        contact = request.form["contact"]
        college_name = request.form["college_name"]
        city = request.form["city"]

        image_file = request.files.get("image")
        image_name = None

        if image_file and image_file.filename:
            if not allowed_file(image_file.filename):
                return render_template(
                    "report.html",
                    message="Please upload PNG, JPG, JPEG or WebP images only."
                )

            original_name = secure_filename(image_file.filename)
            extension = original_name.rsplit(".", 1)[1].lower()
            image_name = f"{uuid.uuid4().hex}.{extension}"

            image_file.save(
                os.path.join(app.config["UPLOAD_FOLDER"], image_name)
            )

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute("""
                INSERT INTO items
                (title, description, category, item_type,
                 location, contact, college_name, city, image)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                title, description, category, item_type,
                location, contact, college_name, city, image_name
            ))
            connection.commit()
        finally:
            cursor.close()
            connection.close()

        return redirect(url_for("home"))

    return render_template("report.html")


@app.route("/item/<int:item_id>")
def item_details(item_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM items WHERE id = %s",
            (item_id,)
        )
        item = cursor.fetchone()
    finally:
        cursor.close()
        connection.close()

    if item is None:
        return "Item not found", 404

    return render_template("item_details.html", item=item)


@app.route("/item/<int:item_id>/return", methods=["POST"])
def mark_returned(item_id):
    if request.form.get("admin_pin") != ADMIN_PIN:
        return "Incorrect admin PIN", 403

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "UPDATE items SET status = 'Returned' WHERE id = %s",
            (item_id,)
        )
        connection.commit()
    finally:
        cursor.close()
        connection.close()

    return redirect(url_for("item_details", item_id=item_id))


@app.route("/item/<int:item_id>/delete", methods=["POST"])
def delete_item(item_id):
    if request.form.get("admin_pin") != ADMIN_PIN:
        return "Incorrect admin PIN", 403

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT image FROM items WHERE id = %s",
            (item_id,)
        )
        item = cursor.fetchone()

        if item:
            cursor.execute(
                "DELETE FROM items WHERE id = %s",
                (item_id,)
            )
            connection.commit()
    finally:
        cursor.close()
        connection.close()

    if item and item["image"]:
        image_path = os.path.join(
            app.config["UPLOAD_FOLDER"],
            os.path.basename(item["image"])
        )
        if os.path.isfile(image_path):
            os.remove(image_path)

    return redirect(url_for("home"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
