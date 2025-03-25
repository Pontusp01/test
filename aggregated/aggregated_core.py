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

        if "Date" in self.config:
            cn_table_name = "cdr_cn_" + self.config['Date'] + "_act"
            ty_table_name = "cdr_ty_" + self.config['Date'] + "_act"
            at_table_name = "cdr_at_" + self.config['Date'] + "_act"


        sql = "SELECT DISTINCT(id) FROM " + cn_table_name + " ORDER BY id"

        cnList = self.DatabaseSource.select(sql)

        logging.info("CNs found: " + str(len(cnList)))

        for r in cnList:
            unique_id = r['id']

            virtual_calls = []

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
            stat_qualCode = None
            stat_xCall_qual = None
            stat_ab = None
            stat_end = None
            stat_start_clerical = None
            stat_end_clerical = None
            stat_transf_ext = None
            stat_transf_int = None
            stat_at_call_break = None

            stat_rec_count = 0
            stat_abort_rec_count = None

            for ty in tySelection:

                stat_rec_count += 1

                if stat_xService_group is None:
                    if (ty['type'] == 4 and ty['object_type'] == 512):
                        stat_xService_group = ty['type_id']
                else:
                    if ty['object_type'] == 512 and stat_xService_group != ty['type_id']:
                        # new virtual call
                        v = {}
                        v['xService_group'] = ty['type_id']
                        virtual_calls.append(v)

                if stat_start is None and ty['type'] == 4 and ty['object_type'] == 512:
                    stat_start = ty['time_stamp']

                if stat_xAgent is None and ty['type'] == 6 and ty['object_type'] == 4096:
                    stat_xAgent = ty['type_id']
                
                if stat_call is None and ty['type'] == 8:
                    stat_call = ty['time_stamp']

                if stat_answered is None and ty['type'] == 9:
                    stat_answered = ty['time_stamp']

                if stat_qualCode is None and ty['type'] == 12 and ty['object_type'] == 131072:
                    stat_qualCode = ty['time_stamp']
                    stat_xCall_qual = ty['type_id']

                if stat_end is None and ty['type'] == 13:
                    stat_end = ty['time_stamp']

                if stat_transf_ext is None and ty['type'] == 14:
                    stat_transf_ext = ty['time_stamp']

                if stat_ab is None and ty['type'] == 15:
                    stat_ab = ty['time_stamp']

                if stat_abort is None and (ty['type'] == 4 or ty['type'] == 5 or ty['type'] == 6 or ty['type'] == 8 or ty['type'] == 13):
                    stat_abort = ty['time_stamp']
                    stat_abort_rec_count = stat_rec_count
                
                if stat_start_clerical is None and ty['type'] == 28:
                    stat_start_clerical = ty['time_stamp']

                if stat_end_clerical is None and ty['type'] == 29:
                    stat_end_clerical = ty['time_stamp']

                if stat_transf_int is None and ty['type'] == 71 and ty['object_type'] == 32768:
                    stat_transf_int = ty['time_stamp']

                if stat_at_call_break is None and ty['type'] == 13:
                    stat_at_call_break = 1

            # check if stat_abort is valid (needs to be last record)
            if stat_abort is not None:
                if stat_abort_rec_count != stat_rec_count:
                    stat_abort = None


            # AT

            sql = "SELECT id, arrive_seq, "
            sql += "convert(datetime, time_stamp at time zone 'Greenwich Standard Time' at time zone 'Central European Standard Time') as time_stamp,"
            sql += "activity_type, code, label, data FROM " + at_table_name + " WHERE id = " + str(unique_id) + " ORDER BY arrive_seq"

            atSelection = self.DatabaseSource.select(sql)

            stat_call_break = None
            stat_B_number = None
            stat_at_data = ""
            stat_at_label = ""

            for at in atSelection:
                
                if stat_call_break is None and at['activity_type'] == 13 and stat_at_call_break == 1:
                    stat_call_break = at['code']

                if stat_B_number is None and at['activity_type'] == 14:
                    stat_B_number = at['data']

                if at['activity_type'] == 17:
                    if stat_at_data != "":
                        stat_at_data += ";"
                    stat_at_data += at['data']

                    if stat_at_label != "":
                        stat_at_label += ";"
                    stat_at_label += at['label']


            if stat_at_data == "":
                stat_at_data = None

            if stat_at_label == "":
                stat_at_label = None

            # READY - INSERT RECORD

            sql = "INSERT INTO call_statistic ("
            
            sql += "xID,"
            sql += "seq_id,"
            sql += "cn_call_start,"
            sql += "cn_call_id,"
            sql += "cn_call_num,"
            sql += "xService_group,"
            sql += "xAgent,"
            sql += "xCall_qual,"
            sql += "ty_start,"
            sql += "ty_call,"
            sql += "ty_abort,"
            sql += "ty_answered,"
            sql += "ty_ab,"
            sql += "ty_end,"
            sql += "ty_start_clerical,"
            sql += "ty_end_clerical,"
            sql += "ty_QualCode,"
            sql += "ty_transf_ext,"
            sql += "ty_transf_int,"
            sql += "at_call_break,"
            sql += "at_data,"
            sql += "at_label,"
            sql += "B_number"
            sql += ") VALUES ("

            sql += "NULL,"
            sql += makeStr(unique_id) + ","
            sql += makeStr(stat_time_stamp) + ","
            sql += makeStr(stat_call_id) + ","
            sql += makeStr(stat_call_num) + ","
            sql += makeStr(stat_xService_group) + ","
            sql += makeStr(stat_xAgent) + ","
            sql += makeStr(stat_xCall_qual) + ","
            sql += makeStr(stat_start) + ","
            sql += makeStr(stat_call) + ","
            sql += makeStr(stat_abort) + ","
            sql += makeStr(stat_answered) + ","
            sql += makeStr(stat_ab) + ","
            sql += makeStr(stat_end) + ","
            sql += makeStr(stat_start_clerical) + ","
            sql += makeStr(stat_end_clerical) + ","
            sql += makeStr(stat_qualCode) + ","
            sql += makeStr(stat_transf_ext) + ","
            sql += makeStr(stat_transf_int) + ","
            sql += makeStr(stat_call_break) + ","
            sql += makeStr(stat_at_data) + ","
            sql += makeStr(stat_at_label) + ","
            sql += makeStr(stat_B_number)
            sql += ")"

            logging.info(sql)


            self.DatabaseTarget.insert(sql)

            if len(virtual_calls) > 0:
                logging.info("Virtual calls found: " + len(virtual_calls) + " " + virtual_calls)

            






    




    def close(self):
        logging.info("Application closing...")
        self.DatabaseSource.close()
        self.DatabaseTarget.close()
        logging.info("Application closed")




