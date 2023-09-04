import mysql.connector
import pprint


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

    def generate_data(self):
        pass


class MockCalculation(CalculationLayer):
    def __init__(self, name):
        super().__init__(name)

    def setup(self, dbs, config):
        self.dbs[config['DBName']] = dbs[config['DBName']]

    def generate_data(self):
        return list(self.dbs.values())[0].select('select * from test')


class ReportLayer:
    def __init__(self, name):
        self.name = name
        self.calculations = {}

    def setup(self, calculations, config):
        pass

    def process(self):
        pass


class Application:
    def __init__(self):
        self.dbs = {}
        self.calculations = {}
        self.reports = {}

    def setup(self, config):
        db_list = config['Databases']
        for db_conf in db_list:
            module = __import__(db_conf['Module'])
            db_class = getattr(module, db_conf['Class'])
            db = db_class(db_conf['Host'], db_conf['User'], db_conf['Password'], db_conf['Database'], db_conf['Name'])
            print("Connecting to ", db.name + "...")
            db.connect()
            print("Connected")
            self.dbs[db.name] = db

        calculation_list = config['Calculations']
        for c in calculation_list:
            module = __import__(c['Module'])
            calculation_class = getattr(module, c['Class'])
            print("Setting upp Calculation class: ", c['Class'])
            calculation = calculation_class(c['Name'])
            calculation.setup(self.dbs, c)
            self.calculations[calculation.name] = calculation

        report_list = config['Reports']
        for r in report_list:
            module = __import__(r['Module'])
            report_class = getattr(module, r['Class'])
            print("Setting upp Report class: ", r['Class'])
            report = report_class(r['Name'])
            report.setup(self.calculations, r)
            self.reports[report.name] = report

    def add_database(self, db):
        self.dbs[db.name] = db

    def add_calculation(self, calculation_layer):
        calculation_layer.setup(self.dbs)
        self.calculations[calculation_layer.name] = calculation_layer

    def get_reports(self):
        return self.reports.keys()

    def run(self):
        list(self.reports.values())[0].process()

    def close(self):
        for db in self.dbs.values():
            db.close()


class SimpleReportToConsole(ReportLayer):
    def __init__(self, name):
        super().__init__(name)
        self.calculation = None

    def setup(self, calculations, config):
        super().setup(calculations, config)
        self.calculation = calculations[config['CalculationName']]

    def process(self):
        pprint.pprint(self.calculation.generate_data())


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

    def process(self):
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
