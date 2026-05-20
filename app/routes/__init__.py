from flask import Blueprint

main = Blueprint('main', __name__)
auth = Blueprint('auth', __name__)

from . import main_routes
from . import auth_routes
from . import admin_routes
from . import message_routes
from . import profile_routes
from . import class_routes
from . import resource_routes
from . import homework_routes
