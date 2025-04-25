from core import CalculationLayer
from tools import SergelExportRow
from core import DBFacade
import logging
from datetime import datetime, timedelta


class AggregateMockDB(DBFacade):
    def __init__(self, host, user, password, database, name, extra):
        super().__init__(host, user, password, database, name, extra)

    def select(self, sql):
        logging.debug("SQL: %s", sql)
        print()
        return [
            {"PromisId": 800260,
             "belopp": 4553,
             "Antalsamtal": 124,
             "sekunder": 23345},
            {"PromisId": 800261,
             "belopp": 3245,
             "Antalsamtal": 34,
             "sekunder": 1334}
        ]


class AggregatedData(CalculationLayer):

    def __init__(self, name):
        super().__init__(name)

    def setup(self, dbs, config):
        self.dbs[config['DBName']] = dbs[config['DBName']]

    def generate_data(self, **kwargs):

        group_by = None
        comp_code = None
        promis_id = None
        period = None
        for key, value in kwargs.items():
            if key == 'group_by':
                group_by = value
            elif key == 'comp_code':
                comp_code = value
            elif key == "promis_id":
                promis_id = value
            elif key == 'period':
                period = value

        sql = "SELECT "
        if group_by:
            sql += group_by + ","

        sql += "round(SUM(BelTot)/100000, 2) as belopp, " \
               "SUM(QtyTrn) as Antalsamtal, " \
               "sum(QtySec) as sekunder " \
               "FROM aggregated_data.aggregated_data WHERE " \
               "Period = " + str(period) + " "
        if comp_code:
            t = ",".join([f"'{elem}'" for elem in comp_code])
            sql += " AND CompCode in (" + t + ")"

        if promis_id:
            t = ",".join([str(elem) for elem in promis_id])
            sql += " AND PromisId in (" + t + ")"

        if group_by:
            sql += " GROUP BY " + group_by

        return list(self.dbs.values())[0].select(sql)


class EBS_CDR(CalculationLayer):

    def __init__(self, name):
        super().__init__(name)

    def setup(self, dbs, config):
        self.dbs[config['DBName']] = dbs[config['DBName']]

    def generate_data(self, **kwargs):
        start_date = None
        end_date = None
        tariff_class = None
        operator_id = None
        deb = None
        cred = None
        group_by = None

        for key, value in kwargs.items():
            if key == 'start_date':
                start_date = value
            elif key == 'end_date':
                end_date = value
            elif key == "tariff_class":
                tariff_class = value
            elif key == 'operator_id':
                operator_id = value
            elif key == 'deb':
                deb = value
            elif key == 'cred':
                cred = value
            elif key == 'group_by':
                group_by = value

        sql = "SELECT "
        if group_by:
            sql += group_by + ","

        sql += "count(*) as antal FROM ebs_cdr.ebs_cdr "

        where = "WHERE deb_or_cred='D' "
        if start_date:
            if where != '':
                where += " AND "
            where += "start_date > " + start_date

        if end_date:
            if where != '':
                where += " AND "
            where += "start_date < " + end_date

        if tariff_class:
            if where != '':
                where += " AND "
            t = ",".join([str(elem) for elem in tariff_class])
            where += "tariff_class in (" + t + ")"

        sql += where

        if group_by:
            sql += " GROUP BY " + group_by

        return list(self.dbs.values())[0].select(sql)


