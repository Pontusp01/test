
from core import ReportLayer


class TeleiSpecReport(ReportLayer):

    def __init__(self, name):
        super().__init__(name)
        self.promis_ids_1 = [800260, 800261, 800262, 800263, 800268, 800269, 800270]
        self.promis_ids_2 = [800800, 800801]
        self.promis_ids_3 = [800809]

    def setup(self, calculations, config):
        super().setup(calculations, config)

    def process(self, **kwargs):
        params = kwargs

        params['promis_id'] = self.promis_ids_1
        params['group_by'] = "PromisId"
        data = self.calculation.generate_data(**params)

        print(data)
        print()

        params['promis_id'] = self.promis_ids_2
        params['group_by'] = "PromisId"
        data = self.calculation.generate_data(**params)

        print(data)
        print()

        params['promis_id'] = self.promis_ids_3
        params['group_by'] = "PromisId"
        data = self.calculation.generate_data(**params)

        print(data)
        print()
