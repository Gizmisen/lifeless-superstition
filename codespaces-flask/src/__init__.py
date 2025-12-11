from flask import Blueprint

# Initialize the src blueprint
src_bp = Blueprint('src', __name__)

# Import routes or other modules here if needed
from .fetcher import *
from .utils import *