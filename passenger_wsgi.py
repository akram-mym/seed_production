# import os
# import sys


# sys.path.insert(0, os.path.dirname(__file__))


# def application(environ, start_response):
#     start_response('200 OK', [('Content-Type', 'text/plain')])
#     message = 'It works!\n'
#     version = 'Python %s\n' % sys.version.split()[0]
#     response = '\n'.join([message, version])
#     return [response.encode()]

import os
import sys
from dotenv import load_dotenv

project_home = "/home/sonaliag/seedbusiness/seedproduction"

sys.path.insert(0, project_home)

load_dotenv(os.path.join(project_home, ".env"))

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "seedproduction.settings"
)

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()