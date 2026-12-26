import uuid 
from flask import request, g    #pyright: ignore 

def attach_request_id(app):
    """
    Before-request hook: generates a UUID request-id for tracing.
    Access it via flask.g.request_id in any view function.
    """
    @app.before_request 
    def _set_request_id():
        g.request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))

    @app.after_request
    def _add_request_id_header(response):
        response.headers["X-Request-ID"] = getattr(g, "request_id", "")
        return response
    
    