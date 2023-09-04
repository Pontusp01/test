from core import CalculationLayer


class AggregatedData(CalculationLayer):
    def setup(self, dbs, config):
        self.dbs[config['DBName']] = dbs[config['DBName']]

    def generate_data(self, period, comp_code, promis_id):

        sql = "SELECT PromisId, " \
              "round(SUM(BelTot)/100000, 2) as belopp, " \
              "SUM(QtyTrn) as Antalsamtal, " \
              "sum(QtySec) as sekunder " \
              "FROM aggregated_data.aggregated_data WHERE " \
              "Period = " + str(period) + " AND " \
              "CompCode in (" + comp_code

        return list(self.dbs.values())[0].select(sql)
