from core import WebHandler
from core import web_application
from core import ConfigurationError
import logging
import json
import os
import time
import shutil
import traceback


class DynavaWebHandler(WebHandler):

    def process_api_calls(self, url, params, method):

        if url == 'report/types':
            reply = []
            logging.debug("Available reports: %s", list(web_application.reports.keys()))
            for report_name in list(web_application.reports.keys()):
                if report_name.capitalize() in ['To table'.capitalize(), 'To Console'.capitalize()]:
                    continue
                
                try:
                    rObj = web_application.reports[report_name]
                    if rObj:
                        r = {"name": report_name, "parameters": rObj.get_parameters()}
                        reply.append(r)
                except KeyError as e:
                    logging.error("Report not found: %s", report_name)
                    continue

            logging.debug("Available report types: %s", reply)
            self.pack_json_reply(reply)

        elif url == 'report/details':
            filename = params['name']
            filename = filename[0]
            p = web_application.output_path + "/" + filename
            if method == 'GET':
                with open(p, 'rb') as f:
                    self.send_response(200)
                    self.send_header("Content-Type", 'application/octet-stream')
                    self.send_header("Content-Disposition", 'attachment; filename="{}"'.format(filename))
                    fs = os.fstat(f.fileno())
                    self.send_header("Content-Length", str(fs.st_size))
                    self.end_headers()
                    shutil.copyfileobj(f, self.wfile)
            elif method == 'DELETE':
                os.remove(p)
                self.send_response(200)
                self.end_headers()

        elif url == 'report':
            if method == 'GET':
                l = os.listdir(web_application.output_path)
                l.sort()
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
                report_data = json.loads(post_data.decode('utf-8'))
                r_obj = web_application.reports[report_data['name']];
                if r_obj:
                    logging.info("Processing report: %s", r_obj.name)
                    params = report_data['parameters']

                    try:

                        res = None
                        if len(params) > 0:
                            res = r_obj.process(**params)
                        else:
                            res = r_obj.process()
                        if res:
                            self.pack_json_reply({'report_path': res})
                        else:
                            self.pack_json_reply({})
                    except ConfigurationError as e:
                        self.send_response(406)
                        self.send_header("Content-type", "application/json")
                        self.end_headers()
                        d = {"code": e.err_no, "message": e.message}
                        js = json.dumps(d, indent=4)
                        self.wfile.write(bytes(js, 'utf-8'))
                    except:
                        logging.exception("Unknown exception:")
                        self.send_response(406)
                        self.send_header("Content-type", "application/json")
                        self.end_headers()
                        d = {"code": -1, "message": "Unknown error"}
                        js = json.dumps(d, indent=4)
                        self.wfile.write(bytes(js, 'utf-8'))

                else:
                    self.send_response(404)

        else:
            self.send_response(404)

    def pack_json_reply(self, d):
        js = json.dumps(d, indent=4)
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        self.wfile.write(bytes(js, 'utf-8'))

