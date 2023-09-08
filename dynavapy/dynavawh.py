from core import WebHandler
from core import web_application
import logging
import json
import os
import time


class DynavaWebHandler(WebHandler):

    def process_api_calls(self, url, method):

        if url == 'report/types':
            reply = []
            for report_name in web_application.report:
                rObj = web_application.reports[report_name]
                if rObj:
                    r = {"name": report_name, "parameters": rObj.get_parameters()}
                    reply.append(r)

            self.pack_json_reply(reply)

        elif url == 'report':
            if method == 'GET':
                l = os.listdir(web_application.output_path)
                reply = []
                for f in l:
                    if not f.startswith("."):
                        p = web_application.output_path + "/" + f
                        modtime = time.strftime('%Y-%m-%d', time.localtime(os.path.getmtime(p)))
                        r = {'name': f, 'modified': modtime}
                        reply.append(r)

                self.pack_json_reply(reply)
            elif method == 'POST':
                # create a new report
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                json.load(post_data)

        else:
            self.send_response(404)

    def pack_json_reply(self, d):
        js = json.dumps(d, indent=4)
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        self.wfile.write(bytes(js, 'utf-8'))

