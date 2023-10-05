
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
        self.parameters = [{'name': 'period', 'type': 'select', 'data': self.generate_months()}]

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

        worksheet.write(1, 0, "Tjänst åäö ÅÄÖ")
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
        data = self.calculations[0].generate_data(**params)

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
        data = self.calculations[0].generate_data(**params)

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
        data = self.calculations[0].generate_data(**params)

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

        return file_name


class ValitiveReport(ReportLayer):

    def __init__(self, name):
        super().__init__(name)
        self.comp_codes = ['AHHAA','AHHAV','AHHA1','AHHA2','AHHAQ']
        self.output_path = None
        self.promis_data = None
        self.parameters = [{'name': 'period', 'type': 'select', 'data': self.generate_months()}]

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
        data = self.calculations[0].generate_data(**params)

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

        return file_name


class TnorDivReport(ReportLayer):

    def __init__(self, name):
        super().__init__(name)
        self.comp_codes_1 = ['TENSM', 'TENAQ', 'TENUT', 'TSEUT', 'TSS', 'TENOR', 'TSERG', 'TSS2']
        self.comp_codes_2 = ['TELEI']
        self.promis_2 = [800260, 800261, 800262, 800263, 800268, 800269, 800270, 800809, 800810]
        self.output_path = None
        self.promis_data_1 = None
        self.parameters = [{'name': 'period', 'type': 'select', 'data': self.generate_months()}]
        self.tariff_classes = [227, 226, 228, 231, 232, 233]

    def setup(self, calculations, config):
        super().setup(calculations, config)
        self.output_path = config['OutputPath']
        self.promis_data_1 = self.private_data['PromisData1']
        self.promis_data_2 = self.private_data['PromisData2']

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

        prices = price_list['Prices']

        logging.info("Using price list having start period %s for period %s", price_list['StartPeriod'], period)

        file_name = self.output_path + "/divfakturering" + period + ".xlsx"

        logging.info("Writing %s...", file_name)

        workbook = xlsxwriter.Workbook(file_name)
        worksheet = workbook.add_worksheet()
        worksheet.write(0, 0, "118228 Volymer " + period)

        worksheet.write(1, 0, "CompCode")
        worksheet.write(1, 1, "PromisID")
        worksheet.write(1, 2, "Period")
        worksheet.write(1, 3, "Sekunder")
        worksheet.write(1, 4, "Antal Samtal")
        worksheet.write(1, 5, "Belopp")

        num_format = workbook.add_format({'num_format': '#,##0.00'})

        params['comp_code'] = self.comp_codes_1
        params['group_by'] = "CompCode, PromisId, DelPeriod"
        params['period'] = period
        data = self.calculations[0].generate_data(**params)

        row = 2
        for r in data:
            compCode = r['CompCode']
            promis_id = r['PromisId']
            del_period = r['DelPeriod']
            antalSamtal = r['Antalsamtal']
            belopp = r['belopp']
            sekunder = r['sekunder']

            text = "Okänt promis"
            if str(promis_id) in self.promis_data_1.keys():
                pdata = self.promis_data_1[str(promis_id)]
                text = pdata['text']

            worksheet.write(row, 0, compCode)
            worksheet.write(row, 1, promis_id)
            worksheet.write(row, 2, del_period)
            worksheet.write(row, 3, sekunder)
            worksheet.write(row, 4, antalSamtal)
            worksheet.write(row, 6, text)

            bel = None
            if str(promis_id) in prices:
                pd = prices[promis_id]
                if isinstance(pd, float):
                    bel = float(antalSamtal) * pd
                elif isinstance(pd, str):
                    # find underlying price
                    if pd in prices:
                        bel = float(antalSamtal) * prices[pd]
                    else:
                        logging.warning("Underlying price is missing", pd)
                        m = "Underlying price is missing for {}".format(pd)
                        raise ConfigurationError(-11, m)
                else:
                    bel = None
            else:
                bel = belopp

            worksheet.write(row, 5, bel, num_format)

            row += 1

        row += 2
        worksheet.write(row, 0, "Telenor 118228 SMS " + period)
        row += 1
        worksheet.write(row, 0, "Datum")
        worksheet.write(row, 1, "Antal")
        row += 1

        params['tariff_class'] = self.tariff_classes
        params['group_by'] = "start_date"
        params['period'] = period
        params['start_date'] = period + '00'
        d = datetime.strptime(period + "01", "%Y%m%d")
        d = d + relativedelta(months=1)
        end_date = d.strftime("%Y%m")
        params['end_date'] = end_date + '00'

        data = self.calculations[1].generate_data(**params)
        for r in data:
            start_date = r['start_date']
            antal = r['antal']
            worksheet.write(row, 0, start_date)
            worksheet.write(row, 1, antal)
            row += 1

        row += 2
        worksheet.write(row, 0, "118800 sms " + period)
        row += 1
        worksheet.write(row, 0, "Tjänst")
        worksheet.write(row, 1, "CompCode")
        worksheet.write(row, 2, "Artikel deb.")
        worksheet.write(row, 3, "Text på artikel")
        worksheet.write(row, 4, "Antal")
        worksheet.write(row, 5, "@pris")
        worksheet.write(row, 6, "Belopp")

        row += 1

        params['comp_code'] = self.comp_codes_2
        params['promis_id'] = self.promis_2
        params['group_by'] = "PromisId"
        params['period'] = period
        data = self.calculations[0].generate_data(**params)
        for r in data:
            antalSamtal = r['Antalsamtal']
            promis_id = r['PromisId']
            price = 0

            if str(promis_id) in self.promis_data_2.keys():
                pdata = self.promis_data_2[str(promis_id)]
                text = pdata['text']
                article = pdata['article']
                article_deb = pdata['article_deb']
            else:
                logging.warning("Promis data is missing", promis_id)
                m = "Promis data is missing for {}".format(promis_id)
                raise ConfigurationError(-11, m)

            if str(promis_id) in prices:
                pd = prices[promis_id]
                if isinstance(pd, float):
                    price = pd
                elif isinstance(pd, str):
                    # find underlying price
                    if pd in prices:
                        price = prices[pd]
                    else:
                        logging.warning("Underlying price is missing", pd)
                        m = "Underlying price is missing for {}".format(pd)
                        raise ConfigurationError(-11, m)
                else:
                    pass
            else:
                logging.warning("Price is missing for promis ", promis_id)
                m = "Price is missing for {}".format(promis_id)
                raise ConfigurationError(-11, m)

            worksheet.write(row, 0, article_deb)
            worksheet.write(row, 1, "Telei")
            worksheet.write(row, 2, article)
            worksheet.write(row, 3, article_deb)
            worksheet.write(row, 4, antalSamtal)
            worksheet.write(row, 5, price, num_format)
            worksheet.write(row, 6, float(antalSamtal) * price, num_format)

            row += 1

        workbook.close()
        logging.info("Workbook written")

        return file_name