class AceDebitingSergel(CalculationLayer):

    def __init__(self, name):
        super().__init__(name)
        self.data_base_ace = None
        self.data_base_sergel = None
        self.test = False
        self.test_now = None

    def setup(self, all_dbs, calc_config):
        db_name = calc_config['DBName']  # "DBName": "CGINTERFACE_EXT"
        db_ace = all_dbs[db_name]  # Database {name CGINTERFACE_EXT}
        # self.dbs[calc_config['DBName']] = all_dbs[calc_config['DBName']]
        self.dbs[db_name] = db_ace
        self.data_base_ace = db_ace
        db_sergel = all_dbs["Dynava_SE"]
        self.data_base_sergel = db_sergel
        if "Test" in calc_config:
            self.test = calc_config['Test']
            if "TestNow" in calc_config:
                self.test_now = datetime.strptime(calc_config['TestNow'], '%Y-%m-%d %H:%M:%S')

    def generate_data(self, **kwargs):
        delayStart = 0
        start_date = None
        end_date = None
        tariff_class = None
        operator_id = None
        deb = None
        cred = None
        group_by = None
        last_export_id = 0
        sergel_exp_row = SergelExportRow()
        release_type_list = []

        for key, value in kwargs.items():
            if key == 'start_date':
                start_date = value
            elif key == 'end_date':
                end_date = value
            elif key == "tariff_class":
                tariff_class = value
            elif key == 'operator_id':
                operator_id = value
            elif key == 'deb':
                deb = value
            elif key == 'cred':
                cred = value
            elif key == 'group_by':
                group_by = value
            elif key == 'sergelExport':
                sergel_exp_row = value
            elif key == 'release_types':
                release_type_list = value
            elif key == 'DelayStartHour':
                delayStart = value

        where = ""
        sql = ""

        # last_selection_row_id = 1946971
        # begin_selection_date_time = "'2023-09-01 00:00:00.001'"
        # end_selection_date_time = "'2023-09-02 23:59:59.999'"

        # class datetime.timedelta(days=10, seconds=40, microseconds=10, milliseconds=60, minutes=10, hours=4, weeks=8)
        if self.test:
            logging.info("Running in test mode")
            if self.test_now:
                now = self.test_now
                endDate = now + timedelta(hours=-2)
            else:
                sql = "select row_id, create_time from cg_hist_contact where row_id >= " + \
                      str(sergel_exp_row.Last_row_id) + " order by row_id"
                try:
                    res = self.data_base_ace.select(sql)
                    if len(res) == 0:
                        raise Exception("No records in cg_hist_contact!")
                    now = res[0][1]
                    # beginDate = now + timedelta(days=-7)
                    endDate = now + timedelta(hours=4) + timedelta(hours=-2)
                except Exception as ex:
                    raise ex
        else:
            now = datetime.now()
            # beginDate = now + timedelta(days=-7)  # (days=-136)  # (days=-7) # 14/1 -> 31/8 = 136
            endDate = now + timedelta(hours=-delayStart)  # (days=-130, hours=-2)  # default delayStart=-2

        # print("Begin date:", beginDate.strftime("%Y-%m-%d %H:%M:%S"))
        # print("End date:", endDate.strftime("%Y-%m-%d %H:%M:%S"))

        sql = "select count(*) as antal FROM [CGINTERFACE_EXT].[dbo].[cg_hist_contact]"

        last_selection_row_id = sergel_exp_row.Last_row_id  # 1946971
        # begin_selection_date_time = beginDate.strftime("%Y-%m-%d %H:%M:%S")  # "'2023-09-01 00:00:00.001'"
        end_selection_date_time = endDate.strftime("%Y-%m-%d %H:%M:%S")  # "'2023-09-02 23:59:59.999'"
        # begin_selection_date_time = "2023-09-01 00:00:00.001"
        # end_selection_date_time = "2023-09-02 23:59:59.999"

        # logging.info("Last RowId: "+str(last_selection_row_id)+", create time > " +
        #             begin_selection_date_time+", create time < "+end_selection_date_time)
        logging.info("Last RowId: " + str(last_selection_row_id) + ", create time < " + end_selection_date_time)

        # old SQL syntax
        # sql = "select contact.contact_id as call_tag,"
        # sql += "contact.row_id as row_id,"
        # sql += "'A' as charged_part,"
        # sql += "CONVERT(VARCHAR(8),contact.create_time,112) as call_date,"
        # sql += "case when contact.entrance_escpoint like '118%' then replace(convert(varchar," \
        #        "contact.contact_established_time,108),':','')"
        # sql += "else replace(convert(varchar,contact.create_time,108),':','') end as call_start_time,"
        # sql += "contact.create_time,"
        # sql += "contact.contact_established_time,"
        # sql += "contact.close_time,"
        # sql += "case when contact.entrance_escpoint like '118%' then DATEDIFF(ss,contact.contact_established_time," \
        #        "contact.close_time)"
        # sql += "else DATEDIFF(ss,contact.create_time,contact.close_time) end as call_duration,"
        # sql += "DATEDIFF(ss,contact.create_time,contact.close_time) as call_duration_long,"
        # sql += "DATEDIFF(ss,contact.create_time,contact.contact_established_time) as durationdiff,"
        # sql += "contact.entrance_escpoint,"
        # sql += "contact.contact_source_type,"
        # sql += "contact.release_type,"
        # sql += "contact.errand_id,"
        # sql += "contact.feedback,"
        # sql += "contact.target_domain,"
        # sql += "case when ivr_udata.udata_value is not null then ivr_udata.udata_value "
        # sql += "else udata.udata_value end as a_no,"
        # sql += "case when contact.entrance_escpoint like '118%' then contact.entrance_escpoint "
        # sql += "when contact.entrance_escpoint like 'KS Teleinfo%' then contact.entrance_escpoint "
        # sql += "when contact.entrance_escpoint like 'KS Ahhaaa%' then contact.entrance_escpoint "
        # sql += "when contact.entrance_escpoint like 'KS 118118%' then contact.entrance_escpoint "
        # sql += "else '90180' end as b_no,"
        # sql += "NULL as c_no,"
        # sql += "agent.agent_name as operator_name "
        # sql += "from "
        # sql += "[CGINTERFACE_EXT].[dbo].[cg_hist_contact] as contact "
        # sql += "left outer join [CGINTERFACE_EXT].[dbo].[cg_hist_agent_contact] as agent on "
        # sql += "agent.contact_id=contact.contact_id and agent.agent_name=contact.destination_party "
        # sql += "left join [CGINTERFACE_EXT].[dbo].[cg_hist_ivr_measuring_data] as ivr_data on "
        # sql += "ivr_data.contact_id=contact.contact_id and ivr_data.point_id='192.30' "
        # sql += "left join [CGINTERFACE_EXT].[dbo].[cg_hist_ivr_measuring_udata] as ivr_udata on "
        # sql += "ivr_udata.uuid=ivr_data.uuid and ivr_udata.seq_no=2 "
        # sql += "left join [CGINTERFACE_EXT].[dbo].[cg_hist_udata] as udata on "
        # sql += "udata.contact_id=contact.contact_id and udata.udata_key='ivCustomerAddressSrv' "
        # sql += "where "
        # sql += "contact.row_id > " + str(last_selection_row_id) + " and "
        # # sql += "contact.row_id in (1946972,1946973,1946975,1946977) and "
        # # sql += "contact.create_time > '" + begin_selection_date_time + "' and "
        # sql += "contact.create_time < '" + end_selection_date_time + "' and "
        # sql += "contact.close_time is not null and "
        # sql += "("
        # sql += "("
        # sql += "(contact.entrance_escpoint like '118%' or contact.entrance_escpoint like 'KS %') and "
        # sql += "(contact.contact_established_time is not null) and "
        # sql += "(contact.contact_source_type = 'ivr') and "
        # sql += "(contact.release_type in ('release','transferedOutbound')) "
        # sql += ") "
        # sql += "or "
        # sql += "("
        # sql += "(contact.contact_source_type='callback') and "
        # sql += "(contact.errand_id= '114') and "
        # sql += "("
        # sql += "((contact.release_type ='release') and "
        # sql += "(contact.feedback ='endContact') and "
        # sql += "(contact.target_domain='dynvackningcb')) "
        # sql += "or "
        # sql += "((contact.release_type ='systemDrop') and "
        # sql += "(contact.feedback ='deletedBySystem') and "
        # sql += "(contact.target_domain is null))"
        # sql += ")"
        # sql += ")"
        # sql += ") "
        # sql += "order by contact.row_id"

        sReleaseT = ''
        for r in release_type_list:
            sReleaseT += ",'" + r['release_type'] + "'"

        sql = "select top 1 c.row_id as row_id "
        sql += "from "
        sql += "[CGINTERFACE_EXT].[dbo].[cg_hist_contact] as c "
        sql += "left outer join [CGINTERFACE_EXT].[dbo].[cg_hist_agent_contact] as ac on ac.contact_id = c.contact_id  and ac.agent_name=c.destination_party "
        sql += "left outer join [CGINTERFACE_EXT].[dbo].[cg_hist_ivr_measuring_data] as imd on imd.contact_id = c.contact_id and imd.point_id='192.30' "
        sql += "left outer join [CGINTERFACE_EXT].[dbo].[cg_hist_ivr_measuring_udata] as imu on imu.uuid = imd.uuid and imu.seq_no=2 "
        sql += "left outer join [CGINTERFACE_EXT].[dbo].[cg_hist_udata] as u on u.contact_id = c.contact_id and u.udata_key='ivCustomerAddressSrv' "
        sql += "where "
        sql += "c.row_id > " + str(last_selection_row_id) + " and "
        sql += "c.create_time < '" + end_selection_date_time + "' and "
        sql += "c.close_time is not null and "
        sql += "("
        sql += "(c.entrance_escpoint like '118%' and c.contact_source_type='ivr' and c.release_type in ('release','transferedOutbound'" + sReleaseT + ") and c.contact_established_time is not null)"
        sql += "or "
        sql += "(c.entrance_escpoint like 'KS %' and c.contact_source_type='ivr' and c.release_type in ('release','transferedOutbound'" + sReleaseT + ") and c.contact_established_time is not null) "
        sql += "or "
        sql += "(c.contact_source_type='callback' and c.errand_id= '114' and c.release_type ='release' and c.feedback ='endContact' and c.target_domain='dynvackningcb') "
        sql += "or "
        sql += "(c.contact_source_type='callback' and c.errand_id= '114' and c.release_type ='systemDrop' and c.feedback ='deletedBySystem' and c.target_domain is null) "
        sql += ") "
        sql += "order by c.row_id desc"

        mssql_facade = list(self.dbs.values())[0]  # just for test
        db_conn_name = self.name  # "Name": "CGINTERFACE_EXT" # just for test
        mssql_facadeII = self.data_base_ace
        # return list(self.dbs.values())[0].select(sql) # old code
        try:
            last_export_row = mssql_facadeII.select(sql)
            if len(last_export_row) == 1:
                row = last_export_row[0]
                last_export_id = row[0]

        except Exception as e:
            # logging.critical("Select Sergel export records failed! SQL: " + sql, exc_info=True)
            # sql_list_result = None
            # raise Exception("Select Sergel export records failed! SQL: " + sql, e.args)
            raise Exception(e)

        logging.info("Current RowId: " + str(last_export_id))

        sql = "select c.contact_id as call_tag,"
        sql += "c.row_id as row_id,"
        sql += "'A' as charged_part,"
        sql += "CONVERT(VARCHAR(8),c.create_time,112) as call_date,"
        sql += "case when c.entrance_escpoint like '118%' then replace(convert(varchar,c.contact_established_time,108),':','') "
        sql += "else replace(convert(varchar,c.create_time,108),':','') end as call_start_time,"
        sql += "c.create_time,"
        sql += "c.contact_established_time,"
        sql += "c.close_time,"
        sql += "case when c.entrance_escpoint like '118%' then DATEDIFF(ss,c.contact_established_time,c.close_time) "
        sql += "else DATEDIFF(ss,c.create_time,c.close_time) end as call_duration,"
        sql += "DATEDIFF(ss,c.create_time,c.close_time) as call_duration_long,"
        sql += "DATEDIFF(ss,c.create_time,c.contact_established_time) as durationdiff,"
        sql += "c.entrance_escpoint,"
        sql += "c.contact_source_type,"
        sql += "c.release_type,"
        sql += "c.errand_id,"
        sql += "c.feedback,"
        sql += "c.target_domain,"
        sql += "case when imu.udata_value is not null then imu.udata_value "
        sql += "else u.udata_value end as a_no,"
        sql += "case when c.entrance_escpoint like '118%' then c.entrance_escpoint "
        sql += "when c.entrance_escpoint like 'KS Teleinfo%' then "
        sql += "c.entrance_escpoint "
        sql += "when c.entrance_escpoint like 'KS Ahhaaa%' then "
        sql += "c.entrance_escpoint "
        sql += "when c.entrance_escpoint like 'KS 118118%' then "
        sql += "c.entrance_escpoint "
        sql += "else '90180' end as b_no,"
        sql += "NULL as c_no,"
        sql += "ac.agent_name as operator_name "
        sql += "from "
        sql += "[CGINTERFACE_EXT].[dbo].[cg_hist_contact] as c "
        sql += "left outer join [CGINTERFACE_EXT].[dbo].[cg_hist_agent_contact] as ac on ac.contact_id = c.contact_id  and ac.agent_name=c.destination_party "
        sql += "left outer join [CGINTERFACE_EXT].[dbo].[cg_hist_ivr_measuring_data] as imd on imd.contact_id = c.contact_id and imd.point_id='192.30' "
        sql += "left outer join [CGINTERFACE_EXT].[dbo].[cg_hist_ivr_measuring_udata] as imu on imu.uuid = imd.uuid and imu.seq_no=2 "
        sql += "left outer join [CGINTERFACE_EXT].[dbo].[cg_hist_udata] as u on u.contact_id = c.contact_id and u.udata_key='ivCustomerAddressSrv' "
        sql += "where "
        sql += "c.row_id > " + str(last_selection_row_id) + " and "
        # sql += "c.create_time < '" + end_selection_date_time + "' and "
        sql += "c.row_id <= " + str(last_export_id) + " and "
        sql += "c.close_time is not null and "
        sql += "("
        sql += "(c.entrance_escpoint like '118%' and c.contact_source_type='ivr' and c.release_type in ('release','transferedOutbound'" + sReleaseT + ") and c.contact_established_time is not null)"
        sql += "or "
        sql += "(c.entrance_escpoint like 'KS %' and c.contact_source_type='ivr' and c.release_type in ('release','transferedOutbound'" + sReleaseT + ") and c.contact_established_time is not null) "
        sql += "or "
        sql += "(c.contact_source_type='callback' and c.errand_id= '114' and c.release_type ='release' and c.feedback ='endContact' and c.target_domain='dynvackningcb') "
        sql += "or "
        sql += "(c.contact_source_type='callback' and c.errand_id= '114' and c.release_type ='systemDrop' and c.feedback ='deletedBySystem' and c.target_domain is null) "
        sql += ") "
        sql += "order by c.row_id "

        # just for testing MSSQL communication reason
        # sql = "select contact.contact_id as call_tag,"
        # sql += "contact.row_id as row_id,"
        # sql += "'A' as charged_part,"
        # sql += "CONVERT(VARCHAR(8),contact.create_time,112) as call_date "
        # sql += "from "
        # sql += "[CGINTERFACE_EXT].[dbo].[cg_hist_contact] as contact "
        # sql += "where "
        # sql += "contact.row_id in (2155431,1946997,1946974) "
        # sql += "order by contact.row_id"

        mssql_facade = list(self.dbs.values())[0]  # just for test
        db_conn_name = self.name  # "Name": "CGINTERFACE_EXT" # just for test
        mssql_facadeII = self.data_base_ace
        # return list(self.dbs.values())[0].select(sql) # old code
        try:
            sql_list_result = mssql_facadeII.select(sql)
        except Exception as e:
            # logging.critical("Select Sergel export records failed! SQL: " + sql, exc_info=True)
            # sql_list_result = None
            # raise Exception("Select Sergel export records failed! SQL: " + sql, e.args)
            raise Exception(e)

        return sql_list_result

    def generate_sergel_export(self, **kwargs):
        sql_result_list = []
        start_date = None
        end_date = None
        tariff_class = None
        operator_id = None
        deb = None
        cred = None
        group_by = None

        where = ""
        sql = ""

        params = kwargs
        if 'top' in params:
            sql = "select top (" + str(params['top']) + ") "
            sql += "xID,"
            sql += "xCreated,"
            sql += "xModified,"
            sql += "LastFileSeqNr,"
            sql += "LastRecSeqNr,"
            sql += "LastRowID "
            sql += "from "
            sql += "[Dynava_SE].[dbo].[SergelExport] "
            sql += "order by xID DESC"
        else:
            sql = "select "
            sql += "xID,"
            sql += "xCreated,"
            sql += "LastFileSeqNr,"
            sql += "LastRecSeqNr,"
            sql += "LastRowID,"
            sql += "SelectedRecs,"
            sql += "ImportedRecs,"
            sql += "ExportedRecs,"
            sql += "ErrorRecs,"
            sql += "AnoIsNull,"
            sql += "AddedSettleNo "
            sql += "from "
            sql += "[Dynava_SE].[dbo].[SergelExport] "
            sql += "order by xID DESC"

        # return list(self.dbs.values())[0].select(sql) # old code
        db_conn_name = self.name  # "Name": "CGINTERFACE_EXT" # just for test
        mssql_facadeII = self.data_base_sergel  # "Name": "Dynava_SE"
        try:
            sql_result_list = mssql_facadeII.select(sql)
        except Exception as e:
            raise Exception(e)

        return sql_result_list

    def insert_sergel_exp_row(self, **kwargs):
        result = 0
        start_date = None
        end_date = None
        tariff_class = None
        operator_id = None
        deb = None
        cred = None
        group_by = None
        sergel_exp_row = SergelExportRow()
        sergel_insert_row = SergelExportRow()

        for key, value in kwargs.items():
            if key == 'start_date':
                start_date = value
            elif key == 'end_date':
                end_date = value
            elif key == "tariff_class":
                tariff_class = value
            elif key == 'operator_id':
                operator_id = value
            elif key == 'deb':
                deb = value
            elif key == 'cred':
                cred = value
            elif key == 'group_by':
                group_by = value
            elif key == 'sergelExport':
                sergel_exp_row = value
            elif key == 'sergelInsert':
                sergel_insert_row = value

        where = ""
        sql = ""

        now = datetime.now()
        s1 = now.strftime("%Y-%m-%d %H:%M:%S")
        xCreated_date_time = now.strftime("%Y-%m-%d %H:%M:%S")  # "'2023-09-01 00:00:00.001'"

        sql = "insert into [Dynava_SE].[dbo].[SergelExport] ("
        sql += "xID,"
        sql += "xCreated,"
        sql += "xModified,"
        sql += "LastFileSeqNr,"
        sql += "LastRecSeqNr,"
        sql += "LastRowID,"
        sql += "SelectedRecs,"
        sql += "ImportedRecs,"
        sql += "ExportedRecs,"
        sql += "ErrorRecs,"
        sql += "AnoIsNull,"
        sql += "AddedSettleNo) "
        sql += "values ("
        sql += str(sergel_insert_row.xId) + ","
        sql += "'" + xCreated_date_time + "',"
        sql += "'" + xCreated_date_time + "',"
        sql += str(sergel_insert_row.Last_exp_file_seqNr) + ","
        sql += str(sergel_insert_row.Last_exp_rec_seqNr) + ","
        sql += str(sergel_insert_row.Last_row_id) + ","
        sql += str(sergel_insert_row.Selected_recs) + ","
        sql += str(sergel_insert_row.Imported_recs) + ","
        sql += str(sergel_insert_row.Exported_recs) + ","
        sql += str(sergel_insert_row.Error_recs) + ","
        sql += str(sergel_insert_row.A_no_is_null) + ","
        sql += str(sergel_insert_row.Added_settle_no) + ")"
        try:
            db_conn_name = self.name  # "Name": "CGINTERFACE_EXT" # just for test
            mssql_facadeII = self.data_base_sergel  # "Name": "Dynava_SE"
            result = mssql_facadeII.insert(sql)
        except Exception as e:
            # logging.critical("Could not create next Sergel export settings record! Export aborted, SQL: " + sql,
            #                 exc_info=True)
            raise Exception(e)
            result = -1

        return result


