import os

import mysql.connector
import pprint
import logging
import json
from datetime import datetime
from dateutil.relativedelta import relativedelta

from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
import threading
from urllib.parse import urlparse
from urllib.parse import parse_qs


class DBFacade:
    def __init__(self, host, user, password, database, name):
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.name = name
        self.connection = None

    def connect(self):
        pass

    def select(self, sql):
        pass

    def close(self):
        pass


class MockDBFacade(DBFacade):
    def __init__(self, host, user, password, database, name):
        super().__init__(host, user, password, database, name)

    def select(self, sql):
        logging.debug("SQL: %s", sql)
        return [
            {"Col1": "Value1",
             "Col2": "Value2",
             "Col3": "Value3"},
            {"Col1": "Value4",
             "Col2": "Value5",
             "Col3": "Value6"},
            {"Col1": "Value7",
             "Col2": "Value8",
             "Col3": "Value9"},
            {"Col1": "Value10",
             "Col2": "Value11",
             "Col3": "Value12"},
        ]


class MySQLFacade(DBFacade):
    def __init__(self, host, user, password, database, name):
        super().__init__(host, user, password, database, name)

    def connect(self):
        self.connection = mysql.connector.connect(
            host=self.host,
            user=self.user,
            password=self.password,
            database=self.database
        )

    def select(self, sql):
        result = []

        cur = self.connection.cursor(dictionary=True)
        cur.execute(sql)

        for row in cur:
            result.append(row)

        cur.close()
        return result

    def close(self):
        self.connection.close()


class MySQLPoolFacade(DBFacade):
    def __init__(self, host, user, password, database, name):
        super().__init__(host, user, password, database, name)
        self.pool_size = 3

    def connect(self):

        self.connection = mysql.connector.pooling.MySQLConnectionPool(pool_name=self.name,
                                                                      pool_size=self.pool_size,
                                                                      pool_reset_session=True,
                                                                      host=self.host,
                                                                      database=self.database,
                                                                      user=self.user,
                                                                      password=self.password)
        conn = self.connection.get_connection()
        if conn.is_connected():
            db_info = conn.get_server_info()
            cursor = conn.cursor()
            cursor.execute("select database();")
            record = cursor.fetchone()
            logging.info("Connected to database: %s", record)
            cursor.close()
            conn.close()

    def select(self, sql):
        result = []
        cur = None
        conn = None

        try:
            conn = self.connection.get_connection()

            cur = conn.cursor(dictionary=True)
            cur.execute(sql)

            for row in cur:
                result.append(row)

            cur.close()
            return result
        except mysql.connector.Error as e:
            logging.warning("MySQL error: ", e)
        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

    def close(self):
        pass
        # self.connection.close()


class CalculationLayer:
    def __init__(self, name):
        self.name = name
        self.dbs = {}

    def setup(self, dbs, config):
        pass

    def generate_data(self, **kwargs):
        pass


class MockCalculation(CalculationLayer):
    def __init__(self, name):
        super().__init__(name)

    def setup(self, dbs, config):
        self.dbs[config['DBName']] = dbs[config['DBName']]

    def generate_data(self, **kwargs):
        return list(self.dbs.values())[0].select('select * from test')


class ReportLayer:
    def __init__(self, name):
        self.name = name
        self.calculations = []
        self.parameters = []
        self.private_data = {}
        self.price_lists = []

    def setup(self, calculations, config):
        a = config['CalculationNames'].split(",")
        for elem in a:
            self.calculations.append(calculations[elem])
        if 'ConfigFile' in config:
            f = open(config['ConfigFile'],"r",encoding="utf-8")
            c = json.load(f)
            self.private_data = c['PrivateData']
            self.price_lists = c['PriceLists']

    def get_parameters(self):
        return self.parameters

    def process(self, **kwargs):
        return None

    def find_price_list(self, period):
        current = None
        for p in self.price_lists:
            if not current:
                current = p
            else:
                if p['StartPeriod'] < period:
                    current = p

        return current

    def generate_months(self):
        arr = []
        d = datetime.today()
        for x in range(8):
            d = d - relativedelta(months=1)
            period = d.strftime("%Y%m")
            arr.append(period)

        return arr


