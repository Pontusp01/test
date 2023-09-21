
import xlsxwriter
from datetime import datetime
from dateutil.relativedelta import relativedelta
from core import ReportLayer
from core import ConfigurationError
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
        self.promis_data = self.private_data['PromisData']

    def process(self, **kwargs):
        params = kwargs

        if not params.get('period'):
            d = datetime.today() - relativedelta(months=1)
            period = d.strftime("%Y%m")
        else:
            period = params['period']

        price_list = self.find_price_list(int(period))
        if not price_list:
            logging.warning('No pricelist found for period %s, aborting report!', period)
            m = "No pricelist found for period {}".format(period)
            raise ConfigurationError(-10, m)

        logging.info("Using price list having start period %s for period %s", price_list['StartPeriod'], period)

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
        params['comp_code'] = ['TELEI']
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
            if str(promis_id) in price_list['Prices']:
                price = price_list['Prices'][str(promis_id)]
            else:
                logging.warning("Price info missing for promis %s", promis_id)
                m = "Missing price info for promis {}".format(promis_id)
                raise ConfigurationError(-11, m)

            antalSamtal = r['Antalsamtal']
            belopp = r['belopp']
            belopp = round(float(antalSamtal) * price)
            worksheet.write(row, 2, pdata['article'])
            worksheet.write(row, 3, pdata['text'])
            worksheet.write(row, 5, price)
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
        params['comp_code'] = ['TELEI']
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
                if str(promis_id) in price_list['Prices']:
                    price = price_list['Prices'][str(promis_id)]
                else:
                    logging.warning("Price info missing for promis %s", promis_id)
                    m = "Missing price info for promis {}".format(promis_id)
                    raise ConfigurationError(-11, m)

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
        params['comp_code'] = ['TELEI']
        params['group_by'] = "PromisId"
        params['period'] = period
        data = self.calculation.generate_data(**params)

        row += 1
        for r in data:
            belopp = r['belopp']
            promis_id = r['PromisId']
            pdata = self.promis_data[str(promis_id)]
            if str(promis_id) in price_list['Prices']:
                price = price_list['Prices'][str(promis_id)]
            else:
                logging.warning("Price info missing for promis %s", promis_id)
                m = "Missing price info for promis {}".format(promis_id)
                raise ConfigurationError(-11, m)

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


class ValitiveReport(ReportLayer):

    def __init__(self, name):
        super().__init__(name)
        self.comp_codes = ['AHHAA','AHHAV','AHHA1','AHHA2','AHHAQ']
        self.output_path = None
        self.promis_data = None
        self.parameters = [{'name': 'period'}]

    def setup(self, calculations, config):
        super().setup(calculations, config)
        self.output_path = config['OutputPath']
        self.promis_data = self.private_data['PromisData']

    def process(self, **kwargs):
        params = kwargs

        if not params.get('period'):
            d = datetime.today() - relativedelta(months=1)
            period = d.strftime("%Y%m")
        else:
            period = params['period']

        price_list = self.find_price_list(int(period))
        if not price_list:
            logging.warning('No pricelist found for period %s, aborting report!', period)
            m = "No pricelist found for period {}".format(period)
            raise ConfigurationError(-10, m)

        logging.info("Using price list having start period %s for period %s", price_list['StartPeriod'], period)

        file_name = self.output_path + "/faktureringValitiveFlarda" + period + ".xlsx"

        logging.info("Writing %s...", file_name)

        workbook = xlsxwriter.Workbook(file_name)
        worksheet = workbook.add_worksheet()
        worksheet.write(0, 0, "Sammanfattning Valitive/Flärda " + period)

        worksheet.write(1, 0, "Kundnr")
        worksheet.write(1, 1, "Kundnr(T)")
        worksheet.write(1, 2, "Artikel")
        worksheet.write(1, 3, "Artikel(T)")
        worksheet.write(1, 4, "Period")
        worksheet.write(1, 5, "Totalt Belopp")
        worksheet.write(1, 6, "Promis")
        worksheet.write(1, 7, "Promis(T)")
        worksheet.write(1, 8, "Antal")
        worksheet.write(1, 9, "@pris")
        worksheet.write(1, 10, "inkl.moms")

        num_format = workbook.add_format({'num_format': '#,##0.00'})

        params['comp_code'] = self.comp_codes
        params['group_by'] = "CompCode, PromisId, DelPeriod"
        params['period'] = period
        data = self.calculation.generate_data(**params)

        row = 2
        for r in data:

            antalSamtal = r['Antalsamtal']
            promis_id = r['PromisId']
            belopp = r['belopp']
            del_period = r['DelPeriod']
            if str(promis_id) in self.promis_data.keys():
                pdata = self.promis_data[str(promis_id)]

                if str(promis_id) in price_list['Prices']:
                    price = price_list['Prices'][str(promis_id)]
                else:
                    logging.warning("Price info missing for promis %s", promis_id)
                    m = "Missing price info for promis {}".format(promis_id)
                    raise ConfigurationError(-11, m)

                article = pdata['article']
                article_text = pdata['article_text']
                text = pdata['text']
                customer_no = pdata['customer_no']
                operator = pdata['operator']

                belopp = float(antalSamtal) * price
                incl_vat = belopp*1.25

                worksheet.write(row, 0, customer_no)
                worksheet.write(row, 1, operator)
                worksheet.write(row, 2, article)
                worksheet.write(row, 3, article_text)
                worksheet.write(row, 4, del_period)
                worksheet.write(row, 5, belopp)
                worksheet.write(row, 6, promis_id)
                worksheet.write(row, 7, text)
                worksheet.write(row, 8, antalSamtal)
                worksheet.write(row, 9, price)
                worksheet.write(row, 10, incl_vat, num_format)

                row += 1

        row += 2
        worksheet.write(row, 0, " ")

        workbook.close()
        logging.info("Workbook written")
