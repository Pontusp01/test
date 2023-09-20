from core import CalculationLayer
from core import DBFacade
import logging


class AggregateMockDB(DBFacade):
    def __init__(self, host, user, password, database, name):
        super().__init__(host, user, password, database, name)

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

        sql += "count(deb or cred) as antalSms FROM ebs_cdr.ebs_cdr "

        where = "WHERE (deb or cred)='D' "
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




