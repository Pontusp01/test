import argparse
import json
import core

if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.add_argument('-c', "--Config", help="Path to config file")
    parser.add_argument('-r', "--Report", default=None, help="Report to process")
    parser.add_argument('-p', "--Period", default=None, help="Period")
    args = parser.parse_args()

    if args.Config:
        print("Parsing config file: ", args.Config, '...')
        f = open(args.Config)
        json = json.load(f)

        if args.Report:
            json['Application']['Report'] = args.Report.split(",")

        if args.Period:
            json['Application']['Period'] = args.Period

        print("Setting up Application: " + json['Application']['Class'])
        app_class = getattr(core, json['Application']['Class'])
        app = app_class()
        app.setup(json)

        print()
        print('Running application...')
        app.run()
        print()
        print("Application shutting down...")
        app.close()
        print("Finished.")


