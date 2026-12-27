from flask import Blueprint

bp = Blueprint('mcp', __name__)

from app.mcp import routes  # noqa: E402, F401