class Application:
    def __init__(self):
        self.dbs = {}
        self.calculations = {}
        self.reports = {}
        self.report = None
        self.period = None
        self.output_path = None

    def setup(self, config):
        # setup logging
        dbg_level = getattr(logging, config['Application']['DebugLevel'].upper(), None)
        if not isinstance(dbg_level, int):
            raise ValueError('Invalid log level defined!')

        log_format = '%(asctime)s %(levelname)s: %(message)s'
        if config['Application']['Logfile'] != "":
            f_name = config['Application']['Logfile']
            logging.basicConfig(filename=f_name,format=log_format, level=dbg_level, encoding='utf-8')
        else:
            logging.basicConfig(format=log_format, level=dbg_level, encoding='utf-8')

        logging.info("========================================= System start=========================================")
        logging.info("Application class: %s", config['Application']['Class'])

        db_list = config['Databases']
        for db_conf in db_list:
            module = __import__(db_conf['Module'])
            db_class = getattr(module, db_conf['Class'])
            db = db_class(db_conf['Host'], db_conf['User'], db_conf['Password'], db_conf['Database'], db_conf['Name'])
            logging.info("Connecting to %s...", db.name)
            db.connect()
            logging.info("Connected")
            self.dbs[db.name] = db

        calculation_list = config['Calculations']
        for c in calculation_list:
            module = __import__(c['Module'])
            calculation_class = getattr(module, c['Class'])
            logging.info("Setting upp Calculation class: %s", c['Class'])
            calculation = calculation_class(c['Name'])
            calculation.setup(self.dbs, c)
            self.calculations[calculation.name] = calculation

        report_list = config['Reports']
        for r in report_list:
            module = __import__(r['Module'])
            report_class = getattr(module, r['Class'])
            logging.info("Setting upp Report class: %s", r['Class'])
            report = report_class(r['Name'])
            report.setup(self.calculations, r)
            self.reports[report.name] = report

        a = config['Application']
        self.output_path = a['OutputPath']
        if a.get('Report'):
            self.report = config['Application']['Report']

        if a.get('Period'):
            self.period = config['Application']['Period']

    def add_database(self, db):
        self.dbs[db.name] = db

    def add_calculation(self, calculation_layer):
        calculation_layer.setup(self.dbs)
        self.calculations[calculation_layer.name] = calculation_layer

    def get_reports(self):
        return self.reports.keys()

    def run(self):
        r = None
        print()
        if self.report:
            for report_name in self.report:
                r = self.reports[report_name]
                logging.info("Processing report: %s", r.name)
                if self.period:
                    params = {"period": self.period}
                    r.process(**params)
                else:
                    r.process()
        else:
            logging.warning("Could not find any report to process!")

    def close(self):
        for db in self.dbs.values():
            db.close()


class SimpleReportToConsole(ReportLayer):
    def __init__(self, name):
        super().__init__(name)
        self.calculation = None
        self.table = False
        self.width = 20

    def setup(self, calculations, config):
        super().setup(calculations, config)
        self.table = config['Table']
        if config.get('Width'):
            self.width = config.get('Width')

    def process(self, **kwargs):
        if self.table:
            l = self.calculations[0].generate_data()
            if len(l) == 0:
                print("No result")
            else:
                first = l[0].keys()
                header = ""
                for h in first:
                    header += ("{:<" + str(self.width) + "}").format(h)

                logging.info((len(first) * self.width) * "=")
                logging.info(header)
                logging.info((len(first) * self.width) * "=")
                for r in l:
                    row = ""
                    for h in first:
                        v = r[h]
                        if len(v) > self.width:
                            v = v[0:self.width]
                        row += ("{:<" + str(self.width) + "}").format(v)
                    logging.info(row)
                logging.info((len(first) * self.width) * "=")
        else:
            logging.info(pprint.pprint(self.calculation.generate_data()))

        return None