class CalloutsCalculation(CalculationLayer):

    def __init__(self, name):
        super().__init__(name)
        self.data_base_ace = None

    def setup(self, all_dbs, calc_config):
        db_name = calc_config['DBName']  # "DBName": "CGINTERFACE_EXT"
        db_ace = all_dbs[db_name]  # Database {name CGINTERFACE_EXT}
        self.dbs[db_name] = db_ace
        self.data_base_ace = db_ace

    def generate_data(self, **kwargs):
        period = kwargs.get('period')
        if not period:
            raise ValueError("Period must be specified")

        year = int(period[:4])
        month = int(period[4:])

        # Första dagen i den angivna månaden
        start_date = datetime(year, month, 1)
        # Första dagen i nästa månad
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)

        start_date_time = start_date.strftime("%Y-%m-%d 00:00:00.000")
        end_date_time = end_date.strftime("%Y-%m-%d 00:00:00.000")

        sql = "select case when udata.udata_value is not null then udata.udata_value else 'Kund saknas' end as Customer,"
        sql += "count(*) as CntCalls,"
        sql += "sum(DATEDIFF(ss,contact.contact_established_time,contact.close_time)) as HTSec,"
        sql += "sum(DATEDIFF(ss,contact.contact_established_time,contact.close_time))/count(*) as AHTsec "
        sql += "from "
        sql += "[CGINTERFACE_EXT].[dbo].[cg_hist_contact] as contact "
        sql += "left outer join [CGINTERFACE_EXT].[dbo].[cg_hist_udata] as udata on "
        sql += "udata.contact_id=contact.contact_id and udata.udata_key='dynkund' "
        sql += "where "
        sql += f"contact.create_time >= '{start_date_time}' and "
        sql += f"contact.create_time < '{end_date_time}' and "
        sql += "contact.contact_source_type='outbound' "
        sql += "group by udata.udata_value "
        sql += "order by udata.udata_value"

        mssql_facade = self.data_base_ace
        try:
            sql_list_result = mssql_facade.select(sql)
        except Exception as e:
            raise Exception(e)

        return sql_list_result

    def generate_mobile_fixed_calls_export(self, **kwargs):
        period = kwargs.get('period')
        if not period:
            raise ValueError("Period must be specified")

        year = int(period[:4])
        month = int(period[4:])

        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)

        start_date_time = start_date.strftime("%Y-%m-%d 00:00:00.000")
        end_date_time = end_date.strftime("%Y-%m-%d 00:00:00.000")

        sql = "select sum(mobilT) as mobilT,"
        sql += "sum(fastT) as fastT "
        sql += "from "
        sql += "(select contact.create_time,"
        sql += "ivr_udata.udata_value,"
        sql += "CASE WHEN udata.udata_value IS NOT NULL AND udata.udata_value LIKE '%467%' THEN 1 WHEN ivr_udata.udata_value IS NOT NULL AND ivr_udata.udata_value LIKE '+467%' THEN 1 ELSE 0 END as mobilT,"
        sql += "CASE WHEN udata.udata_value IS NOT NULL AND udata.udata_value LIKE '%467%' THEN 0 WHEN ivr_udata.udata_value IS NOT NULL AND ivr_udata.udata_value LIKE '+467%' THEN 0 ELSE 1 END as fastT "
        sql += "from "
        sql += "[CGINTERFACE_EXT].[dbo].[cg_hist_contact] as contact "
        sql += "left outer join [CGINTERFACE_EXT].[dbo].[cg_hist_agent_contact] as agent on "
        sql += "agent.contact_id = contact.contact_id "
        sql += "left join [CGINTERFACE_EXT].[dbo].[cg_hist_ivr_measuring_data] as ivr_data on "
        sql += "ivr_data.contact_id=contact.contact_id and point_id='192.30' "
        sql += "left join [CGINTERFACE_EXT].[dbo].[cg_hist_ivr_measuring_udata] as ivr_udata on "
        sql += "ivr_udata.uuid=ivr_data.uuid and ivr_udata.seq_no=2 "
        sql += "left join [CGINTERFACE_EXT].[dbo].[cg_hist_udata] as udata on "
        sql += "udata.contact_id=contact.contact_id and udata.udata_key='ivCustomerAddressSrv' "
        sql += "where "
        sql += "contact.row_id > 0 and "
        sql += f"contact.create_time >= '{start_date_time}' and "
        sql += f"contact.create_time < '{end_date_time}' and "
        sql += "contact.entrance_escpoint = '118400' and "
        sql += "contact.contact_source_type = 'ivr' and "
        sql += "contact.release_type in ('release','transferedOutbound')"
        sql += ") as sub"

        mssql_facade = self.data_base_ace
        try:
            sql_result_list = mssql_facade.select(sql)
        except Exception as e:
            raise Exception(e)

        return sql_result_list

    def generate_manual_sms_export(self, **kwargs):
        period = kwargs.get('period')
        if not period:
            raise ValueError("Period must be specified")

        year = int(period[:4])
        month = int(period[4:])

        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)

        start_date_time = start_date.strftime("%Y-%m-%d 00:00:00.000")
        end_date_time = end_date.strftime("%Y-%m-%d 00:00:00.000")

        sql = "select [Service], "
        sql += "count(*) as CntCalls,"
        sql += "sum(duration)/count(*) as AHT "
        sql += "from "
        sql += "(select udata_value as [service],"
        sql += "DATEDIFF(ss,contact.contact_established_time,contact.close_time) as duration "
        sql += "from "
        sql += "[CGINTERFACE_EXT].[dbo].[cg_hist_contact] as contact "
        sql += "left outer join [CGINTERFACE_EXT].[dbo].[cg_hist_udata] udata on "
        sql += "udata.contact_id =contact.contact_id and udata.udata_key='workItemSource' "
        sql += "where "
        sql += f"contact.create_time >= '{start_date_time}' and "
        sql += f"contact.create_time < '{end_date_time}' and "
        sql += "contact.source_address='WI_AQA' and "
        sql += "contact.contact_source_type='emailserver' "
        sql += ") as sub "
        sql += "group by [service]"

        mssql_facade = self.data_base_ace
        try:
            sql_result_list = mssql_facade.select(sql)
        except Exception as e:
            raise Exception(e)

        return sql_result_list

    def generate_servey_export(self, **kwargs):
        period = kwargs.get('period')
        if not period:
            raise ValueError("Period must be specified")

        year = int(period[:4])
        month = int(period[4:])

        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)

        start_date_time = start_date.strftime("%Y-%m-%d 00:00:00.000")
        end_date_time = end_date.strftime("%Y-%m-%d 00:00:00.000")

        sql = "SELECT udata.udata_value as [Service],"
        sql += "max(contact.entrance_escpoint) as Escpoint, "
        sql += "count(*) as CntCalls "
        sql += "from "
        sql += "[CGINTERFACE_EXT].[dbo].[cg_hist_contact] as contact "
        sql += "left outer join [cg_hist_udata] as udata on  "
        sql += "udata.contact_id = contact.contact_id and udata.udata_key = 'surveyId' "
        sql += "where "
        sql += f"contact.contact_established_time >= '{start_date_time}' and "
        sql += f"contact.contact_established_time < '{end_date_time}' and "
        sql += "udata.udata_value is not null "
        sql += "group by udata.udata_value "
        sql += "order by udata.udata_value"

        mssql_facade = self.data_base_ace
        try:
            sql_result_list = mssql_facade.select(sql)
        except Exception as e:
            raise Exception(e)

        return sql_result_list

    def generate_company_export(self, **kwargs):
        period = kwargs.get('period')
        company = kwargs.get('company')
        if not period or not company:
            raise ValueError("Period and company must be specified")

        year = int(period[:4])
        month = int(period[4:])

        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)

        start_date_time = start_date.strftime("%Y-%m-%d 00:00:00.000")
        end_date_time = end_date.strftime("%Y-%m-%d 00:00:00.000")

        sql = "SELECT contact.contact_id AS ServiceId, "
        sql += "contact.entrance_escpoint AS Company, "
        sql += "CONVERT(VARCHAR(23), MIN(contact.create_time), 120) AS IncomingTime, "
        sql += "CONVERT(VARCHAR(23), MIN(contact.contact_established_time), 120) AS AnsweredTime, "
        sql += "CONVERT(VARCHAR(23), MIN(stat.stop_time), 120) AS FinnishedTime, "
        sql += "CASE WHEN MIN(adm.set_value_gui_desc) IS NOT NULL THEN MIN(adm.set_value_gui_desc) ELSE 'Ej registerad' END AS Category, "
        sql += "CASE WHEN MIN(udata2.udata_value) IS NOT NULL THEN MIN(udata2.udata_value) ELSE '-' END AS COMMENT, "
        sql += "COALESCE(MIN(agent.first_name) + ' ' + MIN(agent.last_name), MIN(stat.agent_name)) AS Agent_name, "
        sql += "MIN(contact.create_time) "
        sql += "FROM [CGINTERFACE_EXT].[dbo].[cg_hist_contact] AS contact "
        sql += "LEFT OUTER JOIN [CGINTERFACE_EXT].[dbo].[cg_hist_udata] AS udata ON udata.contact_id = contact.contact_id AND udata.udata_key = 'outcome' "
        sql += "LEFT OUTER JOIN [CGINTERFACE_EXT].[dbo].[cg_adm_value_set] AS adm ON adm.set_value = udata.udata_value "
        sql += "LEFT OUTER JOIN [CGINTERFACE_EXT].[dbo].[cg_hist_udata] udata2 ON udata2.contact_id = contact.contact_id AND udata2.udata_key = 'comment' "
        sql += "LEFT OUTER JOIN [CGINTERFACE_EXT].[dbo].[cg_hist_agent_status] AS stat ON stat.contact_id = contact.contact_id AND stat.agent_status = 'wrapup' "
        sql += "LEFT OUTER JOIN [CGINTERFACE_EXT].[dbo].[cg_adm_agent] AS agent ON agent.agent_name = stat.agent_name "
        sql += "WHERE "
        sql += f"contact.create_time >= '{start_date_time}' AND "
        sql += f"contact.create_time < '{end_date_time}' AND "
        sql += f"contact.entrance_escpoint = '{company}' AND "
        sql += "contact.contact_source_type = 'ivr' AND "
        sql += "contact.contact_established_time IS NOT NULL "
        sql += "GROUP BY contact.contact_id, contact.entrance_escpoint "
        sql += "ORDER BY MIN(contact.create_time)"

        mssql_facade = self.data_base_ace
        try:
            sql_result_list = mssql_facade.select(sql)
        except Exception as e:
            raise Exception(e)

        return sql_result_list


