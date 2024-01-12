import argparse
import json
import core
import logging



if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.add_argument('-c', "--Config", help="Path to config file")
    parser.add_argument('-r', "--Report", default=None, help="Report to process")
    parser.add_argument('-p', "--Period", default=None, help="Period")
    parser.add_argument('-a', "--Application", default=None, help="Application class")
    parser.add_argument('-e', "--Environment", default="prod", help="System running in test or prod")
    args = parser.parse_args()

    if args.Config:
        print("Parsing config file: ", args.Config, '...')
        f = open(args.Config)
        json = json.load(f)

        if args.Report:
            json['Application']['Report'] = args.Report.split(",")

        if args.Period:
            json['Application']['Period'] = args.Period

        if args.Application:
            json['Application']['Class'] = args.Application

        if args.Environment:
            json['Application']['Environment'] = args.Environment

        app_class = getattr(core, json['Application']['Class'])
        app = app_class()
        app.setup(json)

        logging.info('Running application...')
        app.run()
        logging.info("Application shutting down...")
        app.close()
        logging.info("Finished.")