class SimpleReportToFile(ReportLayer):
    def __init__(self, name):
        super().__init__(name)
        self.calculation = None
        self.output_file = None
        self.field_separator = "\t"
        self.row_separator = "\r"

    def setup(self, calculations, config):
        super().setup()
        self.calculation = config['Calculation_name']
        self.output_file = config['Output_file']

    def process(self, **kwargs):
        data = self.calculations[0].generate_data()
        header = ""
        if len(data) > 0:
            h = ""
            for k, v in data[0]:
                if h != "":
                    h += self.field_separator
                h += k
            h += self.row_separator

            t = ""
            for r in data:
                s = ""
                for k, v in r.items():
                    if s != "":
                        s += self.field_separator
                    s += v
                t += s + self.row_separator

            f = open(self.output_file, "w")
            f.write(h)
            f.write(t)
            f.close()
        return self.output_file


class ConfigurationError(Exception):
    def __init__(self, err_no, message):
        self.err_no = err_no
        self.message = message
        super().__init__(self.message)


class WebHandler(BaseHTTPRequestHandler):
    def do_GET(self):

        url = self.path
        parsed_url = urlparse(url)
        path = parsed_url.path
        params = parse_qs(parsed_url.query)
        if path.startswith('/api/'):

            self.process_api_calls(path[5:], params, 'GET')
        else:
            if path == '/':
                f = 'index.html'
            else:
                f = path

            self.process_static_page(f, params)

        return

    def do_POST(self):

        url = self.path
        parsed_url = urlparse(url)
        path = parsed_url.path
        params = parse_qs(parsed_url.query)
        if path.startswith('/api/'):
            self.process_api_calls(path[5:], params, 'POST')
        else:
            self.send_response(501)

    def do_DELETE(self):

        url = self.path
        parsed_url = urlparse(url)
        path = parsed_url.path
        params = parse_qs(parsed_url.query)
        if path.startswith('/api/'):
            self.process_api_calls(path[5:], params, 'DELETE')
        else:
            self.send_response(501)

    def process_static_page(self, f, params):
        global web_root
        fp = web_root + "/" + f
        if os.path.exists(fp):
            self.send_response(200)
            if f.endswith('.html'):
                self.send_header("Content-type", "text/html")
            elif f.endswith('.js'):
                self.send_header("Content-type", "text/javascript")
            self.end_headers()
            with open(fp, 'rb') as fh:
                self.wfile.write(fh.read())
        else:
            self.send_response(404)

    def process_api_calls(self, url, params, method):
        logging.info("Api call: %s %s", method, url)


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    pass


web_root = None
web_application = None


class WebApplication(Application):
    def __init__(self):
        super().__init__()
        self.http_port = 8080
        self.http_host = "127.0.0.1"
        self.web_root = os.getcwd() + "/web"
        self.web_handler_class = WebHandler

    def setup(self, config):
        super().setup(config)
        global web_root
        global web_application

        web_application = self

        a = config['Application']
        if a.get('WebhandlerModule') and a.get('WebhandlerClass'):
            m = __import__(a['WebhandlerModule'])
            self.web_handler_class = getattr(m, a['WebhandlerClass'])
        if a.get('WebRoot'):
            self.web_root = os.getcwd() + "/" + a['WebRoot']

        web_root = self.web_root

    def run(self):
        # web_server = HTTPServer((self.http_host, self.http_port), WebHandler)
        # logging.info("Webserver started: http://%s:%s", self.http_host, str(self.http_port))

        # try:
        #    web_server.serve_forever()
        # except KeyboardInterrupt:
        #    pass

        # web_server.server_close()
        # logging.info("Webserver stopped.")

        web_server = ThreadedHTTPServer((self.http_host, self.http_port), self.web_handler_class)
        logging.info("Webserver started: http://%s:%s", self.http_host, str(self.http_port))
        try:
            web_server.serve_forever()
        except KeyboardInterrupt:
            pass


