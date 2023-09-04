import argparse
import json
import core

if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.add_argument('-c', "--Config", help="Path to config file")
    args = parser.parse_args()

    if args.Config:
        print("Parsing config file: ", args.Config, '...')
        f = open(args.Config)
        json = json.load(f)

        print("Setting up Application: " + json['Application']['Class'])
        app_class = getattr(core, json['Application']['Class'])
        app = app_class()
        app.setup(json)

        print('Running application...')
        app.run()
        print("Application shutting down...")
        app.close()
        print("Finished.")


