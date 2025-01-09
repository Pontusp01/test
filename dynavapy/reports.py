import os
from typing import List, Type
import json
import xlsxwriter
from datetime import datetime, time
from datetime import timedelta
from dateutil.relativedelta import relativedelta
from core import ReportLayer
#  from dynavapy.Calculations import CalculateAvailability
from tools import SergelExportRow, SergelRow, pad_value, PadConfLetter, CallPriceCalcType, clear_area_code, \
    ScheduleRow, AvailabilitySummary, ShiftPersonDates, WorkingShift, EventRec
from core import ConfigurationError
import logging


# from dynavapy import dblayer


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
            belopp = round(float(antalSamtal) * price)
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
        self.comp_codes = ['AHHAA', 'AHHAV', 'AHHA1', 'AHHA2', 'AHHAQ']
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
                incl_vat = belopp * 1.25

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


class AceDebitingReport(ReportLayer):
    def __init__(self, name):
        super().__init__(name)
        self.output_path = None
        self.promis_data = None
        self.parameters = []

    def setup(self, calculations, config):
        super().setup(calculations, config)
        self.output_path = config['OutputPath']
        self.promis_data = self.private_data['PromisData']

    def process(self, **kwargs):

        params = kwargs
        try:
            try:
                sergel_exp_conf = self.calculations[1]
                print(type(sergel_exp_conf))
                # "Calculations": "Name": "Dynava_SE","Class": "AceDebitingSergel"
                params['top'] = 1
                sergel_export_rows = sergel_exp_conf.generate_sergel_export(**params)
                logging.info("Antal poster från tabell: [SergelExport] %s st", str(len(sergel_export_rows)))
                if len(sergel_export_rows) == 1:
                    row = sergel_export_rows[0]
                    expRow = SergelExportRow()
                    expRow.xId = row[0]
                    expRow.xCreated = row[1]
                    expRow.xModified = row[2]
                    expRow.Last_exp_file_seqNr = row[3]
                    expRow.Last_exp_rec_seqNr = row[4]
                    expRow.Last_row_id = row[5]
                elif len(sergel_export_rows) == 0:
                    expRow = SergelExportRow()
                    expRow.xId = 101
                    expRow.xCreated = "'2023-09-01 00:00:00.001'"
                    expRow.xModified = "'2023-09-01 00:00:00.001'"
                    expRow.Last_exp_file_seqNr = self.promis_data['SergelExpFirstRec']['fileSeq']  # 1928
                    expRow.Last_exp_rec_seqNr = self.promis_data['SergelExpFirstRec']['seqNo']  # 1952136
                    expRow.Last_row_id = self.promis_data['SergelExpFirstRec']['rowID']  # 1946971
                elif len(sergel_export_rows) > 1:
                    # This will generate error
                    raise Exception(
                        "SQL phrase select get " + str(len(sergel_export_rows)) + " rows! Only 1 row allowed")
            except Exception as e:
                raise Exception(e)

            params["sergelExport"] = expRow
            error_recs = 0
            delay_start_hour = 2
            file1 = None

            # add release_types
            relTypes = []

            for key, value in self.promis_data.items():
                if key == 'MaxErrors':
                    max_error_recs = value
                elif key == 'IncludeSameErrand':
                    if value:
                        rr = {"release_type": "piqSameErrand"}
                        relTypes.append(rr)
                elif key == 'IncludeNewErrand':
                    if value:
                        rr = {"release_type": "piqNewErrand"}
                        relTypes.append(rr)
                elif key == 'DelayStartHour':
                    delay_start_hour = value

            max_error_recs = self.promis_data['MaxErrors']

            # if self.promis_data["IncludeSameErrand"]:
            #     rr = {"release_type": "piqSameErrand"}
            #     relTypes.append(rr)
            #
            # if self.promis_data["IncludeNewErrand"]:
            #     rr = {"release_type": "piqNewErrand"}
            #     relTypes.append(rr)

            params['release_types'] = relTypes
            params["DelayStartHour"] = delay_start_hour

            # data = self.calculations[0].generate_data(**params)
            ace_deb = self.calculations[0]  # "Calculations": "Name": "CGINTERFACE_EXT","Class": "AceDebitingSergel"
            data = ace_deb.generate_data(**params)
            logging.info(f"Retrieved {len(data)} rows from generate_data")
            sergel_rows: list[Type[SergelRow]] = []
            selected_recs = len(data)
            a_no_is_null = 0
            added_settle_no = 0
            for r in data:
                try:
                    s_row = SergelRow(r[18])  # s_row.B_no = r[18]
                    s_row.set_call_tag(r[0])
                    s_row.set_row_id(r[1])
                    s_row.set_charged_part(r[2])
                    s_row.set_call_date(r[3])
                    s_row.Call_start_time = r[4]
                    s_row.Create_time = r[5]
                    s_row.Contact_established_time = r[6]
                    s_row.Close_time = r[7]
                    s_row.Call_duration = r[8]
                    s_row.Call_duration_long = r[9]
                    s_row.Duration_diff = r[10]
                    s_row.Entrance_escpoint = r[11]
                    s_row.Contact_source_type = r[12]
                    s_row.Release_type = r[13]
                    s_row.Errand_id = r[14]
                    s_row.Feedback = r[15]
                    s_row.Target_domain = r[16]
                    s_row.A_no = r[17]
                    # s_row.B_no = r[18] in constructor  for having original B_no
                    s_row.C_no = r[19]
                    s_row.Operator_name = r[20]
                    if s_row.A_no is None:
                        a_no_is_null += 1
                        logging.info("A no is null for rowId: " + str(s_row.get_row_id()))
                    else:
                        self.CalcPrice(s_row)
                        sergel_rows.append(s_row)
                        if s_row.Tariff_class == '070':
                            added_settle_no += 1
                            s_newRow = s_row.Clone()
                            s_newRow.Tariff_class = '073'
                            s_newRow.Fixed_price = 0
                            s_newRow.Presystem_price = 0
                            sergel_rows.append(s_newRow)
                            logging.info("Added one row. RowId: %s with Ano: %s in tariff class: %s ",
                                         str(s_newRow.get_row_id()), s_newRow.A_no, s_newRow.Tariff_class)

                except Exception as e:
                    logging.info("Sergel rec with rowId: " + str(s_row.get_row_id()) + " could not be imported!")
                    error_recs += 1
                    if error_recs > max_error_recs:  # default max 10 error recs
                        raise Exception(
                            "More than " + str(max_error_recs) + " rows could not be imported! Import aborted", e.args)

            logging.info("Imported %s recs from base table: [cg_hist_contact]", str(len(sergel_rows)))
            imported_recs = len(sergel_rows) - added_settle_no
            next_xID = expRow.xId + 1
            next_rec_nr = expRow.Last_exp_rec_seqNr
            next_file_seq_nr = expRow.Last_exp_file_seqNr + 1
            next_file_str = "AceDeb" + str(next_file_seq_nr).zfill(5)  # pad with begin zeros
            full_file_name = self.output_path + "/" + next_file_str
            logging.info("Sergel export filename: " + full_file_name)
            try:
                if os.path.exists(full_file_name):
                    # logging.critical("There is already a file with filename " + full_file_name)
                    raise FileExistsError(
                        "There is already a file with filename " + full_file_name + "! Abort Sergel file export.")

                file1 = open(full_file_name, "a")  # append mode
                # netwIdAno = "99999001"
                # netwIdBno = "99999001"
                ES = "A1"
                deb_cred = "D"
                origin = "A"
                dest_partb = "B"
                t_no = ""
                charged_part = "A"
                # tariff_class = "35"  # This is just a default value, shall be different values
                # man_price = 0
                # fixed_price = 0  # This is just a default value, shall be different values
                # start_price = 0  # This is just a default value, shall be different values
                # min_price = 0
                # max_price = 0
                # time_price = 0  # This is just a default value, shall be different values
                # diff_tariff = 0
                x_breakpoint = 0
                errorCode = "000"
                # presystem_price = 0  # This is just a default value, shall be different values
                # opIdA = netwIdAno  # This is just a default value, shall be different values
                # opIdB = netwIdBno  # This is just a default value, shall be different values
                netwIdCno = ""
                netwIdTno = ""
                teamIdOperator = "5501"
                logging.info("Writing %s rows to export file: %s...", str(len(sergel_rows)), full_file_name)
                error_recs = 0
                exported_recs = 0
                for s_row in sergel_rows:
                    try:
                        next_rec_nr += 1
                        last_row_id = s_row.get_row_id()
                        alpha = len(str(s_row.get_call_tag())) - 8
                        t1 = str(s_row.get_call_tag())[alpha:]  # 1006081709 -> 06081709
                        t1 += str(next_rec_nr).zfill(10)
                        t1 += ES
                        t1 += deb_cred
                        t1 += s_row.Operator_name_exp
                        t1 += origin
                        t1 += dest_partb
                        t1 += pad_value(clear_area_code(s_row.A_no), " ", PadConfLetter.FROM_END, 20)  # A-nummer
                        t1 += pad_value(s_row.B_no, " ", PadConfLetter.FROM_END, 20)  # B-nummer
                        t1 += pad_value(clear_area_code(s_row.C_no), " ", PadConfLetter.FROM_END, 20)  # C-nummer
                        t1 += pad_value(t_no, " ", PadConfLetter.FROM_BEGIN, 20)  # t-nummer??
                        t1 += charged_part  # A
                        t1 += pad_value(s_row.Tariff_class, "0", PadConfLetter.FROM_BEGIN, 3)
                        t1 += pad_value(str(s_row.Call_duration), "0", PadConfLetter.FROM_BEGIN, 6)
                        t1 += s_row.get_call_date()
                        t1 += pad_value(str(s_row.Call_start_time), "0", PadConfLetter.FROM_BEGIN, 6)
                        t1 += pad_value(str(s_row.Man_price), "0", PadConfLetter.FROM_BEGIN, 5)
                        t1 += pad_value(str(s_row.Fixed_price), "0", PadConfLetter.FROM_BEGIN, 5)
                        t1 += pad_value(str(s_row.Start_price), "0", PadConfLetter.FROM_BEGIN, 5)
                        t1 += pad_value(str(s_row.Min_price), "0", PadConfLetter.FROM_BEGIN, 5)
                        t1 += pad_value(str(s_row.Max_price), "0", PadConfLetter.FROM_BEGIN, 5)
                        t1 += pad_value(str(s_row.Time_price), "0", PadConfLetter.FROM_BEGIN, 5)
                        t1 += pad_value(str(s_row.Diff_tariff), "0", PadConfLetter.FROM_BEGIN, 3)
                        t1 += pad_value(str(x_breakpoint), "0", PadConfLetter.FROM_BEGIN, 2)
                        t1 += errorCode
                        t1 += pad_value(str(s_row.Presystem_price), "0", PadConfLetter.FROM_BEGIN, 10)
                        t1 += s_row.OpIdA
                        t1 += s_row.OpIdB
                        t1 += pad_value(netwIdCno, " ", PadConfLetter.FROM_BEGIN, 8)
                        t1 += pad_value(netwIdTno, " ", PadConfLetter.FROM_BEGIN, 8)
                        t1 += teamIdOperator
                        # logging.info(str(len(t1)) + " letter in line: " + t1)
                        try:
                            exported_recs += 1
                            file1.write(t1 + "\n")
                        except Exception as e:
                            logging.info("Could not export to sergel, rowId: " + str(s_row.get_row_id()))
                            raise Exception(e)
                    except Exception as e:
                        logging.critical("Something went wrong when creating Sergel exp rowId: " + str(
                            s_row.get_row_id()) + ", to Sergel file: " + full_file_name, exc_info=True)
                        # logging.critical("Something went wrong when creating Sergel exp rowId: " + str(
                        #    s_row.get_row_id()) + ", to Sergel file: " + full_file_name)
                        error_recs += 1
                        if error_recs > max_error_recs:  # default max 10 error recs
                            raise Exception(
                                "More than " + str(max_error_recs) + " rows could not be exported! Export aborted",
                                e.args)

                expRow = SergelExportRow()
                expRow.xId = next_xID
                # expRow.xCreated = ""'2023-09-02 23:59:59.999'""
                # expRow.xModified = ""'2023-09-02 23:59:59.999'""
                expRow.Last_exp_file_seqNr = next_file_seq_nr
                expRow.Last_exp_rec_seqNr = next_rec_nr
                expRow.Last_row_id = last_row_id
                expRow.Selected_recs = selected_recs
                expRow.Imported_recs = imported_recs
                expRow.Exported_recs = exported_recs
                expRow.Error_recs = error_recs
                expRow.A_no_is_null = a_no_is_null
                expRow.Added_settle_no = added_settle_no

                params["sergelInsert"] = expRow
                exp_error = sergel_exp_conf.insert_sergel_exp_row(**params)
                if exp_error == 0:  # All OK
                    file1.close()
                    logging.info("[Report] Sergel file: " + full_file_name + " written")
                    logging.info("[Report] Selected recs: " + str(expRow.Selected_recs))
                    logging.info("[Report] Imported recs: " + str(expRow.Imported_recs))
                    logging.info("[Report] Exported recs: " + str(expRow.Exported_recs))
                    logging.info("[Report] Error recs " + str(expRow.Error_recs))
                    logging.info("[Report] A number is null: " + str(expRow.A_no_is_null))
                    logging.info("[Report] Added Sergel settle no: " + str(expRow.Added_settle_no))
                    logging.info("[Report] All OK")
                else:
                    file1.truncate()
                    file1.close()
                    if os.path.exists(full_file_name):
                        os.remove(full_file_name)
                    # Alert mess: something got wrong no export file nor export setting registrated
                    logging.info(
                        "[Report] Something got wrong (Error=" + str(
                            exp_error) + ") when writing file: " + full_file_name + ",no export file nor Sergel export setting "
                                                                                    "registrated")
                    raise Exception("Something got wrong (Error=" + str(
                        exp_error) + ") when writing file: " + full_file_name + ",no export file nor Sergel export setting registrated")
            except FileExistsError as fe:
                raise FileExistsError(fe)
            except Exception as e:
                if os.path.exists(full_file_name):
                    if file1 is not None:
                        file1.close()
                    os.remove(full_file_name)
                logging.critical("[Report] Could not create Sergel export file: " + full_file_name)
                raise Exception("Could not create Sergel export file: " + full_file_name, e.args)
        except FileExistsError as fe:
            logging.critical(fe)
        except Exception as e:
            logging.critical(e)
            # logging.critical("Creating Sergel export file: " + full_file_name + " failed", exc_info=True)
            full_file_name = None

        return full_file_name

    def CalcPrice(self, sergel_row):
        sergel_row.NetwIdAno = "99999001"
        sergel_row.NetwIdBno = "99999001"
        sergel_row.NetwIdAnoTelenor = "99999025";
        sergel_row.NetwIdBnoTelenor = "99999025";
        sergel_row.Tariff_class = "035"  # This is just a default value, shall be different values
        x_man_price = 0
        x_fixed_price = 0  # This is just a default value, shall be different values
        x_start_price = 0  # This is just a default value, shall be different values
        x_min_price = 0
        x_max_price = 0
        x_time_price = 0  # This is just a default value, shall be different values
        x_diff_tariff = 0
        x_presystem_price = 0  # This is just a default value, shall be different values
        # sergel_row.Man_price = x_man_price  # [0]
        # sergel_row.Fixed_price = x_fixed_price  # [1]
        # sergel_row.Start_price = x_start_price  # [2]
        # sergel_row.Min_price = x_min_price  # [3]
        # sergel_row.Max_price = x_max_price  # [4]
        # sergel_row.Time_price = x_time_price  # [5]
        # sergel_row.Diff_tariff = x_diff_tariff  # [6]
        # sergel_row.Presystem_price = x_presystem_price  # [7]
        x_breakpoint = 0
        x_errorCode = "000"
        x_opIdA = sergel_row.NetwIdAno  # This is just a default value, shall be different values
        x_opIdB = sergel_row.NetwIdBno  # This is just a default value, shall be different values
        x_netwIdCno = ""
        x_netwIdTno = ""
        p_lists = self.price_lists[0]
        tariff_list = p_lists['TariffClass']
        try:
            x_man_price = tariff_list[sergel_row.B_no_tariff_class][CallPriceCalcType.MANUAL.name.lower()]  # [0]
            x_fixed_price = tariff_list[sergel_row.B_no_tariff_class][CallPriceCalcType.FIXED.name.lower()]  # [1]
            x_start_price = tariff_list[sergel_row.B_no_tariff_class][CallPriceCalcType.START.name.lower()]  # [2]
            x_min_price = tariff_list[sergel_row.B_no_tariff_class][CallPriceCalcType.MIN.name.lower()]  # [3]
            x_max_price = tariff_list[sergel_row.B_no_tariff_class][CallPriceCalcType.MAX.name.lower()]  # [4]
            x_time_price = tariff_list[sergel_row.B_no_tariff_class][CallPriceCalcType.TIME.name.lower()]  # [5]
            x_diff_tariff = tariff_list[sergel_row.B_no_tariff_class][CallPriceCalcType.DIFF_TARIFF.name.lower()]  # [6]
            x_presystem_price = tariff_list[sergel_row.B_no_tariff_class][
                CallPriceCalcType.PRESYSTEM.name.lower()]  # [7]
        except KeyError as ke:
            logging.info(
                "Key does not exist in the pricelist tariffclass! B_no tariff: " + sergel_row.B_no_tariff_class +
                " and B_no = " + sergel_row.B_no + " in call rowId: " + str(sergel_row.get_row_id()))
            raise Exception(ke)
        except Exception as e:
            logging.info("Something went wrong when fetching pricelist tariffclass for call rowId: " +
                         str(sergel_row.get_row_id()), exc_info=True)
            raise Exception(e)

        match sergel_row.B_no:
            case '118118' | '118888' | '118999' | '118116':
                # B_no = 118118
                sergel_row.Tariff_class = "035"
                sergel_row.Start_price = x_start_price  # prices118118[2]
                sergel_row.Time_price = x_time_price  # prices118118[5]
                if sergel_row.Call_duration < 300:
                    sergel_row.Presystem_price = sergel_row.Start_price + int(
                        sergel_row.Time_price * sergel_row.Call_duration / 60)
                else:
                    sergel_row.Presystem_price = sergel_row.Start_price + int(sergel_row.Time_price * 5)

                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case '118001':
                sergel_row.Tariff_class = "039"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Presystem_price = x_presystem_price
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case '118119':
                sergel_row.Tariff_class = "027"
                sergel_row.Start_price = x_start_price
                sergel_row.Time_price = x_time_price
                if sergel_row.Call_duration < 300:
                    sergel_row.Presystem_price = sergel_row.Start_price + int(
                        sergel_row.Time_price * sergel_row.Call_duration / 60)
                else:
                    sergel_row.Presystem_price = sergel_row.Start_price + int(sergel_row.Time_price * 5)
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case '118444':
                sergel_row.Tariff_class = "028"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Presystem_price = sergel_row.Fixed_price
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case '118100' | '118101':
                sergel_row.Tariff_class = "115"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Start_price = x_start_price
                sergel_row.Time_price = x_time_price
                sergel_row.Presystem_price = sergel_row.Start_price + int(
                    sergel_row.Time_price * sergel_row.Call_duration / 60)
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case '118900':
                sergel_row.Tariff_class = "119"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Start_price = x_start_price
                sergel_row.Time_price = x_time_price
                sergel_row.Presystem_price = sergel_row.Start_price + int(
                    sergel_row.Time_price * sergel_row.Call_duration / 60)
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case '118222':
                sergel_row.Tariff_class = "120"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Presystem_price = x_presystem_price
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case '118201':
                sergel_row.Tariff_class = "124"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Presystem_price = x_presystem_price
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case '118218':
                sergel_row.Tariff_class = "125"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Presystem_price = x_presystem_price
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case '118800':
                sergel_row.Tariff_class = "105"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Start_price = x_start_price
                sergel_row.Time_price = x_time_price
                sergel_row.Presystem_price = sergel_row.Start_price + int(
                    sergel_row.Time_price * sergel_row.Call_duration / 60)
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case '118801':
                sergel_row.Tariff_class = "106"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Presystem_price = x_presystem_price
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case '118400':
                sergel_row.Tariff_class = "070"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case '118666':
                sergel_row.Tariff_class = "076"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Presystem_price = x_presystem_price
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case '118008':
                sergel_row.Tariff_class = "005"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Presystem_price = x_presystem_price
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case '118228':
                sergel_row.Tariff_class = "033"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Presystem_price = x_presystem_price
                sergel_row.OpIdA = sergel_row.NetwIdAnoTelenor
                sergel_row.OpIdB = sergel_row.NetwIdBnoTelenor

            case '118011':
                sergel_row.Tariff_class = "006"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Presystem_price = x_presystem_price
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case '118229' | '118117':
                sergel_row.Tariff_class = "088"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Presystem_price = x_presystem_price
                sergel_row.OpIdA = sergel_row.NetwIdAnoTelenor
                sergel_row.OpIdB = sergel_row.NetwIdBnoTelenor

            case '90180':
                sergel_row.Tariff_class = "024"
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Presystem_price = sergel_row.Fixed_price
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case 'KS Teleinfo':
                sergel_row.Tariff_class = "110"
                sergel_row.B_no = '118800'
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Presystem_price = x_presystem_price
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case 'KS Ahhaaa':
                sergel_row.Tariff_class = "190"
                sergel_row.B_no = '118100'
                sergel_row.Fixed_price = x_fixed_price
                sergel_row.Presystem_price = x_presystem_price
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case 'KS 118118':
                sergel_row.Tariff_class = "080"
                sergel_row.B_no = '118118'
                sergel_row.Fixed_price = 0
                sergel_row.Presystem_price = 0
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno

            case default:
                sergel_row.Tariff_class = "035"
                sergel_row.OpIdA = sergel_row.NetwIdAno
                sergel_row.OpIdB = sergel_row.NetwIdBno
                logging.info("Found no pricelist tariffclass for B no: %s and B no tariff: %s in call rowId: %s"
                             , sergel_row.B_no, sergel_row.B_no_tariff_class, str(sergel_row.get_row_id()))


