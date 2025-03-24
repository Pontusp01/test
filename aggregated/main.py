import os
import argparse
import json
import logging
import aggregated_core

if __name__ == '__main__':
    print("Current working directory:", os.getcwd())
    
    parser = argparse.ArgumentParser()
    parser.add_argument('-c', "--Config", help="Path to config file")
    parser.add_argument('-d', "--Date", default=None, help="Date showing which database to be used for extraction")
    args = parser.parse_args()
    
    if args.Config:
        print("Parsing config file: ", args.Config, '...')
        f = open(args.Config)
        json = json.load(f)

        if args.Date:
            json['Date'] = args.Date

        app = aggregated_core.AggregatedApplication(json)
        app.setup()

        logging.info('Running application...')
        app.run()
        logging.info("Application shutting down...")
        app.close()
        logging.info("Finished.")