class SmsVolReport(ReportLayer):

    def __init__(self, name):
        super().__init__(name)
        self.tariff_classes_1 = [238]
        self.tariff_classes_2 = [226, 227, 228, 229]
        self.tariff_classes_3 = [240, 241, 242, 243]
        self.tariff_classes_4 = [265, 266, 267, 268, 269, 270, 271, 272]

        self.output_path = None
        self.promis_data = None
        self.parameters = [{'name': 'period', 'type': 'select', 'data': self.generate_months()}]

    def setup(self, calculations, config):
        super().setup(calculations, config)
        self.output_path = config['OutputPath']
        # self.promis_data = self.private_data['PromisData']

    def process(self, **kwargs):
        params = kwargs

        if not params.get('period'):
            d = datetime.today() - relativedelta(months=1)
            period = d.strftime("%Y%m")
        else:
            period = params['period']

        file_name = self.output_path + "/SMSVolExc" + period + ".xlsx"

        logging.info("Writing %s...", file_name)

        workbook = xlsxwriter.Workbook(file_name)
        worksheet = workbook.add_worksheet()
        worksheet.write(0, 0, "118118 SMS Volymer")
        worksheet.write(0, 1, "Antal")

        # Query 1

        row = 1

        params['tariff_class'] = self.tariff_classes_1
        params['group_by'] = "start_date"
        params['period'] = period
        params['start_date'] = period + '00'
        d = datetime.strptime(period + "01", "%Y%m%d")
        d = d + relativedelta(months=1)
        end_date = d.strftime("%Y%m")
        params['end_date'] = end_date + '00'

        data = self.calculations[0].generate_data(**params)
        for r in data:
            start_date = r['start_date']
            antal = r['antal']
            worksheet.write(row, 0, start_date)
            worksheet.write(row, 1, antal)
            row += 1

        # Query 2

        row += 2

        worksheet.write(row, 0, "118118 SMS Volymer")
        worksheet.write(row, 1, "Antal")
        row += 1

        params['tariff_class'] = self.tariff_classes_2
        params['group_by'] = "start_date"
        params['period'] = period
        params['start_date'] = period + '00'
        d = datetime.strptime(period + "01", "%Y%m%d")
        d = d + relativedelta(months=1)
        end_date = d.strftime("%Y%m")
        params['end_date'] = end_date + '00'

        data = self.calculations[0].generate_data(**params)
        for r in data:
            start_date = r['start_date']
            antal = r['antal']
            worksheet.write(row, 0, start_date)
            worksheet.write(row, 1, antal)
            row += 1

        # Query 3

        row += 2

        worksheet.write(row, 0, "118118 SMS Volymer")
        worksheet.write(row, 1, "Antal")
        row += 1

        params['tariff_class'] = self.tariff_classes_3
        params['group_by'] = "start_date"
        params['period'] = period
        params['start_date'] = period + '00'
        d = datetime.strptime(period + "01", "%Y%m%d")
        d = d + relativedelta(months=1)
        end_date = d.strftime("%Y%m")
        params['end_date'] = end_date + '00'

        data = self.calculations[0].generate_data(**params)
        for r in data:
            start_date = r['start_date']
            antal = r['antal']
            worksheet.write(row, 0, start_date)
            worksheet.write(row, 1, antal)
            row += 1

        # Query 4

        row += 2

        worksheet.write(row, 0, "118118 SMS Volymer")
        worksheet.write(row, 1, "Antal")
        row += 1

        params['tariff_class'] = self.tariff_classes_4
        params['group_by'] = "start_date"
        params['period'] = period
        params['start_date'] = period + '00'
        d = datetime.strptime(period + "01", "%Y%m%d")
        d = d + relativedelta(months=1)
        end_date = d.strftime("%Y%m")
        params['end_date'] = end_date + '00'

        data = self.calculations[0].generate_data(**params)
        for r in data:
            start_date = r['start_date']
            antal = r['antal']
            worksheet.write(row, 0, start_date)
            worksheet.write(row, 1, antal)
            row += 1

        workbook.close()
        logging.info("Workbook written")

        return file_name


