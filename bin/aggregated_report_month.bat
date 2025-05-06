cd..

call .\venv\Scripts\activate.bat

REM Provide month in the form YYYYMM

python aggregated\main.py -c conf/dynava_aggregated.json -m %1

deactivate

cd bin
