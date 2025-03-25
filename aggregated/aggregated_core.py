import pyodbc
import logging

def makeStr(v):
    if v is None:
        return "NULL"
    else:
        if isinstance(v, int):
            return str(v)
        if isinstance(v, float):
            return str(v)
        
        return "'" + str(v) + "'"


class MSSQLDBConnection:
    def __init__(self, driver, host, user, password, database, extra):
        self.driver = driver
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.connection = None
        self.extra = extra

        self.cursor = None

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
            
            columns = [column[0] for column in self.cursor.description]

            for row in self.cursor.fetchall():
                x = dict(zip(columns, row))
                result.append(x)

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

class AggregatedApplication:
    def __init__(self, json):
        self.DatabaseSource = None
        self.DatabaseTarget = None
        self.config = json

        dbg_level = getattr(logging, self.config['Application']['DebugLevel'].upper(), None)
        if not isinstance(dbg_level, int):
            raise ValueError('Invalid log level defined!')

        log_format = '%(asctime)s %(levelname)s in %(filename)s:%(lineno)d: %(message)s'

        logging.basicConfig(format=log_format, level=dbg_level, encoding='utf-8')


    def setup(self):

        logging.info("========================================= System start=========================================")

        db_conf = self.config['DatabaseSource']
        db = MSSQLDBConnection(db_conf['Driver'], db_conf['Host'], db_conf['User'], db_conf['Password'], db_conf['Database'], db_conf['Extra'])
        logging.info("Connecting to %s, database: %s on: %s...", "Source", db.database, db.host)
        db.connect()
        logging.info("Connected to Database Source")
        self.DatabaseSource = db


        db_conf = self.config['DatabaseTarget']
        db = MSSQLDBConnection(db_conf['Driver'], db_conf['Host'], db_conf['User'], db_conf['Password'], db_conf['Database'], db_conf['Extra'])
        logging.info("Connecting to %s, database: %s on: %s...", "Target", db.database, db.host)
        db.connect()
        logging.info("Connected to Database Target")
        self.DatabaseTarget = db


    def run(self):
        logging.info("Application running")

        cn_table_name = "cdr_cn_act"
        ty_table_name = "cdr_ty_act"
        at_table_name = "cdr_at_act"

        sql = "SELECT DISTINCT(id) FROM "

        if "Date" in self.config:
            sql += cn_table_name
            sql += " ORDER BY id"
        else:
            sql += cn_table_name + " WHERE id <= 28501182"
            sql += " ORDER BY id"

        cnList = self.DatabaseSource.select(sql)

        logging.info("CNs found: " + str(len(cnList)))

        for r in cnList:
            unique_id = r['id']
            logging.debug(str(unique_id))

            # CN

            sql = "SELECT id, arrive_seq, "
            sql += "convert(datetime, time_stamp at time zone 'Greenwich Standard Time' at time zone 'Central European Standard Time') as time_stamp,"
            sql += "call_id, caller_num FROM " + cn_table_name + " WHERE id = " + str(unique_id) + " ORDER BY arrive_seq"
            
            cnSelection = self.DatabaseSource.select(sql)

            stat_time_stamp = None
            stat_call_id = None
            stat_call_num = None

            for cn in cnSelection:
                if stat_time_stamp is None and cn['time_stamp'] is not None:
                    stat_time_stamp = cn['time_stamp']

                if stat_call_id is None and cn['call_id'] is not None:
                    stat_call_id = cn['call_id']

                if stat_call_num is None and cn['caller_num'] is not None:
                    stat_call_num = cn["caller_num"]
                
            # logging.info("stat_call_id = " + str(stat_call_id))

            # TY

            sql = "SELECT id, arrive_seq, "
            sql += "convert(datetime, time_stamp at time zone 'Greenwich Standard Time' at time zone 'Central European Standard Time') as time_stamp,"
            sql += "type, type_id, object_type FROM " + ty_table_name + " WHERE id = " + str(unique_id) + " ORDER BY arrive_seq"

            tySelection = self.DatabaseSource.select(sql)

            stat_ty_time_stamp = None
            stat_xService_group = None
            stat_xAgent = None
            stat_start = None
            stat_call = None
            stat_abort = None
            stat_answered = None
            stat_ab = None
            stat_end = None
            stat_start_clerical = None
            stat_end_clerical = None
            stat_at_call_break = None

            for ty in tySelection:

                if stat_xService_group is None and ty['object_type'] == 512:
                    stat_xService_group = ty['type_id']

                if stat_xAgent is None and ty['object_type'] == 4096 and ty['type'] == 9:
                    stat_xAgent = ty['type_id']

                if stat_start is None and ty['type'] == 4:
                    stat_start = ty['time_stamp']
                
                if stat_call is None and ty['type'] == 8:
                    stat_call = ty['time_stamp']

                if stat_abort is None and (ty['type'] == 5 or ty['type'] == 6 or ty['type'] == 8 or ty['type'] == 13):
                    stat_abort = ty['time_stamp']

                if stat_answered is None and ty['type'] == 9:
                    stat_answered = ty['time_stamp']

                if stat_ab is None and ty['type'] == 15:
                    stat_ab = ty['time_stamp']
                
                if stat_end is None and (ty['type'] == 28 or ty['type'] == 13):
                    stat_end = ty['time_stamp']

                if stat_start_clerical is None and ty['type'] == 28:
                    stat_start_clerical = ty['time_stamp']

                if stat_end_clerical is None and ty['type'] == 29:
                    stat_end_clerical = ty['time_stamp']

                if stat_at_call_break is None and ty['type'] == 13:
                    stat_at_call_break = 1


            # AT

            sql = "SELECT id, arrive_seq, "
            sql += "convert(datetime, time_stamp at time zone 'Greenwich Standard Time' at time zone 'Central European Standard Time') as time_stamp,"
            sql += "activity_type, code, label, data FROM " + at_table_name + " WHERE id = " + str(unique_id) + " ORDER BY arrive_seq"

            atSelection = self.DatabaseSource.select(sql)

            stat_call_break = None

            for at in atSelection:
                if stat_call_break is None and at['activity_type'] == 13 and stat_at_call_break == 1:
                    stat_call_break = at['code']


            # READY - INSERT RECORD

            sql = "INSERT INTO call_statistic ("
            
            sql += "xID,"
            sql += "seq_id,"
            sql += "cn_call_start,"
            sql += "cn_call_id,"
            sql += "cn_call_num,"
            sql += "xService_group,"
            sql += "xAgent,"
            sql += "ty_start,"
            sql += "ty_call,"
            sql += "ty_abort,"
            sql += "ty_answered,"
            sql += "ty_ab,"
            sql += "ty_end,"
            sql += "ty_start_clerical,"
            sql += "ty_end_clerical,"
            sql += "at_call_break"
            sql += ") VALUES ("

            sql += "NULL,"
            sql += makeStr(unique_id) + ","
            sql += makeStr(stat_time_stamp) + ","
            sql += makeStr(stat_call_id) + ","
            sql += makeStr(stat_call_num) + ","
            sql += makeStr(stat_xService_group) + ","
            sql += makeStr(stat_xAgent) + ","
            sql += makeStr(stat_start) + ","
            sql += makeStr(stat_call) + ","
            sql += makeStr(stat_abort) + ","
            sql += makeStr(stat_answered) + ","
            sql += makeStr(stat_ab) + ","
            sql += makeStr(stat_end) + ","
            sql += makeStr(stat_start_clerical) + ","
            sql += makeStr(stat_end_clerical) + ","
            sql += makeStr(stat_call_break)
            sql += ")"

            logging.info(sql)


            self.DatabaseTarget.insert(sql)

            






    




    def close(self):
        logging.info("Application closing...")
        self.DatabaseSource.close()
        self.DatabaseTarget.close()
        logging.info("Application closed")




