#!/bin/bash

# input parameter to script for date in format YYYYMMDD

cd ..

source /Users/robertl/dev/pythontest/aggregated/venv/bin/activate

python aggregated/main.py -c conf/lqtec_aggregated.json -d $1

deactivate

cd bin
