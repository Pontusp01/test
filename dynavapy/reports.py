
import xlsxwriter
from datetime import datetime
from dateutil.relativedelta import relativedelta
from core import ReportLayer
import logging


class TeleiSpecReport(ReportLayer):

    def __init__(self, name):
        super().__init__(name)
        self.promis_ids_1 = [800260, 800261, 800262, 800263, 800268, 800269, 800270]
        self.promis_ids_2 = [800800, 800801]
        self.promis_ids_3 = [800809]
        self.output_path = None
        self.promis_data = None
        self.parameters = [{'name': 'period'}]

    def setup(self, calculations, config):
        super().setup(calculations, config)
        self.output_path = config['OutputPath']
        self.promis_data = config['PromisData']

    def process(self, **kwargs):
        params = kwargs

        if not params.get('period'):
            d = datetime.today() - relativedelta(months=1)
            period = d.strftime("%Y%m")
        else:
            period = params['period']

        file_name = self.output_path + "/TeleiSpec" + period + ".xlsx"

        logging.info("Writing %s...", file_name)

        workbook = xlsxwriter.Workbook(file_name)
        worksheet = workbook.add_worksheet()
        worksheet.write(0, 0, "118800 sms " + period)

        worksheet.write(1, 0, "Tjänst")
        worksheet.write(1, 1, "CompCode")
        worksheet.write(1, 2, "Artikel deb.")
        worksheet.write(1, 3, "Text på artikel")
        worksheet.write(1, 4, "Antal")
        worksheet.write(1, 5, "@pris")
        worksheet.write(1, 6, "Belopp")

        params['promis_id'] = self.promis_ids_1
        params['comp_code'] = 'TELEI'
        params['group_by'] = "PromisId"
        params['period'] = period
        data = self.calculation.generate_data(**params)

        row = 2
        for r in data:
            # fill in text first
            if row % 2 == 0:
                worksheet.write(row, 0, "118800 SMS AQA")
            else:
                worksheet.write(row, 0, "118800 SMS Auto")

            worksheet.write(row, 1, "Telei")
            promis_id = r['PromisId']
            pdata = self.promis_data[str(promis_id)]
            price = pdata['price']
            antalSamtal = r['Antalsamtal']
            belopp = r['belopp']
            belopp = round(float(antalSamtal) * price)
            worksheet.write(row, 2, pdata['article'])
            worksheet.write(row, 3, pdata['text'])
            worksheet.write(row, 5, pdata['price'])
            worksheet.write(row, 4, r['Antalsamtal'])
            worksheet.write(row, 6, belopp)
            row += 1

        row += 2

        worksheet.write(row, 0, "118800 voice " + period)
        row += 1
        worksheet.write(row, 0, "Tjänst")
        worksheet.write(row, 1, "CompCode")
        worksheet.write(row, 2, "Artikel deb.")
        worksheet.write(row, 3, "Text på artikel")
        worksheet.write(row, 4, "Antal")
        worksheet.write(row, 5, "@pris")
        worksheet.write(row, 6, "Belopp")

        params['promis_id'] = self.promis_ids_2
        params['comp_code'] = 'TELEI'
        params['group_by'] = "PromisId"
        params['period'] = period
        data = self.calculation.generate_data(**params)

        row += 1
        for r in data:
            promis_id = r['PromisId']
            belopp = r['belopp']
            antalSamtal = r['Antalsamtal']
            pdata = self.promis_data[str(promis_id)]
            price = None
            if pdata:
                worksheet.write(row, 0, pdata['text'])
                price = pdata['price']
                belopp = round(float(antalSamtal) * price)

            worksheet.write(row, 1, 'Telei')
            worksheet.write(row, 2, pdata['article'])
            if promis_id == '800800':
                worksheet.write(row, 3, "118800 nummer upplysning")
            elif promis_id == '800801':
                worksheet.write(row, 3, "118801 nummer upplysning")
            worksheet.write(row, 4, antalSamtal)
            worksheet.write(row, 5, price)
            worksheet.write(row, 6, belopp)
            row += 1

        row += 2
        worksheet.write(row, 0, "118800 Kundtjänst " + period)
        row += 1
        worksheet.write(row, 0, "Tjänst")
        worksheet.write(row, 1, "CompCode")
        worksheet.write(row, 2, "Artikel deb.")
        worksheet.write(row, 3, "Text på artikel")
        worksheet.write(row, 4, "Antal")
        worksheet.write(row, 5, "@pris")
        worksheet.write(row, 6, "Belopp")

        params['promis_id'] = self.promis_ids_3
        params['comp_code'] = 'TELEI'
        params['group_by'] = "PromisId"
        params['period'] = period
        data = self.calculation.generate_data(**params)

        row += 1
        for r in data:
            belopp = r['belopp']
            promis_id = r['PromisId']
            pdata = self.promis_data[str(promis_id)]
            price = pdata['price']

            antalSamtal = r['Antalsamtal']
            worksheet.write(row, 0, "118800 kundtjänst")
            worksheet.write(row, 1, "Telei")
            worksheet.write(row, 2, pdata['article'])
            worksheet.write(row, 3, pdata['text'])
            worksheet.write(row, 4, antalSamtal)
            worksheet.write(row, 5, price)
            belopp = round(float(antalSamtal)*price)
            worksheet.write(row, 6, belopp)


        """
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
        """
        workbook.close()
        logging.info("Workbook written")