class CalloutsReport(ReportLayer):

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
            # Get the first of the month by getting today's date then replace day with '1'
            first_of_this_month = datetime.today().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            # Back one day to get the last day of the month before
            end_of_last_month = first_of_this_month - timedelta(days=1)
            first_of_last_month = end_of_last_month.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            start_date = first_of_last_month.strftime("%Y-%m-%d %H:%M:%S")  # ('%Y%m%d')
            end_date = first_of_this_month.strftime("%Y-%m-%d %H:%M:%S")  # ('%Y%m%d')
            period = first_of_last_month.strftime('%Y%m')
            params['period'] = period
        else:
            period = params['period']
            year = int(period[0:4])
            month = int(period[4:])
            next_year = year
            if month == 12:
                next_month = 1
                next_year += 1
            else:
                next_month = month + 1
            day = 1
            first_of_this_month = datetime(year, month, day=1, hour=0, minute=0, second=0, microsecond=0)
            first_of_next_month = datetime(next_year, next_month, day=1, hour=0, minute=0, second=0, microsecond=0)
            last_of_this_month = first_of_next_month - timedelta(days=1)
            start_date = first_of_this_month.strftime("%Y-%m-%d %H:%M:%S")  # ('%Y%m%d')
            end_date = first_of_next_month.strftime("%Y-%m-%d %H:%M:%S")  # ('%Y%m%d')

        params['start_date'] = start_date  # "2023-09-01 00:00:00"
        params['end_date'] = end_date  # "2023-10-01 00:00:00"

        headers = ["Kund", "Antal", "HTsekunder", "AHTsekunder"]
        headers_fr_inri = ["Mobila", "Fast"]
        headers_man_sms = ["Tjänst", "Antal", "AHT"]
        headers_survey = ["Enkät", "Kund", "Antal"]
        headers_companies = ["ÄrendeID", "Inkommen tid", "Besvarad Tid", "Avslutad Tid", "Kategori", "Utökat info",
                             "Skapade av"]
        # report_companies = ["iBoxen", "24 rental", "Brenderup", "Use4Free"]
        report_companies = self.promis_data['Company']
        company_name_mapping = dict(zip(self.promis_data['Company'], self.promis_data['CompanyName']))
        full_file_name = self.output_path + "/Callouts" + period + ".xlsx"

        logging.info("Writing %s...", full_file_name)

        workbook = xlsxwriter.Workbook(full_file_name)
        # Callouts per customer
        worksheet = workbook.add_worksheet("Callouts")
        ExcelRow = 0
        # write 1:st header row
        worksheet.write(ExcelRow, 0, period)
        worksheet.write(ExcelRow, 1, "Antal utgående samtal per cc kund")

        ExcelRow += 1
        cell = 0
        # write 2:nd header row
        for col in headers:
            worksheet.write(ExcelRow, cell, col)  # Add header row
            cell += 1

        # data = self.calculations[0].generate_data(**params)
        ace_deb = self.calculations[0]  # "Calculations": "Name": "CGINTERFACE_EXT","Class": "AceDebitingSergel"
        data = ace_deb.generate_data(**params)
        logging.info("Callouts " + str(len(data)) + " rader!")
        # num_format = workbook.add_format({'num_format': '#,##0.00'})
        # int_format = workbook.add_format({'int_format': '#,##0'})
        num_format = workbook.add_format({'num_format': '# ##0'})
        row = 2
        for r in data:
            customer = r[0]  # 'Customer'
            cnt_calls = r[1]  # 'CntCalls'
            ht_sec = r[2]  # 'HTSec'
            aht_sec = r[3]  # 'AHTSec'

            worksheet.write(row, 0, customer)
            worksheet.write(row, 1, cnt_calls, num_format)
            worksheet.write(row, 2, ht_sec, num_format)
            worksheet.write(row, 3, aht_sec)
            row += 1

        # 118400 number of mobile and fixed line calls
        worksheet = workbook.add_worksheet("Frinri mobilfast")
        ExcelRow = 0
        # Add 1:st header row
        worksheet.write(ExcelRow, 0, period)
        worksheet.write(ExcelRow, 1, "Antal mobila resp fasta samtal till 118400")

        ExcelRow += 1
        cell = 0
        # Add 2:nd header row
        for col in headers_fr_inri:
            worksheet.write(ExcelRow, cell, col)
            cell += 1

        data = ace_deb.generate_mobile_fixed_calls_export(**params)
        logging.info("Mobil och fasta samtal " + str(len(data)) + " rader!")
        row = 2
        for r in data:
            mobilT = r[0]  # 'MobilT'
            fastT = r[1]  # 'FastT'

            worksheet.write(row, 0, mobilT, num_format)
            worksheet.write(row, 1, fastT, num_format)
            row += 1

        # Manual SMS
        worksheet = workbook.add_worksheet("Man.SMS")
        ExcelRow = 0
        # Add 1:st header row
        worksheet.write(ExcelRow, 0, period)
        worksheet.write(ExcelRow, 1, "Antal manuella SMS per tjänst")

        ExcelRow += 1
        cell = 0
        # Add 2:nd header row
        for col in headers_man_sms:
            worksheet.write(ExcelRow, cell, col)
            cell += 1

        data = ace_deb.generate_manual_sms_export(**params)
        logging.info("Manual SMS " + str(len(data)) + " rader!")
        row = 2
        for r in data:
            service = r[0]  # 'Service'
            cnt_calls = r[1]  # 'CntCalls'
            aht = r[2]  # 'AHT'

            worksheet.write(row, 0, service)
            worksheet.write(row, 1, cnt_calls, num_format)
            worksheet.write(row, 2, aht, num_format)
            row += 1

        # Surveys
        worksheet = workbook.add_worksheet("Enkät")
        ExcelRow = 0
        # Add 1:st header row
        worksheet.write(ExcelRow, 0, period)
        worksheet.write(ExcelRow, 1, "Antal enkät SMS per kund")

        ExcelRow += 1
        cell = 0
        # Add 2:nd header row
        for col in headers_survey:
            worksheet.write(ExcelRow, cell, col)
            cell += 1

        data = ace_deb.generate_servey_export(**params)
        logging.info("Enkät " + str(len(data)) + " rader!")
        row = 2
        for r in data:
            service = r[0]  # 'Service'
            escpoint = r[1]  # 'Escpoint'
            cnt_calls = r[2]  # 'CntCalls'

            worksheet.write(row, 0, service)
            worksheet.write(row, 1, escpoint)
            worksheet.write(row, 2, cnt_calls, num_format)
            row += 1

        # loop on array of companies
        for curr_comp in report_companies:
            # Add 1:st header row
            company_name = company_name_mapping.get(curr_comp, curr_comp)
            worksheet = workbook.add_worksheet(company_name)  # workbook.add_worksheet("iBoxen")
            ExcelRow = 0
            worksheet.write(ExcelRow, 0, period)
            worksheet.write(ExcelRow, 1, "Samtal:")
            worksheet.write(ExcelRow, 2, company_name)  # "iBoxen")

            ExcelRow += 1
            cell = 0
            # Add 2:nd header row
            for col in headers_companies:
                worksheet.write(ExcelRow, cell, col)
                cell += 1
            params['company'] = curr_comp
            data = ace_deb.generate_company_export(**params)
            worksheet.write(0, 3, str(len(data)), num_format)  # count calls after sql answer
            logging.info(curr_comp + ": " + str(len(data)) + " samtal!")
            row = 2
            for r in data:
                service = r[0]  # 'ServiceId'
                # comp = r[1] # Company
                in_time = r[2]  # 'IncomingTime'
                answ_time = r[3]  # 'AnsweredTime'
                finn_time = r[4]  # 'FinnishedTime'
                cat = r[5]  # 'Category'
                comm = r[6]  # 'Comment'
                agent_name = r[7]  # 'Agent name'

                worksheet.write(row, 0, service)
                worksheet.write(row, 1, in_time)
                worksheet.write(row, 2, answ_time)
                worksheet.write(row, 3, finn_time)
                worksheet.write(row, 4, cat)
                worksheet.write(row, 5, comm)
                worksheet.write(row, 6, agent_name)

                row += 1

        # worksheet.write(row, 0, " ")

        workbook.close()
        logging.info("All OK")
        logging.info("Workbook written")

        return full_file_name


