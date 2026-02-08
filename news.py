from flask import Blueprint, render_template, request
from core.manifest import register_content

news_bp = Blueprint("news", __name__)


@news_bp.route("/news", methods=["GET", "POST"])
def news_portal():
    if request.method == "POST":
        file = request.files["file"]
        publisher = request.form["publisher"]

        result = register_content(file, publisher, "news")

        return render_template("result.html", result=result)

    return render_template("verify.html")
