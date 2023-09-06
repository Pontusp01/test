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
            sql += " AND CompCode in ('" + comp_code + "')"

        if promis_id:
            t = ",".join([str(elem) for elem in promis_id])
            sql += "AND PromisId in (" + t + ")"

        if group_by:
            sql += " GROUP BY " + group_by

        return list(self.dbs.values())[0].select(sql)