class AvailabilityReport(ReportLayer):
    def __init__(self, name):
        super().__init__(name)
        self.output_path = None
        self.promis_data = None
        self.parameters = [{'name': 'period', 'type': 'select', 'data': self.generate_months(includeMonth=False)}]

    def setup(self, calculations, config):
        super().setup(calculations, config)
        self.output_path = config['OutputPath']
        self.promis_data = self.private_data['PromisData']

    def process(self, **kwargs):
        params = kwargs
        Availability_summary = AvailabilitySummary()

        period = params['period']

        if '-' in period:  # Hela föregående månad (YYYYMMDD-YYYYMMDD)
            from_date, to_date = period.split('-')
            from_date_x = datetime.strptime(from_date, '%Y%m%d')
            last_date = datetime.strptime(to_date, '%Y%m%d')
        elif len(period) == 8:  # Enskild dag (YYYYMMDD)
            from_date_x = datetime.strptime(period, '%Y%m%d')
            last_date = from_date_x
        elif len(period) == 6:  # Hel månad (YYYYMM)
            year = int(period[:4])
            month = int(period[4:6])
            from_date_x = datetime(year, month, 1)
            last_date = (from_date_x + relativedelta(months=1) - timedelta(days=1))
        else:
            raise ValueError(f"Ogiltig periodformat: {period}")

        params['from_date'] = from_date_x.strftime('%Y-%m-%d')
        params['to_date'] = last_date.strftime('%Y-%m-%d')

        curr_date = from_date_x
        while curr_date <= last_date:
            Availability_summary.AddReportDate(curr_date)
            curr_date += timedelta(days=1)

        end_date_x = last_date + timedelta(days=1)
        params['start_date_time'] = from_date_x.strftime("%Y-%m-%d %H:%M:%S")
        params['end_date_time'] = end_date_x.strftime("%Y-%m-%d %H:%M:%S")

        try:
            try:
                SNAPS_conf = self.calculations[1]
                # "Calculations": "Name": "SNAPS","Class": "Availability"
                # Old do not delete in case we need this in the feature
                # data = SNAPS_conf.generate_schedule_data(**params)

                # New
                data = SNAPS_conf.generate_schedule_data_Filter_Away_Overlaps(**params)

                # data_filter_duplicated_rows = SNAPS_conf.generate_schedule_data_Filter_Away_Overlaps(**params)

                schedule_rows: list[Type[ScheduleRow]] = []
                availability_rows = len(data)
                logging.info("Antal poster från View: [Sal_Shiftview] %s st", str(availability_rows))
                last_user_id = None
                if availability_rows > 0:
                    for r in data:
                        try:
                            s_row = ScheduleRow()
                            s_row.xId = r[0]
                            s_row.DWgroup = r[1]
                            s_row.Firstname = r[2]
                            s_row.Lastname = r[3]
                            s_row.User_id = r[4]
                            s_row.Social_security_no = r[5]
                            s_row.Supervisor = r[6]
                            s_row.Orig_type = r[7]
                            s_row.Type = r[8]
                            s_row.Event = r[9]
                            s_row.Starttime = r[10]
                            s_row.Endtime = r[11]
                            s_row.Org = r[12]
                            s_row.Inserted = r[13]
                            s_row.Name = r[14]
                            s_row.Loneart = r[15]

                            if not Availability_summary.PersonExcist(s_row.User_id):
                                if len(Availability_summary.Shift_persons) > 0:
                                    # calculate availability for previous user
                                    Availability_summary.GetShiftPerson(last_user_id).CalcWorkShiftSchedule()

                                curr_person_dates = ShiftPersonDates(s_row.User_id)
                                Availability_summary.AddShiftPerson(curr_person_dates)
                                for report_d in Availability_summary.Report_dates:
                                    new_work_shift = WorkingShift(s_row.User_id, report_d)
                                    curr_person_dates.AddWorkingShift(new_work_shift)
                            else:
                                curr_person_dates = Availability_summary.GetShiftPerson(s_row.User_id)

                            last_user_id = s_row.User_id
                            curr_person_dates.AddScheduleRec(s_row)

                        except Exception as e:
                            logging.info(
                                "Schedule rec with xId: " + str(s_row.xId) + " could not be imported!")
                            raise Exception("Schedule rec xId: " + str(s_row.xId) + "could not be imported! Import "
                                                                                    "aborted", e.args)

                    Availability_summary.GetShiftPerson(last_user_id).CalcWorkShiftSchedule()
                elif availability_rows == 0:
                    # This will generate error
                    raise Exception(
                        "SQL phrase select get no rows from View ([Sal_ShiftviewII])!")
            except Exception as e:
                raise Exception(e)

            for shift_date in Availability_summary.Shift_persons:
                for work_shift in shift_date.Working_shifts:
                    if (len(work_shift.Shift_schedules) > 0):
                        logging.info("UserID: " + shift_date.User_id + " " + work_shift.Work_shift_date.strftime(
                            "%Y-%m-%d") + ", " + str(
                            len(work_shift.Shift_schedules)) + " schedule recs, start: " + work_shift.Starttime.strftime(
                            "%Y-%m-%d %H:%M:%S") + " end: " + work_shift.Endtime.strftime("%Y-%m-%d %H:%M:%S"))
                    else:
                        logging.info("UserID: " + shift_date.User_id + " " + work_shift.Work_shift_date.strftime(
                            "%Y-%m-%d") + ", " + str(len(work_shift.Shift_schedules)) + " schedule recs")
                    for sched_rec in work_shift.Shift_schedules:
                        logging.info(
                            "Schedule rec, T: " + sched_rec.Type + " E: " + sched_rec.Event + ", start: " + sched_rec.Starttime.strftime(
                                "%Y-%m-%d %H:%M:%S") + " end: " + sched_rec.Endtime.strftime("%Y-%m-%d %H:%M:%S"))

            CGINTERFACE_EXT_conf = self.calculations[0]
            # "Calculations": "Name": "CGINTERFACE_EXT","Class": "Availability"
            data = CGINTERFACE_EXT_conf.generate_data(**params)
            event_recs = len(data)
            alpha = 0
            for r in data:
                alpha += 1
                try:
                    e_row = EventRec()
                    e_row.User_id = r[0]
                    e_row.Starttime = r[1]
                    e_row.Endtime = r[2]
                    e_row.Agent_status = r[3]
                    e_row.Custom_worklevel_name = r[4]
                    e_row.Ht = r[5]
                    e_row.Rt = r[6]
                    e_row.Cp = r[7]
                    e_row.Datum = r[8]
                    shift_person = Availability_summary.GetShiftPerson(e_row.User_id)
                    if shift_person is not None:
                        shift_person.AddEventRec(e_row)

                except Exception as e:
                    logging.info(
                        "Event rec rec with User_id: " + s_row.User_id + " and Starttime: " + s_row.Starttime + " could not be imported!")
                    raise Exception(
                        "Event rec rec with User_id: " + s_row.User_id + " and Starttime: " + s_row.Starttime + " could not be imported! Import aborted",
                        e.args)

            logging.info("Imported %s recs from base table: [cg_hist_agent_status]",
                         str(Availability_summary.Imported_event_recs))

            logging.info("Start process %s event recs to %s Schedule rows...",
                         str(Availability_summary.Imported_event_recs),
                         str(Availability_summary.Calculated_schedule_recs))
            error_recs = 0
            exported_recs = 0

            for curr_person in Availability_summary.Shift_persons:
                if (curr_person.User_id == "HALU01"):
                    logging.info("Test")
                curr_person.create_event_records_from_schedules(curr_person)
                for curr_shift in curr_person.Working_shifts:
                    try:
                        logging.info("UserId: " + curr_person.User_id)
                        # Directly assign the result of safe_strptime, it's either a datetime or None
                        work_shift_date = WorkingShift.safe_strptime(curr_shift.Work_shift_date, "%Y-%m-%d")
                        if work_shift_date:
                            logging.info("Shift date: " + work_shift_date.strftime("%Y-%m-%d"))
                        else:
                            logging.info("Shift date: Ogiltigt datum")

                        logging.info("Work time in sec: " + str(curr_shift.Schedule_work_time) + "!")

                        for curr_schedule in curr_shift.Calc_schedules:
                            # Same pattern for starttime and endtime
                            starttime = WorkingShift.safe_strptime(curr_schedule.Starttime, "%Y-%m-%d %H:%M:%S")
                            endtime = WorkingShift.safe_strptime(curr_schedule.Endtime, "%Y-%m-%d %H:%M:%S")

                            if starttime and endtime:
                                logging.info(
                                    f"Orig type: {curr_schedule.Orig_type} ({curr_schedule.Event}), Work time: {starttime.strftime('%H:%M:%S')} - {endtime.strftime('%H:%M:%S')}")
                            else:
                                logging.info(
                                    f"Orig type: {curr_schedule.Orig_type} ({curr_schedule.Event}), Work time: Ogiltiga datum")

                        curr_shift.SummarizeEventRecs()
                    except Exception as e:
                        logging.critical(e)

            logging.info("loopat: varv")
            for curr_person in Availability_summary.Shift_persons:
                for curr_shift in curr_person.Working_shifts:
                    logging.info("UserId: " + curr_person.User_id)

                    work_shift_date = WorkingShift.safe_strptime(curr_shift.Work_shift_date, "%Y-%m-%d")

                    if work_shift_date:
                        logging.info("Shift date: " + work_shift_date.strftime("%Y-%m-%d"))
                    else:
                        logging.info("Shift date: Ogiltigt datum")

                    logging.info("Work time in sec: " + str(curr_shift.Schedule_work_time) + "!")
                    logging.info("Phone calls: " + str(curr_shift.Phone_calls) + ", Availability: " + str(
                        curr_shift.Availability_time) + ", outside onCall time: " + str(
                        curr_shift.Call_time_outside_planned))

                    for key, value in curr_shift.Work_time.items():
                        logging.info("Event type: " + key + " ht = " + str(value['ht']) + ", rt = " + str(
                            value['rt']) + " in sec")

            availability_data = self.aggregate_data(Availability_summary)
            activity_data = self.aggregate_activity_data(Availability_summary)
            report_path = self._generate_excel_report(availability_data, activity_data)
        except Exception as e:
            logging.critical("An error occurred: %s", str(e), exc_info=True)
            # logging.critical("Creating Sergel export file: " + full_file_name + " failed", exc_info=True)
            report_path = None

        return report_path

    def aggregate_data(self, availability_summary):
        aggregated_data = []

        for shift_person in availability_summary.Shift_persons:
            for working_shift in shift_person.Working_shifts:
                total_active_work_hours, schedule_work = shift_person.calculate_active_time_with_breaks_and_overlap(
                    shift_person)
                total_active_work_hours = float(total_active_work_hours.replace(',', '.'))

                if (schedule_work == '0,00'):
                    continue

                shift_date_str = working_shift.Work_shift_date.strftime("%Y-%m-%d")
                waitTime = shift_person.calculate_time_status(working_shift.Event_recs, 'ready')
                waitTimeNoMatchWorkLevel = shift_person.calculate_time_status(working_shift.Event_recs, 'ready', True)
                callTime = shift_person.calculate_time_status(working_shift.Event_recs, 'onCall')
                blockedTime = shift_person.calculate_time_status(working_shift.Event_recs, 'paused')
                aht_seconds = shift_person.calculate_time_status_AHT(working_shift.Event_recs)
                total_tillgtid = (callTime + waitTime)
                availability = (total_tillgtid / total_active_work_hours) * 100 if total_active_work_hours > 0 else 0
                numberCalls = len([event for event in working_shift.Event_recs if event.Agent_status == 'onCall'])

                average_rt_hours = sum(event.Rt for event in working_shift.Event_recs if
                                       event.Agent_status == 'onCall') / numberCalls if numberCalls > 0 else 0
                average_rt = average_rt_hours

                average_ebh_hours = sum(event.Ht for event in working_shift.Event_recs if
                                        event.Agent_status == 'wrapup') / numberCalls if numberCalls > 0 else 0
                average_ebh = average_ebh_hours

                shift_data = {
                    "User ID": shift_person.User_id,
                    "Shift Date": shift_date_str,
                    "Arbetstimmar": str(schedule_work).replace('.', ',') if '.' in str(schedule_work) else str(
                        schedule_work),
                    "Telefon Tid": shift_person.format_number_with_comma(total_active_work_hours),
                    "Samtalstid": shift_person.format_number_with_comma(callTime),
                    "Väntetid": shift_person.format_number_with_comma(waitTime),
                    "VäntetidIngenMatchArbetsnivå": shift_person.format_number_with_comma(waitTimeNoMatchWorkLevel),
                    "BlockeradTid": shift_person.format_number_with_comma(blockedTime),
                    "Total tillg.tid": shift_person.format_number_with_comma(total_tillgtid),
                    "Tillgänglighet": shift_person.format_number_with_comma(availability) + ' %',
                    "Samtal": numberCalls,
                    "AHT": shift_person.format_number_with_comma(aht_seconds),
                    "Genomsnitts RT": shift_person.format_number_with_comma(average_rt),
                    "Genomsnitts Ebh": shift_person.format_number_with_comma(average_ebh)
                }

                aggregated_data.append(shift_data)

        sorted_data = sorted(aggregated_data,
                             key=lambda x: float(x["Tillgänglighet"].replace(',', '.').replace('%', '')), reverse=True)
        return sorted_data

    def aggregate_activity_data(self, availability_summary):
        activity_data = []
        pause_adjustments = []

        for shift_person in availability_summary.Shift_persons:
            for working_shift in shift_person.Working_shifts:

                if shift_person.User_id == "PILA02":
                    logging.info("Test")

                total_active_work_hours, schedule_work = shift_person.calculate_active_time_with_breaks_and_overlap(
                    shift_person)
                if schedule_work == '0.0':
                    continue

                for event_rec in working_shift.Event_recs:
                    if event_rec.StarttimePeriod == '2024-04-22 14:30:00' and event_rec.EndtimePeriod == '2024-04-22 14:45:00':
                        logging.info("Test")

                    schedule_row = shift_person.get_schedule_row_by_event(shift_person.Shift_schedules, event_rec)

                    if schedule_row is not None:
                        start_time_dt = datetime.strptime(schedule_row.Starttime.strftime('%Y-%m-%d %H:%M:%S'),
                                                          '%Y-%m-%d %H:%M:%S') if schedule_row.Starttime else None
                        end_time_dt = datetime.strptime(schedule_row.Endtime.strftime('%Y-%m-%d %H:%M:%S'),
                                                        '%Y-%m-%d %H:%M:%S') if schedule_row.Endtime else None

                        activity_data_entry = {
                            "User_id": shift_person.User_id,
                            "Date": working_shift.Work_shift_date.strftime("%Y-%m-%d"),
                            "Event": schedule_row.Event,
                            "Agent_status": event_rec.Agent_status,
                            "StarttimePeriod": schedule_row.Starttime.strftime(
                                "%H:%M:%S") if schedule_row.Starttime else None,
                            "EndtimePeriod": schedule_row.Endtime.strftime(
                                "%H:%M:%S") if schedule_row.Endtime else None,
                            "Start": event_rec.Starttime.strftime("%H:%M:%S") if event_rec.Starttime else None,
                            "Stop": event_rec.Endtime.strftime("%H:%M:%S") if event_rec.Endtime else None,
                            "Ht": event_rec.Ht,
                            "Rt": event_rec.Rt,
                            "Cp": event_rec.Cp,
                            "StarttimePeriod_dt": start_time_dt,
                            "EndtimePeriod_dt": end_time_dt,
                            "WorkLevel": event_rec.Custom_worklevel_name
                        }
                        activity_data.append(activity_data_entry)

                        if event_rec.Agent_status == 'onCall':
                            next_schedule_row = ShiftPersonDates.find_next_shift(shift_person.Shift_schedules,
                                                                                 schedule_row)
                            if next_schedule_row and next_schedule_row.Event.lower() in (
                            'paus', 'rast', 'alla teknikfel / rast', 'alla teknikfel / paus'):
                                if event_rec.Endtime and next_schedule_row.Starttime and event_rec.Endtime > next_schedule_row.Starttime:
                                    time_extension = event_rec.Endtime - next_schedule_row.Starttime
                                    pause_adjustments.append({
                                        "shift_person": shift_person,
                                        "next_schedule_row": next_schedule_row,
                                        "new_start_time": event_rec.Endtime,
                                        "time_extension": time_extension
                                    })

                                    for data in activity_data:
                                        if (data["User_id"] == shift_person.User_id and data[
                                            "Stop"] == event_rec.Endtime.strftime("%H:%M:%S")
                                                and data["Agent_status"] == 'onCall'):
                                            data["EndtimePeriod"] = event_rec.Endtime.strftime("%H:%M:%S")
                                            break

        for adjustment in pause_adjustments:
            shift_person = adjustment["shift_person"]
            pause_row = adjustment["next_schedule_row"]
            new_start_time = adjustment["new_start_time"]
            time_extension = adjustment["time_extension"]
            pause_row.Starttime = new_start_time
            pause_row.Endtime += time_extension

            # Find the shift following the pause and adjust its start time
            next_shift = ShiftPersonDates.find_next_shift(shift_person.Shift_schedules, pause_row,
                                                          time_extension.total_seconds())
            if next_shift:
                next_shift.Starttime += time_extension

            for data in activity_data:
                if data["User_id"] == shift_person.User_id:
                    StarttimePeriod = datetime.strptime(data["StarttimePeriod"], "%H:%M:%S") if data[
                        "StarttimePeriod"] else None
                    EndtimePeriod = datetime.strptime(data["EndtimePeriod"], "%H:%M:%S") if data[
                        "EndtimePeriod"] else None

                    total_seconds = time_extension.total_seconds()
                    if StarttimePeriod:
                        extended_start_time = StarttimePeriod + timedelta(seconds=total_seconds)
                    if EndtimePeriod:
                        extended_end_time = EndtimePeriod + timedelta(seconds=total_seconds)

                    if extended_start_time.strftime("%H:%M:%S") == "10:30:04":
                        logging.info("Test")

                    if (extended_start_time and extended_end_time and
                            extended_start_time.strftime("%H:%M:%S") == pause_row.Starttime.strftime("%H:%M:%S") and
                            extended_end_time.strftime("%H:%M:%S") == pause_row.Endtime.strftime("%H:%M:%S")):
                        data["StarttimePerdblayeriod"] = pause_row.Starttime.strftime("%H:%M:%S")
                        data["EndtimePeriod"] = pause_row.Endtime.strftime("%H:%M:%S")
                    elif next_shift and extended_start_time and extended_start_time.strftime(
                            "%H:%M:%S") == next_shift.Starttime.strftime("%H:%M:%S"):
                        data["StarttimePeriod"] = next_shift.Starttime.strftime("%H:%M:%S")

        activity_data.sort(key=lambda x: (x['User_id'], x['StarttimePeriod_dt'], x['EndtimePeriod_dt']))

        return activity_data

    def _generate_excel_report(self, availability_data, activity_data):
        today_str = datetime.today().strftime('%Y-%m-%d')
        workbook = xlsxwriter.Workbook(os.path.join(self.output_path, f'Tillgänglihet_{today_str}.xlsx'))
        self._create_availability_sheet(workbook, availability_data)
        self._create_activity_sheet(workbook, activity_data)
        workbook.close()

        return f'reports/Tillgänglihet_{today_str}.xlsx'

    def _create_availability_sheet(self, workbook, availability_data):
        worksheet = workbook.add_worksheet('Tillgänglighet')
        headers = [
            "Signatur", "Datum", "Arbetstimmar (h)",
            "Telefontid (h)", "Samtalstid (h)", "Väntetid (h)", "Väntetid ingen match arbetsnivå (h)",
            "Blockeradtid (h)", "Total tillg.tid (h)", "Tillgänglighet (%)",
            "Samtal (Antal)", "AHT (s)", "Genomsnitts RT (s)", "Genomsnitts Ebh (s)"
        ]

        header_index = {header: index for index, header in enumerate(headers)}

        header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'bg_color': '#D3D3D3'
        })

        worksheet.write_row('A1', headers, header_format)

        row = 1
        for person in availability_data:
            worksheet.write(row, header_index["Signatur"], person["User ID"])
            worksheet.write(row, header_index["Datum"], person["Shift Date"])
            worksheet.write(row, header_index["Arbetstimmar (h)"], person["Arbetstimmar"])
            worksheet.write(row, header_index["Telefontid (h)"], person["Telefon Tid"])
            worksheet.write(row, header_index["Samtalstid (h)"], person["Samtalstid"])
            worksheet.write(row, header_index["Väntetid (h)"], person["Väntetid"])
            worksheet.write(row, header_index["Väntetid ingen match arbetsnivå (h)"],
                            person["VäntetidIngenMatchArbetsnivå"])
            worksheet.write(row, header_index["Blockeradtid (h)"], person["BlockeradTid"])
            worksheet.write(row, header_index["Total tillg.tid (h)"], person["Total tillg.tid"])
            worksheet.write(row, header_index["Tillgänglighet (%)"], person["Tillgänglighet"])
            worksheet.write(row, header_index["Samtal (Antal)"], person["Samtal"])
            worksheet.write(row, header_index["AHT (s)"], person["AHT"])
            worksheet.write(row, header_index["Genomsnitts RT (s)"], person["Genomsnitts RT"])
            worksheet.write(row, header_index["Genomsnitts Ebh (s)"], person["Genomsnitts Ebh"])

            row += 1

        worksheet.set_column('A:N', 40)

    def _create_activity_sheet(self, workbook, activity_data):
        worksheet = workbook.add_worksheet('Aktivitet')
        headers = ["Signatur", "Datum", "Event", "StarttimePeriod", "EndtimePeriod",
                   "Typ", "Cp", "Start", "Stop", "HT", "Arbetsnivå"]

        header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'bg_color': '#D3D3D3'
        })

        worksheet.write_row('A1', headers, header_format)

        # Justera kolumnbredder efter behov
        worksheet.set_column('A:A', 10)
        worksheet.set_column('B:B', 10)
        worksheet.set_column('C:D', 15)
        worksheet.set_column('E:E', 10)
        worksheet.set_column('F:F', 5)
        worksheet.set_column('G:H', 15)
        worksheet.set_column('I:I', 10)
        worksheet.set_column('J:J', 10)
        worksheet.set_column('K:K', 10)

        row = 1
        for record in activity_data:
            data = [
                record.get("User_id", ""),
                record.get("Date", "") if record.get("Date") else "",
                record.get("Event", "") if record.get("Event") else "",
                record.get("StarttimePeriod", "") if record.get("StarttimePeriod") else "",
                record.get("EndtimePeriod", "") if record.get("EndtimePeriod") else "",
                record.get("Agent_status", ""),
                record.get("Cp", ""),
                record.get("Start", "") if record.get("Start") else "",
                record.get("Stop", "") if record.get("Stop") else "",
                record.get("Ht", ""),
                record.get("WorkLevel", "")
            ]

            worksheet.write_row(row, 0, data)

            row += 1


