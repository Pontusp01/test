from core import CalculationLayer


class AggregatedData(CalculationLayer):
    def setup(self, dbs, config):
        self.dbs[config['DBName']] = dbs[config['DBName']]

    def generate_data(self, period, comp_code, promis_id, group_by):

        sql = "SELECT PromisId, " \
              "round(SUM(BelTot)/100000, 2) as belopp, " \
              "SUM(QtyTrn) as Antalsamtal, " \
              "sum(QtySec) as sekunder " \
              "FROM aggregated_data.aggregated_data WHERE " \
              "Period = " + str(period)
        if comp_code:
            sql += " AND CompCode in (" + comp_code + ")"

        if promis_id:
            sql += "AND PromisId in (" + promis_id + ")"

        if group_by:
            sql += " GROUP BY " + group_by

        return list(self.dbs.values())[0].select(sql)
