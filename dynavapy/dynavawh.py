from core import WebHandler
from core import web_application
import logging
import json


class DynavaWebHandler(WebHandler):

    def process_api_calls(self, url):

        if url == 'reports':
            reply = []
            for report_name in web_application.report:
                r = {"name": report_name}
                reply.append(r)

            self.pack_json_reply(reply)

        else:
            self.send_response(404)

    def pack_json_reply(self, d):
        js = json.dumps(d, indent=4)
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        self.wfile.write(bytes(js, 'utf-8'))