class AvailabilityMonthReport(AvailabilityReport):
    def __init__(self, name):
        super().__init__(name)
        self.parameters = [{'name': 'period', 'type': 'select', 'data': self.generate_months(includeMonth=True)}]

    def process(self, **kwargs):
        params = kwargs
        Availability_summary = AvailabilitySummary()

        period = params['period']

        if '-' in period:  # Hela föregående månad (YYYYMMDD-YYYYMMDD)
            from_date, to_date = period.split('-')
            from_date_x = datetime.strptime(from_date, '%Y%m%d')
            last_date = datetime.strptime(to_date, '%Y%m%d')
        elif len(period) == 8:  # Enskild dag (YYYYMMDD)
            from_date_x = datetime.strptime(period, '%Y%m%d')
            last_date = from_date_x
        elif len(period) == 6:  # Hel månad (YYYYMM)
            year = int(period[:4])
            month = int(period[4:6])
            from_date_x = datetime(year, month, 1)
            last_date = (from_date_x + relativedelta(months=1) - timedelta(days=1))
        else:
            raise ValueError(f"Ogiltig periodformat: {period}")

        params['from_date'] = from_date_x.strftime('%Y-%m-%d')
        params['to_date'] = last_date.strftime('%Y-%m-%d')

        curr_date = from_date_x
        while curr_date <= last_date:
            Availability_summary.AddReportDate(curr_date)
            curr_date += timedelta(days=1)

        end_date_x = last_date + timedelta(days=1)
        params['start_date_time'] = from_date_x.strftime("%Y-%m-%d %H:%M:%S")
        params['end_date_time'] = end_date_x.strftime("%Y-%m-%d %H:%M:%S")

        try:
            try:
                SNAPS_conf = self.calculations[1]
                # "Calculations": "Name": "SNAPS","Class": "Availability"
                # Old do not delete in case we need this in the feature
                # data = SNAPS_conf.generate_schedule_data(**params)

                # New
                data = SNAPS_conf.generate_schedule_data_Filter_Away_Overlaps(**params)

                # data_filter_duplicated_rows = SNAPS_conf.generate_schedule_data_Filter_Away_Overlaps(**params)

                schedule_rows: list[Type[ScheduleRow]] = []
                availability_rows = len(data)
                logging.info("Antal poster från View: [Sal_Shiftview] %s st", str(availability_rows))
                last_user_id = None
                if availability_rows > 0:
                    for r in data:
                        try:
                            s_row = ScheduleRow()
                            s_row.xId = r[0]
                            s_row.DWgroup = r[1]
                            s_row.Firstname = r[2]
                            s_row.Lastname = r[3]
                            s_row.User_id = r[4]
                            s_row.Social_security_no = r[5]
                            s_row.Supervisor = r[6]
                            s_row.Orig_type = r[7]
                            s_row.Type = r[8]
                            s_row.Event = r[9]
                            s_row.Starttime = r[10]
                            s_row.Endtime = r[11]
                            s_row.Org = r[12]
                            s_row.Inserted = r[13]
                            s_row.Name = r[14]
                            s_row.Loneart = r[15]

                            if not Availability_summary.PersonExcist(s_row.User_id):
                                if len(Availability_summary.Shift_persons) > 0:
                                    # calculate availability for previous user
                                    Availability_summary.GetShiftPerson(last_user_id).CalcWorkShiftSchedule()

                                curr_person_dates = ShiftPersonDates(s_row.User_id)
                                Availability_summary.AddShiftPerson(curr_person_dates)
                                for report_d in Availability_summary.Report_dates:
                                    new_work_shift = WorkingShift(s_row.User_id, report_d)
                                    curr_person_dates.AddWorkingShift(new_work_shift)
                            else:
                                curr_person_dates = Availability_summary.GetShiftPerson(s_row.User_id)

                            last_user_id = s_row.User_id
                            curr_person_dates.AddScheduleRec(s_row)

                        except Exception as e:
                            logging.info(
                                "Schedule rec with xId: " + str(s_row.xId) + " could not be imported!")
                            raise Exception("Schedule rec xId: " + str(s_row.xId) + "could not be imported! Import "
                                                                                    "aborted", e.args)

                    Availability_summary.GetShiftPerson(last_user_id).CalcWorkShiftSchedule()
                elif availability_rows == 0:
                    # This will generate error
                    raise Exception(
                        "SQL phrase select get no rows from View ([Sal_ShiftviewII])!")
            except Exception as e:
                raise Exception(e)

            for shift_date in Availability_summary.Shift_persons:
                for work_shift in shift_date.Working_shifts:
                    if (len(work_shift.Shift_schedules) > 0):
                        logging.info("UserID: " + shift_date.User_id + " " + work_shift.Work_shift_date.strftime(
                            "%Y-%m-%d") + ", " + str(
                            len(work_shift.Shift_schedules)) + " schedule recs, start: " + work_shift.Starttime.strftime(
                            "%Y-%m-%d %H:%M:%S") + " end: " + work_shift.Endtime.strftime("%Y-%m-%d %H:%M:%S"))
                    else:
                        logging.info("UserID: " + shift_date.User_id + " " + work_shift.Work_shift_date.strftime(
                            "%Y-%m-%d") + ", " + str(len(work_shift.Shift_schedules)) + " schedule recs")
                    for sched_rec in work_shift.Shift_schedules:
                        logging.info(
                            "Schedule rec, T: " + sched_rec.Type + " E: " + sched_rec.Event + ", start: " + sched_rec.Starttime.strftime(
                                "%Y-%m-%d %H:%M:%S") + " end: " + sched_rec.Endtime.strftime("%Y-%m-%d %H:%M:%S"))

            CGINTERFACE_EXT_conf = self.calculations[0]
            # "Calculations": "Name": "CGINTERFACE_EXT","Class": "Availability"
            data = CGINTERFACE_EXT_conf.generate_data(**params)
            event_recs = len(data)
            alpha = 0
            for r in data:
                alpha += 1
                try:
                    e_row = EventRec()
                    e_row.User_id = r[0]
                    e_row.Starttime = r[1]
                    e_row.Endtime = r[2]
                    e_row.Agent_status = r[3]
                    e_row.Custom_worklevel_name = r[4]
                    e_row.Ht = r[5]
                    e_row.Rt = r[6]
                    e_row.Cp = r[7]
                    e_row.Datum = r[8]
                    shift_person = Availability_summary.GetShiftPerson(e_row.User_id)
                    if shift_person is not None:
                        shift_person.AddEventRec(e_row)

                except Exception as e:
                    logging.info(
                        "Event rec rec with User_id: " + s_row.User_id + " and Starttime: " + s_row.Starttime + " could not be imported!")
                    raise Exception(
                        "Event rec rec with User_id: " + s_row.User_id + " and Starttime: " + s_row.Starttime + " could not be imported! Import aborted",
                        e.args)

            logging.info("Imported %s recs from base table: [cg_hist_agent_status]",
                         str(Availability_summary.Imported_event_recs))

            logging.info("Start process %s event recs to %s Schedule rows...",
                         str(Availability_summary.Imported_event_recs),
                         str(Availability_summary.Calculated_schedule_recs))
            error_recs = 0
            exported_recs = 0

            for curr_person in Availability_summary.Shift_persons:
                if (curr_person.User_id == "HALU01"):
                    logging.info("Test")
                curr_person.create_event_records_from_schedules(curr_person)
                for curr_shift in curr_person.Working_shifts:
                    try:
                        logging.info("UserId: " + curr_person.User_id)
                        # Directly assign the result of safe_strptime, it's either a datetime or None
                        work_shift_date = WorkingShift.safe_strptime(curr_shift.Work_shift_date, "%Y-%m-%d")
                        if work_shift_date:
                            logging.info("Shift date: " + work_shift_date.strftime("%Y-%m-%d"))
                        else:
                            logging.info("Shift date: Ogiltigt datum")

                        logging.info("Work time in sec: " + str(curr_shift.Schedule_work_time) + "!")

                        for curr_schedule in curr_shift.Calc_schedules:
                            # Same pattern for starttime and endtime
                            starttime = WorkingShift.safe_strptime(curr_schedule.Starttime, "%Y-%m-%d %H:%M:%S")
                            endtime = WorkingShift.safe_strptime(curr_schedule.Endtime, "%Y-%m-%d %H:%M:%S")

                            if starttime and endtime:
                                logging.info(
                                    f"Orig type: {curr_schedule.Orig_type} ({curr_schedule.Event}), Work time: {starttime.strftime('%H:%M:%S')} - {endtime.strftime('%H:%M:%S')}")
                            else:
                                logging.info(
                                    f"Orig type: {curr_schedule.Orig_type} ({curr_schedule.Event}), Work time: Ogiltiga datum")

                        curr_shift.SummarizeEventRecs()
                    except Exception as e:
                        logging.critical(e)

            logging.info("loopat: varv")
            for curr_person in Availability_summary.Shift_persons:
                for curr_shift in curr_person.Working_shifts:
                    logging.info("UserId: " + curr_person.User_id)

                    work_shift_date = WorkingShift.safe_strptime(curr_shift.Work_shift_date, "%Y-%m-%d")

                    if work_shift_date:
                        logging.info("Shift date: " + work_shift_date.strftime("%Y-%m-%d"))
                    else:
                        logging.info("Shift date: Ogiltigt datum")

                    logging.info("Work time in sec: " + str(curr_shift.Schedule_work_time) + "!")
                    logging.info("Phone calls: " + str(curr_shift.Phone_calls) + ", Availability: " + str(
                        curr_shift.Availability_time) + ", outside onCall time: " + str(
                        curr_shift.Call_time_outside_planned))

                    for key, value in curr_shift.Work_time.items():
                        logging.info("Event type: " + key + " ht = " + str(value['ht']) + ", rt = " + str(
                            value['rt']) + " in sec")

            all_availability_data = []
            start_date = datetime.strptime(params['start_date_time'], '%Y-%m-%d %H:%M:%S')
            end_date = datetime.strptime(params['end_date_time'], '%Y-%m-%d %H:%M:%S')
            current_date = start_date
            while current_date < end_date:
                specific_date = current_date.date()
                availability_data = self.aggregate_data_month(Availability_summary.Shift_persons, specific_date)
                all_availability_data.extend(availability_data)
                current_date += timedelta(days=1)

            report_path = self._generate_excel_report(availability_data)
        except Exception as e:
            logging.critical("An error occurred: %s", str(e), exc_info=True)
            # logging.critical("Creating Sergel export file: " + full_file_name + " failed", exc_info=True)
            report_path = None

        return report_path

    def aggregate_data_month(self, agents, specific_date):
        aggregated_data = []

        for shift_person in agents:
            filtered_workingshifts = [shift for shift in shift_person.Working_shifts
                                      if shift.Work_shift_date == datetime.combine(specific_date, time(0, 0))]

            if (len(filtered_workingshifts) == 0 or any(
                shift.Starttime is None for shift in filtered_workingshifts)): continue

            for working_shift in filtered_workingshifts:
                total_active_work_hours, schedule_work = shift_person.calculate_active_time_with_breaks_and_overlap(
                    shift_person)
                total_active_work_hours = float(total_active_work_hours.replace(',', '.'))

                if (schedule_work == '0,00'):
                    continue

                shift_date_str = working_shift.Work_shift_date.strftime("%Y-%m-%d")
                waitTime = shift_person.calculate_time_status(working_shift.Event_recs, 'ready')
                waitTimeNoMatchWorkLevel = shift_person.calculate_time_status(working_shift.Event_recs, 'ready', True)
                callTime = shift_person.calculate_time_status(working_shift.Event_recs, 'onCall')
                blockedTime = shift_person.calculate_time_status(working_shift.Event_recs, 'paused')
                aht_seconds = shift_person.calculate_time_status_AHT(working_shift.Event_recs)
                total_tillgtid = (callTime + waitTime)
                availability = (total_tillgtid / total_active_work_hours) * 100 if total_active_work_hours > 0 else 0
                numberCalls = len([event for event in working_shift.Event_recs if event.Agent_status == 'onCall'])

                average_rt_hours = sum(event.Rt for event in working_shift.Event_recs if
                                       event.Agent_status == 'onCall') / numberCalls if numberCalls > 0 else 0
                average_rt = average_rt_hours

                average_ebh_hours = sum(event.Ht for event in working_shift.Event_recs if
                                        event.Agent_status == 'wrapup') / numberCalls if numberCalls > 0 else 0
                average_ebh = average_ebh_hours

                shift_data = {
                    "User ID": shift_person.User_id,
                    "Shift Date": shift_date_str,
                    "Arbetstimmar": str((working_shift.Schedule_work_time / 3600)).replace('.', ',') if '.' in str(
                        schedule_work) else str(schedule_work),
                    "Telefon Tid": shift_person.format_number_with_comma(total_active_work_hours),
                    "Samtalstid": shift_person.format_number_with_comma(callTime),
                    "Väntetid": shift_person.format_number_with_comma(waitTime),
                    "VäntetidIngenMatchArbetsnivå": shift_person.format_number_with_comma(waitTimeNoMatchWorkLevel),
                    "BlockeradTid": shift_person.format_number_with_comma(blockedTime),
                    "Total tillg.tid": shift_person.format_number_with_comma(total_tillgtid),
                    "Tillgänglighet": shift_person.format_number_with_comma(availability) + ' %',
                    "Samtal": numberCalls,
                    "AHT": shift_person.format_number_with_comma(aht_seconds),
                    "Genomsnitts RT": shift_person.format_number_with_comma(average_rt),
                    "Genomsnitts Ebh": shift_person.format_number_with_comma(average_ebh)
                }

                aggregated_data.append(shift_data)

        sorted_data = sorted(aggregated_data,
                             key=lambda x: float(x["Tillgänglighet"].replace(',', '.').replace('%', '')), reverse=True)
        return sorted_data

    def _generate_excel_report(self, availability_data, report_date):
        if not isinstance(report_date, datetime):
            logging.error(f"Invalid report_date: {report_date}")
            report_date = datetime.now()

        filename = f'Tillgänglighet_Månad{report_date.strftime("%Y-%m")}.xlsx'
        full_path = os.path.join(self.output_path, filename)

        logging.info(f"Generating report: {full_path}")

        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        workbook = xlsxwriter.Workbook(full_path)

        agent_names = list({person["User ID"] for person in availability_data})
        for agent in agent_names:
            agent_data = [entry for entry in availability_data if entry["User ID"] == agent]
            self._create_agent_sheet(workbook, agent_data, agent)

        workbook.close()

        if not os.path.exists(full_path):
            logging.error(f"Failed to create the report file: {full_path}")
            raise FileNotFoundError(f"Failed to create the report file: {full_path}")

        logging.info(f"Report generated successfully: {full_path}")
        return full_path

    def _create_agent_sheet(self, workbook, agent_data, agent_name):
        worksheet = workbook.add_worksheet(agent_name)
        headers = [
            "Signatur", "Datum", "Arbetstimmar (h)",
            "Telefontid (h)", "Samtalstid (h)", "Väntetid (h)",
            "Väntetid ingen match arbetsnivå (h)", "Blockeradtid (h)",
            "Total tillg.tid (h)", "Tillgänglighet (%)",
            "Samtal (Antal)", "AHT (s)", "Genomsnitts RT (s)",
            "Genomsnitts Ebh (s)"
        ]

        header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'bg_color': '#D3D3D3'
        })

        worksheet.write_row('A1', headers, header_format)

        row = 1
        # Loopa över alla dagar för denna agent och skriv data på varje rad
        for person in agent_data:
            worksheet.write(row, 0, person["User ID"])
            worksheet.write(row, 1, person["Shift Date"])  # Dagen
            worksheet.write(row, 2, person["Arbetstimmar"])
            worksheet.write(row, 3, person["Telefon Tid"])
            worksheet.write(row, 4, person["Samtalstid"])
            worksheet.write(row, 5, person["Väntetid"])
            worksheet.write(row, 6, person["VäntetidIngenMatchArbetsnivå"])
            worksheet.write(row, 7, person["BlockeradTid"])
            worksheet.write(row, 8, person["Total tillg.tid"])
            worksheet.write(row, 9, person["Tillgänglighet"])
            worksheet.write(row, 10, person["Samtal"])
            worksheet.write(row, 11, person["AHT"])
            worksheet.write(row, 12, person["Genomsnitts RT"])
            worksheet.write(row, 13, person["Genomsnitts Ebh"])

            row += 1

        worksheet.set_column('A:N', 20)


