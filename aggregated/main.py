import os
import argparse
import json
import logging
import aggregated_core
from datetime import datetime
from dateutil.relativedelta import relativedelta
from datetime import timedelta
import copy

if __name__ == '__main__':
    print("Current working directory:", os.getcwd())
    
    parser = argparse.ArgumentParser()
    parser.add_argument('-c', "--Config", help="Path to config file")
    parser.add_argument('-d', "--Date", default=None, help="Date showing which database to be used for extraction, given in YYYYMMDD")
    parser.add_argument('-m', "--Month", default=None, help="Specifying a month period to execute, given in YYYYMM")
    parser.add_argument('-l', "--LogFile", default=None, help="Specify log file location")
    parser.add_argument('-ld', "--DebugLevel", default=None, help="Set debug level")
    args = parser.parse_args()
    
    if args.Config:
        print("Parsing config file: ", args.Config, '...')
        f = open(args.Config)
        json = json.load(f)

        dbg_level = logging.INFO;

        if args.DebugLevel:
            dbg_level = getattr(logging, args.DebugLevel.upper(), None)
            if not isinstance(dbg_level, int):
                raise ValueError('Invalid log level defined!')

        if args.LogFile:
            f_name = args.LogFile

            log_format = '%(asctime)s %(levelname)s in %(filename)s:%(lineno)d: %(message)s'
            logging.basicConfig(filename=f_name, format=log_format, level=dbg_level, encoding='utf-8')

        if args.Month:
            start_date = datetime.strptime(args.Month + "01", "%Y%m%d")
            end_date = start_date + relativedelta(months=1)
            end_date = end_date - relativedelta(days=1)
            s = "Using month interval: " + start_date.strftime('%Y%m%d') + " - " + end_date.strftime("%Y%m%d")
            logging.info(s)

            d = start_date
            while d <= end_date:
                js = copy.deepcopy(json)
                js['Date'] = d.strftime('%Y%m%d')

                print('Executing using date: ' + js['Date'])

                try:
                    app = aggregated_core.AggregatedApplication(js)
                    app.setup()

                    logging.info('Running application...')
                    app.run()
                    logging.info("Application shutting down...")
                    app.close()
                except:
                    logging.warning("Could not find database for date: " + js['Date'])

                d = d + relativedelta(days=1)

            logging.info("Finished.")


        else:
            if args.Date:
                if args.Date == 'today':
                    json['Date'] = datetime.today().strftime('%Y%m%d')
                elif args.Date == 'yesterday':
                    yesterday = datetime.today() - timedelta(days = 1)
                    json['Date'] = yesterday.strftime('%Y%m%d')
                else:
                    json['Date'] = args.Date

                print('Executing using date: ' + json['Date'])


            app = aggregated_core.AggregatedApplication(json)
            app.setup()

            logging.info('Running application...')
            app.run()
            logging.info("Application shutting down...")
            app.close()
            logging.info("Finished.")


    else:
        print('No config file specified, exiting.')
