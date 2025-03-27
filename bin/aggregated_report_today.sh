#!/bin/bash

cd ..

source /Users/robertl/dev/pythontest/aggregated/venv/bin/activate

python aggregated/main.py -c conf/lqtec_aggregated.json -d today 

deactivate

cd bin