class SergelStatisticsReport(ReportLayer):
    def __init__(self, name):
        super().__init__(name)
        self.output_path = None
        self.promis_data = None
        self.output_path = None
        self.output_file = None
        self.parameters = [{'name': 'aggregated', 'type': 'checkbox', 'data': True}]

    def setup(self, calculations, config):
        super().setup(calculations, config)
        self.output_path = config['OutputPath']
        self.output_file = self.output_path + "/" + config['OutputFile']

    def process(self, **kwargs):
        params = kwargs

        sergel_exp_conf = self.calculations[0]
        # "Calculations": "Name": "Dynava_SE","Class": "AceDebitingSergel"
        data = sergel_exp_conf.generate_sergel_export(**params)

        agg = False
        if 'aggregated' in params:
            agg = params['aggregated']

        header = ""
        if len(data) > 0:

            t = "1"
            h = ""
            t = ""

            if agg:
                h = "Date\tSelectedRecs\t"
                h += "ImportedRecs\tExportedRecs\tErrorRecs\tAnoIsNull"
                h += "\r"
                dateDict = {}
                for r in data:
                    dt = r[1].date()
                    if dt in dateDict:
                        rr = dateDict[dt]
                        rr['SelectedRecs'] += r[5]
                        rr['ImportedRecs'] += r[6]
                        rr['ExportedRecs'] += r[7]
                        rr['ErrorRecs'] += r[8]
                        rr['AnoIsNull'] += r[9]
                    else:
                        rr = {}
                        rr['Date'] = dt
                        rr['SelectedRecs'] = r[5]
                        rr['ImportedRecs'] = r[6]
                        rr['ExportedRecs'] = r[7]
                        rr['ErrorRecs'] = r[8]
                        rr['AnoIsNull'] = r[9]
                        dateDict[dt] = rr

                data = sorted(dateDict.items())

                t = ""
                for k, v in data:
                    s = ""
                    s += v['Date'].strftime('%Y-%m-%d') + "\t"
                    s += str(v['SelectedRecs']) + "\t"
                    s += str(v['ImportedRecs']) + "\t"
                    s += str(v['ExportedRecs']) + "\t"
                    s += str(v['ErrorRecs']) + "\t"
                    s += str(v['AnoIsNull'])
                    t += s + "\r"

            else:
                h = "ID\tCreated\tLastFileSeqNr\tLastRecSeqNr\tLastRowID\tSelectedRecs\t"
                h += "ImportedRecs\tExportedRecs\tErrorRecs\tAnoIsNull\tAddedSettleNo"
                h += "\r"

                t = ""
                for r in data:
                    s = ""
                    for i in range(len(r)):
                        if s != "":
                            s += "\t"
                        s += str(r[i])
                    t += s + "\r"

            f = open(self.output_file, "w")
            f.write(h)
            f.write(t)
            f.close()
        return self.output_file
