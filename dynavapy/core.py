import mysql.connector
import pprint
import logging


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
        cur = self.connection.cursor()
        cur.execute(sql)
        result = []
        columns = tuple([d[0].decode('utf8') for d in cur.description])
        for row in cur:
            result.append(dict(zip(columns, row)))

        cur.close()
        return result

    def close(self):
        self.connection.close()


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
        self.calculations = {}
        self.calculation = None

    def setup(self, calculations, config):
        self.calculation = calculations[config['CalculationName']]

    def process(self, **kwargs):
        pass


class Application:
    def __init__(self):
        self.dbs = {}
        self.calculations = {}
        self.reports = {}
        self.report = None
        self.period = None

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
            l = self.calculation.generate_data()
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
        data = self.calculations[self.calculation].generate_data()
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


class WebApplication(Application):
    def __init__(self):
        super().__init__()

    def setup(self, config):
        super().setup()

    def run(self):
        pass