class FaktureringReport(ReportLayer):

    def __init__(self, name):
        super().__init__(name)
        self.output_path = None
        self.promis_data = None
        self.parameters = [{'name': 'period', 'type': 'select', 'data': self.generate_months()}]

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

        file_name = self.output_path + "/fakturering" + period + ".xlsx"

        logging.info("Writing %s...", file_name)

        workbook = xlsxwriter.Workbook(file_name)
        worksheet = workbook.add_worksheet()
        worksheet.write(0, 0, "Sammanfattning Aggr " + period)

        worksheet.write(1, 0, "Operator")
        worksheet.write(1, 1, "SamtalsPeriod")
        worksheet.write(1, 2, "Promis")
        worksheet.write(1, 3, "Pengar")
        worksheet.write(1, 4, "Samtal")
        worksheet.write(1, 5, "Sekunder")
        worksheet.write(1, 6, "Artikel")
        worksheet.write(1, 7, "Beskrivning")

        num_format = workbook.add_format({'num_format': '#,##0.00'})

        params['group_by'] = "CompCode, PromisId, DelPeriod"
        params['period'] = period
        data = self.calculations[0].generate_data(**params)

        row = 2
        for r in data:

            antalSamtal = r['Antalsamtal']
            promis_id = r['PromisId']
            belopp = r['belopp']
            del_period = r['DelPeriod']
            operator = r['CompCode']
            sekunder = r['sekunder']
            if str(promis_id) in self.promis_data.keys():
                pdata = self.promis_data[str(promis_id)]

                article = pdata['article']
                text = pdata['text']

                worksheet.write(row, 0, operator)
                worksheet.write(row, 1, del_period)
                worksheet.write(row, 2, promis_id)
                worksheet.write(row, 3, belopp, num_format)
                worksheet.write(row, 4, antalSamtal)
                worksheet.write(row, 5, sekunder)
                worksheet.write(row, 6, article)
                worksheet.write(row, 7, text)

                row += 1

        row += 2
        worksheet.write(row, 0, " ")

        workbook.close()
        logging.info("Workbook written")

        return file_name