class Availability(CalculationLayer):

    def __init__(self, name):
        super().__init__(name)
        self.data_base_CGINTERFACE_EXT = None
        self.data_base_SNAPS = None
        self.test = False
        self.test_now = None

    def setup(self, all_dbs, calc_config):
        db_name = calc_config['DBName']  # "DBName": "CGINTERFACE_EXT"
        db_CGINTERFACE_EXT = all_dbs[db_name]  # Database {name CGINTERFACE_EXT}
        # self.dbs[calc_config['DBName']] = all_dbs[calc_config['DBName']]
        self.dbs[db_name] = db_CGINTERFACE_EXT
        self.data_base_CGINTERFACE_EXT = db_CGINTERFACE_EXT
        db_SNAPS = all_dbs["SNAPS"]
        self.data_base_SNAPS = db_SNAPS
        if "Test" in calc_config:
            self.test = calc_config['Test']
            if "TestNow" in calc_config:
                self.test_now = datetime.strptime(calc_config['TestNow'], '%Y-%m-%d %H:%M:%S')

    def generate_data(self, **kwargs):
        start_date = None
        end_date = None
        user_id = None
        for key, value in kwargs.items():
            if key == 'start_date_time':
                start_date_time = value
            elif key == 'end_date_time':
                end_date_time = value
            elif key == 'userid':
                user_id = value

        begin_selection_date_time = start_date_time  # "'2024-03-04 00:00:00.000'"
        end_selection_date_time = end_date_time  # "'2024-03-05 23:59:59.000'"
        # user_id = "'ADHE01'"
        # class datetime.timedelta(days=10, seconds=40, microseconds=10, milliseconds=60, minutes=10, hours=4, weeks=8)

        sql = "select upper(cast(agent_name as varchar(6))) as UserId,"
        sql += "start_time as Starttime,"
        sql += "stop_time as Endtime,"
        sql += "Agent_status,"
        sql += "Custom_worklevel_name as CustomWorklevelName,"
        sql += "DATEDIFF(ss, start_time, stop_time) as ht,"
        sql += "case when ast.contact_id is not null and "
        sql += "c.ringing_time is not null and c.contact_established_time is not null "
        sql += "then DATEDIFF(ss, c.ringing_time, c.contact_established_time) else 0 end as rt,"
        sql += "case when agent_status = 'onCall' then 55 "
        sql += "when agent_status = 'wrapup' then 88 "
        sql += "when agent_status = 'paused' then 51 "
        sql += "when agent_status = 'ready' then "
        sql += "case when custom_worklevel_name = 'lunch' then 99 else 52 end end as cp,"
        sql += "convert(varchar, start_time, 23) as Datum "
        sql += "from "
        sql += "[CGINTERFACE_EXT].dbo.cg_hist_agent_status as ast left outer join [CGINTERFACE_EXT].dbo.cg_hist_contact as c on ast.contact_id = c.contact_id "
        sql += "where "
        sql += "start_time >= '" + begin_selection_date_time + "' and "
        sql += "start_time < '" + end_selection_date_time + "' "
        if user_id is not None:
            sql += "and agent_name in (" + user_id + ") "
        sql += "order by start_time"

        mssql_facade = list(self.dbs.values())[0]  # just for test
        db_conn_name = self.name  # "Name": "CGINTERFACE_EXT" # just for test
        mssql_facadeII = self.data_base_CGINTERFACE_EXT
        # return list(self.dbs.values())[0].select(sql) # old code
        try:
            sql_list_result = mssql_facadeII.select(sql)
        except Exception as e:
            # logging.critical("Select Sergel export records failed! SQL: " + sql, exc_info=True)
            # sql_list_result = None
            # raise Exception("Select Sergel export records failed! SQL: " + sql, e.args)
            raise Exception(e)

        return sql_list_result

    def generate_schedule_data(self, **kwargs):
        sql_result_list = []
        start_date = None
        end_date = None
        user_id = None
        for key, value in kwargs.items():
            if key == 'start_date_time':
                start_date_time = value
            elif key == 'end_date_time':
                end_date_time = value
            elif key == 'userid':
                user_id = value

        begin_selection_date_time = start_date_time  # "'2024-03-04 00:00:00.001'"
        end_selection_date_time = end_date_time  # "'2024-03-05 23:59:59.999'"
        # user_id = "'ADHE01'"

        sql = "select ID,"
        sql += "DWgroup,"
        sql += "Firstname,"
        sql += "Lastname,"
        sql += "UserId,"
        sql += "Social_Security_No,"
        sql += "Supervisor,"
        sql += "[Type] as OrigType,"
        sql += "[Type],"
        sql += "[Event],"
        sql += "Starttime,"
        sql += "Endtime,"
        sql += "Org,"
        sql += "Inserted,"
        sql += "[Name],"
        sql += "Loneart"
        sql += "from Sal_ShiftviewII "
        sql += "where "
        sql += "starttime >= '" + begin_selection_date_time + "' and "
        sql += "starttime < '" + end_selection_date_time + "' "
        if (user_id is not None):
            sql += "and Userid in (" + user_id + ") "
        sql += "and OrigType not in ('Kval OB', 'Enkel OB') "
        sql += "and Detailedtype not in ('Skriftlig NRI','Kompetensutv') "
        sql += "order by "
        sql += "Userid,starttime, Type"

        sql = "select 0 as ID,"
        sql += "DWgroup,"
        sql += "Firstname,"
        sql += "Lastname,"
        sql += "UserId,"
        sql += "Social_Security_No,"
        sql += "Supervisor,"
        sql += "[Type] as OrigType,"
        sql += "[Type],"
        sql += "Detailedtype as Event,"
        sql += "Starttime,"
        sql += "Endtime,"
        sql += "Org,"
        sql += "Inserted,"
        sql += "[Name],"
        sql += "Loneart "
        sql += "from Sal_Shiftview "
        sql += "where "
        sql += "starttime >= '" + begin_selection_date_time + "' and "
        sql += "starttime < '" + end_selection_date_time + "' "
        if (user_id is not None):
            sql += "and Userid in (" + user_id + ") "
        sql += "and Type not in ('Kval OB', 'Enkel OB') "
        sql += "and Detailedtype not in ('Skriftlig NRI','Kompetensutv') "
        sql += "order by "
        sql += "Userid,starttime,Type"

        db_conn_name = self.name  # "Name": "CGINTERFACE_EXT" # just for test
        mssql_facadeII = self.data_base_SNAPS  # "Name": "SNAPS"
        try:
            sql_result_list = mssql_facadeII.select(sql)
        except Exception as e:
            raise Exception(e)

        return sql_result_list

    def generate_schedule_data_Filter_Away_Overlaps(self, **kwargs):
        start_date_time = None
        end_date_time = None
        user_id = None
        for key, value in kwargs.items():
            if key == 'start_date_time':
                start_date_time = value
            elif key == 'end_date_time':
                end_date_time = value
            elif key == 'userid':
                user_id = value

        begin_selection_date_time = start_date_time  # "'2024-03-04 00:00:00.001'"
        end_selection_date_time = end_date_time  # "'2024-03-05 23:59:59.999'"

        sql = ""
        sql += "WITH ShiftEvents AS ("
        sql += " SELECT"
        sql += " 0 AS ID,"
        sql += " sv.DWgroup,"
        sql += " sv.Firstname,"
        sql += " sv.Lastname,"
        sql += " sv.UserId,"
        sql += " sv.Social_Security_No,"
        sql += " sv.Supervisor,"
        sql += " sv.[Type] AS OrigType,"
        sql += " sv.[Type],"
        sql += " sv.Detailedtype AS Event,"
        sql += " sv.Starttime,"
        sql += " sv.Endtime,"
        sql += " sv.Org,"
        sql += " sv.Inserted,"
        sql += " sv.[Name],"
        sql += " sv.Loneart"
        sql += " FROM SNAPS.dbo.sal_shiftview sv"
        sql += f" WHERE sv.[Type] = 'Shift'"
        sql += f" AND sv.starttime >= '{begin_selection_date_time}'"
        sql += f" AND sv.starttime < '{end_selection_date_time}'),"

        sql += " FilteredShifts AS ("
        sql += " SELECT se.*"
        sql += " FROM ShiftEvents se"
        sql += " WHERE NOT EXISTS ("
        sql += "    SELECT 1"
        sql += "    FROM SNAPS.dbo.sal_shiftview sv"
        sql += "    WHERE sv.UserId = se.UserId"
        sql += "    AND sv.Starttime = se.Starttime"
        sql += "    AND sv.Endtime = se.Endtime"
        sql += "    AND sv.[Type] <> 'Shift'"
        sql += " AND sv.Detailedtype NOT IN ("
        sql += "'OB 1 - Kväll', 'OB 3 - Helg','OB 2 - Natt', 'Kval OB', 'LH-kompP', "
        sql += "'Enkel OB', 'Förhöjt OB', 'Mertid i pengar', "
        sql += "'Övertid i pengar', 'Övertid i pengar kval', 'Alla Teknikfel'"
        sql += ")"
        sql += ")"
        sql += "),"
        sql += " RastPausEvents AS ("
        sql += " SELECT"
        sql += " 0 AS ID,"
        sql += " sv.DWgroup,"
        sql += " sv.Firstname,"
        sql += " sv.Lastname,"
        sql += " sv.UserId,"
        sql += " sv.Social_Security_No,"
        sql += " sv.Supervisor,"
        sql += " 'Event' AS OrigType,"
        sql += " 'Event' AS [Type],"
        sql += " CASE"
        sql += "    WHEN sv.Detailedtype = 'Alla Teknikfel' AND EXISTS ("
        sql += "             SELECT 1"
        sql += "             FROM SNAPS.dbo.sal_shiftview sv_innershiftview"
        sql += "             WHERE sv_innershiftview.Starttime = sv.Starttime"
        sql += "             AND sv_innershiftview.Endtime = sv.Endtime"
        sql += "             AND sv_innershiftview.UserId = sv.UserId"
        sql += "         ) THEN 'Alla Teknikfel' + ' / Skift'"
        sql += "    ELSE '' + sv.Detailedtype"
        sql += " END AS Event,"
        sql += " sv.Starttime,"
        sql += " sv.Endtime,"
        sql += " sv.Org,"
        sql += " sv.Inserted,"
        sql += " sv.[Name],"
        sql += " sv.Loneart"
        sql += " FROM SNAPS.dbo.sal_shiftview sv"
        sql += " WHERE ("
        sql += "     sv.Detailedtype IN ('Rast', 'Paus', 'Skriftlig NRI', 'Mentor 118', 'LH-kompP', 'Kompetensutv', 'Övertid i pengar kval', 'Övertid i pengar', 'Mertid i pengar', 'Alla Teknikfel', 'Coachsamtal', 'Ledningsförstärkn', 'Teammöte')"
        sql += "     OR ("
        sql += "         sv.Detailedtype = 'Alla Teknikfel'"
        sql += "         AND ("
        sql += "             SELECT COUNT(*)"
        sql += "             FROM SNAPS.dbo.sal_shiftview sv_inner"
        sql += "             WHERE sv_inner.Starttime = sv.Starttime"
        sql += "             AND sv_inner.Endtime = sv.Endtime"
        sql += "             AND sv_inner.UserId = sv.UserId"
        sql += "             AND sv_inner.Detailedtype IN ('Paus', 'Rast')"
        sql += "         ) = 0"
        sql += "     )"
        sql += " ) "
        sql += f" AND sv.starttime >= '{begin_selection_date_time}'"
        sql += f" AND sv.starttime < '{end_selection_date_time}'"
        sql += " ) "

        sql += " SELECT *"
        sql += " FROM FilteredShifts"
        sql += " UNION ALL"
        sql += " SELECT *"
        sql += " FROM RastPausEvents"
        sql += " ORDER BY UserId, Starttime, Event;"

        db_conn_name = self.name  # "Name": "CGINTERFACE_EXT" # just for test
        mssql_facadeII = self.data_base_SNAPS  # "Name": "SNAPS"
        try:
            sql_result_list = mssql_facadeII.select(sql)
        except Exception as e:
            raise Exception(e)

        return sql_result_list


