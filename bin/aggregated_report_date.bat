cd..

call .\venv\Scripts\activate.bat

REM Provide date in the form YYYYMMDD

python aggregated\main.py -c conf/dynava_aggregated.json -d %1

deactivate

cd bin
