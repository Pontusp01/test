import os

import mysql.connector
import pyodbc
import pprint
import logging
from logging.handlers import TimedRotatingFileHandler
import json
from datetime import datetime
from dateutil.relativedelta import relativedelta

from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
import threading
from urllib.parse import urlparse
from urllib.parse import parse_qs

from enum import Enum


class PadConfLetter(Enum):
    FROM_BEGIN = 0
    FROM_END = 1


class CallPriceCalcType(Enum):
    MANUAL = 0
    FIXED = 1
    START = 2
    MIN = 3
    MAX = 4
    TIME = 5
    DIFF_TARIFF = 6
    PRESYSTEM = 7


class DBFacade:
    def __init__(self, host, user, password, database, name, extra):
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.name = name
        self.driver = None
        self.connection = None
        self.extra = extra

    def connect(self):
        pass

    def select(self, sql):
        pass

    def close(self):
        pass


class MockDBFacade(DBFacade):
    def __init__(self, host, user, password, database, name, extra):
        super().__init__(host, user, password, database, name, extra)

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
    def __init__(self, host, user, password, database, name, extra):
        super().__init__(host, user, password, database, name, extra)

    def connect(self):
        self.connection = mysql.connector.connect(
            host=self.host,
            user=self.user,
            password=self.password,
            database=self.database
            # user='mark',
            # password='L@73x6_4M@rk',
            # database='test',
            # host='localhost',
            # port=3306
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


class MSSQLFacade(DBFacade):
    def __init__(self, host, user, password, database, name, extra):
        super().__init__(host, user, password, database, name, extra)
        self.cursor = None
        self.driver = "{SQL Server}"

    def connect(self):
        # host = self.host,
        # user = self.user,
        # password = self.password,
        # database = self.database,
        # driver = self.server  # "{SQL Server}"

        connstr = 'DRIVER=' + self.driver + ';'  # 'DRIVER={SQL Server};'
        connstr += 'SERVER=' + self.host + ';'  # 10.62.11.89\SQLEXPRESS;'
        connstr += 'DATABASE=' + self.database + ';'  # CGINTERFACE_EXT;'
        connstr += 'UID=' + self.user + ';'  # sa;'
        connstr += 'PWD=' + self.password  # sysop'
        if self.extra:
            connstr += ";" + self.extra
        self.connection = pyodbc.connect(connstr)

    def select(self, sql):
        result = []
        try:
            self.cursor = self.connection.cursor()
            self.cursor.execute(sql)
            for row in self.cursor:
                result.append(row)
        except Exception as e:
            # logging.critical("select: SQL select did not work. SQL: " + sql)
            # logging.critical("test sql", e.args)
            raise Exception("SQL select did not work. SQL: " + sql, e.args)
        else:
            fOK = True  # this row just for show syntax example
        finally:
            self.cursor.close()

        return result

    def insert(self, sql):
        result = 0
        try:
            self.cursor = self.connection.cursor()
            self.cursor.execute(sql)
            self.cursor.commit()
        except Exception as e:
            # logging.critical("SQL insert did not work. SQL: " + sql)
            result = -99
            raise Exception("SQL insert did not work. SQL: " + sql, e.args)
        finally:
            self.cursor.close()

        return result

    def close(self):
        # if self.cursor is not None:
        #     self.cursor.close()
        if self.connection is not None:
            self.connection.close()


class MySQLPoolFacade(DBFacade):
    def __init__(self, host, user, password, database, name, extra):
        super().__init__(host, user, password, database, name, extra)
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
        self.dbs = {}  # list of Database properties from config file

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
            f = open(config['ConfigFile'], "r", encoding="utf-8")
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

            logging.basicConfig(filename=f_name, format=log_format, level=dbg_level, encoding='utf-8')
            logger = logging.getLogger("main")

            r = config['Application']['Rotation']

            if r != "" and int(r) > 0:
                rth = TimedRotatingFileHandler(
                    filename=f_name,
                    backupCount=int(r),
                    when='midnight',
                )
                rth.setFormatter(log_format)
                rth.setLevel(dbg_level);
                rth.namer = lambda name: name.replace(".log", "") + ".log"
                logger.addHandler(rth);
                logger.info("Rotation activated.")
        else:
            logging.basicConfig(format=log_format, level=dbg_level, encoding='utf-8')

        logging.info("========================================= System start=========================================")
        logging.info("Application class: %s", config['Application']['Class'])

        db_list = config['Databases']
        for db_conf in db_list:
            module = __import__(db_conf['Module'])
            db_class = getattr(module, db_conf['Class'])
            extr = None
            if 'Extra' in db_conf:
                extr = db_conf['Extra']
            db = db_class(db_conf['Host'], db_conf['User'], db_conf['Password'], db_conf['Database'], db_conf['Name'],
                          extr)
            logging.info("Connecting to %s, database: %s on: %s...", db.name, db.database, db.host)
            db.connect()
            logging.info("Connected")
            self.dbs[db.name] = db

        calculation_list = config['Calculations']
        for c in calculation_list:
            calc_class_config_name = c['Name']
            module = __import__(c['Module'])  # class: core el. dblayer
            calc_class_name = c['Class']  # AggregatedData, EBS_CDR, AceDebitingSergel el. från core MockCalculation
            # calculation_class = getattr(module, c['Class'])
            calculation_class = getattr(module, calc_class_name)
            # logging.info("Setting upp Calculation class: %s", c['Class'])
            logging.info("Setting upp Calculation class: %s", calc_class_name)
            # calculation = calculation_class(c['Name'])
            calculation = calculation_class(calc_class_config_name)  # run constructor __init__ in class. Pass
            # calc_class_config_name to parameter name
            calculation.setup(self.dbs, c)  # run setup in calculation class
            # below calculation.name = calc_class_config_name
            self.calculations[calculation.name] = calculation  # put class in application dict self.calculations = {}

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


def clear_area_code(phone_no):
    s1 = None
    if phone_no is not None:
        if str(phone_no).startswith("0046"):
            s1 = "0" + phone_no[4:]
        elif str(phone_no).startswith("+46"):
            s1 = "0" + phone_no[3:]
        elif str(phone_no).startswith("46"):
            s1 = "0" + phone_no[2:]
        elif str(phone_no).startswith("+"):
            s1 = "00" + phone_no[1:]
        else:
            s1 = phone_no
    return s1


class SergelRow:

    def __init__(self, imp_b_no):
        self._xId = None
        self._yId = None
        self._call_tag = None
        self._row_id = None
        self._charged_part = None
        self._call_date = None
        self._call_start_time = None
        self._create_time = None
        self._contact_established_time = None
        self._call_duration = None
        self._call_duration_long = None
        self._duration_diff = None
        self._entrance_escpoint = None
        self._contact_source_type = None
        self._release_type = None
        self._errand_id = None
        self._feedback = None
        self._target_domain = None
        self._close_time = None
        self._tariff_class = None
        self._a_no = None
        self._b_no_orig = imp_b_no
        self._b_no = imp_b_no
        match imp_b_no:
            case '118888':
                self._b_no_tariff_class = '118118'
            case '118999':
                self._b_no_tariff_class = '118118'
            case '118116':
                self._b_no_tariff_class = '118118'
            case '118101':
                self._b_no_tariff_class = '118100'
            case '118117':
                self._b_no_tariff_class = '118229'
            case default:
                self._b_no_tariff_class=imp_b_no

        self._c_no = None
        self._operator_name = None
        self._man_price = 0  # [0]
        self._fixed_price = 0  # [1]
        self._start_price = 0  # [2]
        self._min_price = 0  # [3]
        self._max_price = 0  # [4]
        self._time_price = 0  # [5]
        self._diff_tariff = 0  # [6]
        self._presystem_price = 0  # [7]
        self._netwIdAnoTelenor = None
        self._netwIdBnoTelenor = None
        self._netwIdBno = None
        self._netwIdAno = None
        self._opIdA = None
        self._opIdB = None

    def Clone(self):
        newRow = SergelRow(self.B_no)
        newRow.set_xId(self.get_xId())
        newRow.yId = self.yId
        newRow.set_call_tag(self.get_call_tag())
        newRow.set_row_id(self.get_row_id())
        newRow.set_charged_part(self.get_charged_part())
        newRow.set_call_date(self.get_call_date())
        newRow.Call_start_time = self.Call_start_time
        newRow.Create_time = self.Create_time
        newRow.Contact_established_time = self.Contact_established_time
        newRow.Call_duration = self.Call_duration
        newRow.Call_duration_long= self.Call_duration_long
        newRow.Duration_diff = self.Duration_diff
        newRow.Entrance_escpoint = self.Entrance_escpoint
        newRow.Contact_source_type = self.Contact_source_type
        newRow.Release_type = self.Release_type
        newRow.Errand_id = self.Errand_id
        newRow.Feedback = self.Feedback
        newRow.Target_domain = self.Target_domain
        newRow.Close_time = self.Close_time
        newRow.Tariff_class = self.Tariff_class
        newRow.A_no = self.A_no
        # self._b_no_orig = imp_b_no
        # self._b_no = imp_b_no
        # self._b_no_tariff_class =
        newRow.C_no = self.C_no
        newRow.Operator_name = self.Operator_name
        newRow.Man_price = self.Man_price  # [0]
        newRow.Fixed_price = self.Fixed_price  # [1]
        newRow.Start_price = self.Start_price  # [2]
        newRow.Min_price = self.Min_price  # [3]
        newRow.Max_price = self.Max_price  # [4]
        newRow.Time_price = self.Time_price  # [5]
        newRow.Diff_tariff = self.Diff_tariff  # [6]
        newRow.Presystem_price = self.Presystem_price  # [7]
        newRow.NetwIdAnoTelenor = self.NetwIdAnoTelenor
        newRow.NetwIdBnoTelenor = self.NetwIdBnoTelenor
        newRow.NetwIdBno = self.NetwIdBno
        newRow.NetwIdAno = self.NetwIdAno
        newRow.OpIdA = self.OpIdA
        newRow.OpIdB = self.OpIdB
        return newRow

    def get_xId(self):
        return self._xId

    def set_xId(self, value):
        self._xId = value

    @property
    def yId(self):
        return self._yId

    @yId.setter
    def yId(self, value):
        self._yId = value

    def get_call_tag(self):
        return self._call_tag

    def set_call_tag(self, value):
        self._call_tag = value

    def get_row_id(self):
        return self._row_id

    def set_row_id(self, value):
        self._row_id = value

    def get_charged_part(self):
        return self._charged_part

    def set_charged_part(self, value):
        self._charged_part = value

    def get_call_date(self):
        return self._call_date

    def set_call_date(self, value):
        self._call_date = value

    @property
    def Call_start_time(self):
        return self._call_start_time

    @Call_start_time.setter
    def Call_start_time(self, value):
        self._call_start_time = value

    @property
    def Create_time(self):
        return self._create_time

    @Create_time.setter
    def Create_time(self, value):
        self._create_time = value

    @property
    def Contact_established_time(self):
        return self._contact_established_time

    @Contact_established_time.setter
    def Contact_established_time(self, value):
        self._contact_established_time = value

    @property
    def Close_time(self):
        return self._close_time

    @Close_time.setter
    def Close_time(self, value):
        self._close_time = value

    @property
    def Call_duration(self):
        return self._call_duration

    @Call_duration.setter
    def Call_duration(self, value):
        self._call_duration = value

    @property
    def Call_duration_long(self):
        return self._call_duration_long

    @Call_duration_long.setter
    def Call_duration_long(self, value):
        self._call_duration_long = value

    @property
    def Duration_diff(self):
        return self._duration_diff

    @Duration_diff.setter
    def Duration_diff(self, value):
        self._duration_diff = value

    @property
    def Entrance_escpoint(self):
        return self._entrance_escpoint

    @Entrance_escpoint.setter
    def Entrance_escpoint(self, value):
        self._entrance_escpoint = value

    @property
    def Contact_source_type(self):
        return self._contact_source_type

    @Contact_source_type.setter
    def Contact_source_type(self, value):
        self._contact_source_type = value

    @property
    def Release_type(self):
        return self._release_type

    @Release_type.setter
    def Release_type(self, value):
        self._release_type = value

    @property
    def Errand_id(self):
        return self._errand_id

    @Errand_id.setter
    def Errand_id(self, value):
        self._errand_id = value

    @property
    def Feedback(self):
        return self._feedback

    @Feedback.setter
    def Feedback(self, value):
        self._feedback = value

    @property
    def Target_domain(self):
        return self._target_domain

    @Target_domain.setter
    def Target_domain(self, value):
        self._target_domain = value

    @property
    def A_no(self):
        return self._a_no

    @A_no.setter
    def A_no(self, value):
        self._a_no = value

    @property
    def B_no_orig(self):
        return self._b_no_orig

    @property
    def B_no_tariff_class(self):
        return self._b_no_tariff_class

    @property
    def B_no(self):
        return self._b_no

    @B_no.setter
    def B_no(self, value):
        self._b_no = value

    @property
    def C_no(self):
        return self._c_no

    @C_no.setter
    def C_no(self, value):
        # if value is None:
        #    value = ""
        self._c_no = value

    @property
    def Operator_name(self):
        return self._operator_name

    @Operator_name.setter
    def Operator_name(self, value):
        self._operator_name = value

    @property
    def Tariff_class(self):
        return self._tariff_class

    @Tariff_class.setter
    def Tariff_class(self, value):
        self._tariff_class = value

    @property
    def OpIdA(self):
        return self._opIdA

    @OpIdA.setter
    def OpIdA(self, value):
        self._opIdA = value

    @property
    def OpIdB(self):
        return self._opIdB

    @OpIdB.setter
    def OpIdB(self, value):
        self._opIdB = value

    @property
    def NetwIdAno(self):
        return self._netwIdAno

    @NetwIdAno.setter
    def NetwIdAno(self, value):
        self._netwIdAno = value

    @property
    def NetwIdBno(self):
        return self._netwIdBno

    @NetwIdBno.setter
    def NetwIdBno(self, value):
        self._netwIdBno = value

    @property
    def NetwIdAnoTelenor(self):
        return self._netwIdAnoTelenor

    @NetwIdAnoTelenor.setter
    def NetwIdAnoTelenor(self, value):
        self._netwIdAnoTelenor = value

    @property
    def NetwIdBnoTelenor(self):
        return self._netwIdBnoTelenor

    @NetwIdBnoTelenor.setter
    def NetwIdBnoTelenor(self, value):
        self._netwIdBnoTelenor = value

    @property
    def Man_price(self):
        return self._man_price

    @Man_price.setter
    def Man_price(self, value):
        self._man_price = value

    @property
    def Fixed_price(self):
        return self._fixed_price

    @Fixed_price.setter
    def Fixed_price(self, value):
        self._fixed_price = value

    @property
    def Start_price(self):
        return self._start_price

    @Start_price.setter
    def Start_price(self, value):
        self._start_price = value

    @property
    def Min_price(self):
        return self._min_price

    @Min_price.setter
    def Min_price(self, value):
        self._min_price = value

    @property
    def Max_price(self):
        return self._max_price

    @Max_price.setter
    def Max_price(self, value):
        self._max_price = value

    @property
    def Time_price(self):
        return self._time_price

    @Time_price.setter
    def Time_price(self, value):
        self._time_price = value

    @property
    def Diff_tariff(self):
        return self._diff_tariff

    @Diff_tariff.setter
    def Diff_tariff(self, value):
        self._diff_tariff = value

    @property
    def Presystem_price(self):
        return self._presystem_price

    @Presystem_price.setter
    def Presystem_price(self, value):
        self._presystem_price = value

    @property
    def Operator_name_exp(self):
        if self.Operator_name is None:
            self.Operator_name = "made01"
        elif str(self.Operator_name).upper().startswith("telia".upper()):
            self.Operator_name = "telia"
        self.Operator_name = self.Operator_name.replace("[", "")
        self.Operator_name = self.Operator_name.replace("[", "")
        self.Operator_name = self.Operator_name.replace("_", "")
        s1 = self.Operator_name
        if len(self.Operator_name) < 6:
            s1 = pad_value(self.Operator_name, " ", PadConfLetter.FROM_BEGIN, 6)
        elif len(self.Operator_name) > 6:
            s1 = self.Operator_name[0:6]
        return s1


class SergelExportRow:

    def __init__(self):
        self._xId = None
        self._xCreated = None
        self._xModified = None
        self._last_file_seqNr = None
        self._last_rec_seqNr = None
        self._last_row_id = None
        self._exported_recs = None
        self._selected_recs = None
        self._a_no_is_null = None
        self._added_settle_no = None

    @property
    def xId(self):
        return self._xId

    @xId.setter
    def xId(self, value):
        self._xId = value

    @property
    def xCreated(self):
        return self._xCreated

    @xCreated.setter
    def xCreated(self, value):
        self._xCreated = value

    @property
    def xModified(self):
        return self._xModified

    @xModified.setter
    def xModified(self, value):
        self._xModified = value

    @property
    def Last_exp_file_seqNr(self):
        return self._last_file_seqNr

    @Last_exp_file_seqNr.setter
    def Last_exp_file_seqNr(self, value):
        self._last_file_seqNr = value

    @property
    def Last_exp_rec_seqNr(self):
        return self._last_rec_seqNr

    @Last_exp_rec_seqNr.setter
    def Last_exp_rec_seqNr(self, value):
        self._last_rec_seqNr = value

    @property
    def Last_row_id(self):
        return self._last_row_id

    @Last_row_id.setter
    def Last_row_id(self, value):
        self._last_row_id = value

    @property
    def Selected_recs(self):
        return self._selected_recs

    @Selected_recs.setter
    def Selected_recs(self, value):
        self._selected_recs = value

    @property
    def Imported_recs(self):
        return self._imported_recs

    @Imported_recs.setter
    def Imported_recs(self, value):
        self._imported_recs = value

    @property
    def Exported_recs(self):
        return self._exported_recs

    @Exported_recs.setter
    def Exported_recs(self, value):
        self._exported_recs = value

    @property
    def Error_recs(self):
        return self._error_recs

    @Error_recs.setter
    def Error_recs(self, value):
        self._error_recs = value

    @property
    def A_no_is_null(self):
        return self._a_no_is_null

    @A_no_is_null.setter
    def A_no_is_null(self, value):
        self._a_no_is_null = value

    @property
    def Added_settle_no(self):
        return self._added_settle_no

    @Added_settle_no.setter
    def Added_settle_no(self, value):
        self._added_settle_no = value


def pad_value(original, pad_symbol, pad_from, width_str):
    if original is None:
        original = ""
    new_str = original

    if len(original) < width_str:
        if pad_from == PadConfLetter.FROM_BEGIN:  # 'Hi' -> '     Hi' 123 -> '00000123'
            new_str = '{message:{fill}{align}{width}}'.format(message=original, fill=pad_symbol, align='>',
                                                              width=width_str, )
        elif pad_from == PadConfLetter.FROM_END:  # 'Hi     '
            new_str = '{message:{fill}{align}{width}}'.format(message=original, fill=pad_symbol, align='<',
                                                              width=width_str, )

    return new_str