class Availability(CalculationLayer):

    def __init__(self, name):
        super().__init__(name)
        self.data_base_CGINTERFACE_EXT = None
        self.data_base_SNAPS = None
        self.test = False
        self.test_now = None

    def setup(self, all_dbs, calc_config):
        db_name = calc_config['DBName']  # "DBName": "CGINTERFACE_EXT"
        db_CGINTERFACE_EXT = all_dbs[db_name]  # Database {name CGINTERFACE_EXT}
        # self.dbs[calc_config['DBName']] = all_dbs[calc_config['DBName']]
        self.dbs[db_name] = db_CGINTERFACE_EXT
        self.data_base_CGINTERFACE_EXT = db_CGINTERFACE_EXT
        db_SNAPS = all_dbs["SNAPS"]
        self.data_base_SNAPS = db_SNAPS
        if "Test" in calc_config:
            self.test = calc_config['Test']
            if "TestNow" in calc_config:
                self.test_now = datetime.strptime(calc_config['TestNow'], '%Y-%m-%d %H:%M:%S')

    def generate_data(self, **kwargs):
        start_date = None
        end_date = None
        user_id = None
        for key, value in kwargs.items():
            if key == 'start_date_time':
                start_date_time = value
            elif key == 'end_date_time':
                end_date_time = value
            elif key == 'userid':
                user_id = value

        begin_selection_date_time = start_date_time  # "'2024-03-04 00:00:00.000'"
        end_selection_date_time = end_date_time  # "'2024-03-05 23:59:59.000'"
        # user_id = "'ADHE01'"
        # class datetime.timedelta(days=10, seconds=40, microseconds=10, milliseconds=60, minutes=10, hours=4, weeks=8)

        sql = "select upper(cast(agent_name as varchar(6))) as UserId,"
        sql += "start_time as Starttime,"
        sql += "stop_time as Endtime,"
        sql += "Agent_status,"
        sql += "Custom_worklevel_name as CustomWorklevelName,"
        sql += "DATEDIFF(ss, start_time, stop_time) as ht,"
        sql += "case when ast.contact_id is not null and "
        sql += "c.ringing_time is not null and c.contact_established_time is not null "
        sql += "then DATEDIFF(ss, c.ringing_time, c.contact_established_time) else 0 end as rt,"
        sql += "case when agent_status = 'onCall' then 55 "
        sql += "when agent_status = 'wrapup' then 88 "
        sql += "when agent_status = 'paused' then 51 "
        sql += "when agent_status = 'ready' then "
        sql += "case when custom_worklevel_name = 'lunch' then 99 else 52 end end as cp,"
        sql += "convert(varchar, start_time, 23) as Datum "
        sql += "from "
        sql += "cg_hist_agent_status as ast left outer join cg_hist_contact as c on ast.contact_id = c.contact_id "
        sql += "where "
        sql += "start_time >= '" + begin_selection_date_time + "' and "
        sql += "start_time < '" + end_selection_date_time + "' "
        if user_id is not None:
            sql += "and agent_name in (" + user_id + ") "
        sql += "order by start_time"

        mssql_facade = list(self.dbs.values())[0]  # just for test
        db_conn_name = self.name  # "Name": "CGINTERFACE_EXT" # just for test
        mssql_facadeII = self.data_base_CGINTERFACE_EXT
        # return list(self.dbs.values())[0].select(sql) # old code
        try:
            sql_list_result = mssql_facadeII.select(sql)
        except Exception as e:
            # logging.critical("Select Sergel export records failed! SQL: " + sql, exc_info=True)
            # sql_list_result = None
            # raise Exception("Select Sergel export records failed! SQL: " + sql, e.args)
            raise Exception(e)

        return sql_list_result

    def generate_schedule_data(self, **kwargs):
        sql_result_list = []
        start_date = None
        end_date = None
        user_id = None
        for key, value in kwargs.items():
            if key == 'start_date_time':
                start_date_time = value
            elif key == 'end_date_time':
                end_date_time = value
            elif key == 'userid':
                user_id = value

        begin_selection_date_time = start_date_time  # "'2024-03-04 00:00:00.001'"
        end_selection_date_time = end_date_time  # "'2024-03-05 23:59:59.999'"
        # user_id = "'ADHE01'"

        sql = "select ID,"
        sql += "DWgroup,"
        sql += "Firstname,"
        sql += "Lastname,"
        sql += "UserId,"
        sql += "Social_Security_No,"
        sql += "Supervisor,"
        sql += "[Type] as OrigType,"
        sql += "[Type],"
        sql += "[Event],"
        sql += "Starttime,"
        sql += "Endtime,"
        sql += "Org,"
        sql += "Inserted,"
        sql += "[Name],"
        sql += "Loneart"
        sql += "from Sal_ShiftviewII "
        sql += "where "
        sql += "starttime >= '" + begin_selection_date_time + "' and "
        sql += "starttime < '" + end_selection_date_time + "' "
        if (user_id is not None):
            sql += "and Userid in (" + user_id + ") "
        sql += "and OrigType not in ('Kval OB', 'Enkel OB') "
        sql += "and Detailedtype not in ('Skriftlig NRI','Kompetensutv') "
        sql += "order by "
        sql += "Userid,starttime, Type"

        sql = "select 0 as ID,"
        sql += "DWgroup,"
        sql += "Firstname,"
        sql += "Lastname,"
        sql += "UserId,"
        sql += "Social_Security_No,"
        sql += "Supervisor,"
        sql += "[Type] as OrigType,"
        sql += "[Type],"
        sql += "Detailedtype as Event,"
        sql += "Starttime,"
        sql += "Endtime,"
        sql += "Org,"
        sql += "Inserted,"
        sql += "[Name],"
        sql += "Loneart "
        sql += "from Sal_Shiftview "
        sql += "where "
        sql += "starttime >= '" + begin_selection_date_time + "' and "
        sql += "starttime < '" + end_selection_date_time + "' "
        if (user_id is not None):
            sql += "and Userid in (" + user_id + ") "
        sql += "and Type not in ('Kval OB', 'Enkel OB') "
        sql += "and Detailedtype not in ('Skriftlig NRI','Kompetensutv') "
        sql += "order by "
        sql += "Userid,starttime,Type"

        db_conn_name = self.name  # "Name": "CGINTERFACE_EXT" # just for test
        mssql_facadeII = self.data_base_SNAPS  # "Name": "SNAPS"
        try:
            sql_result_list = mssql_facadeII.select(sql)
        except Exception as e:
            raise Exception(e)

        return sql_result_list
