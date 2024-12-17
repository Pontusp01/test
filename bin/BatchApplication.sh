#!/bin/bash

cd ..

source venv/bin/activate

python dynavapy/main.py -c conf/testconfig.json -r "AceDeb"

deactivate

cd bin

