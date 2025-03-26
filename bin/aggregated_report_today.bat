cd..

call .\venv\Scripts\activate.bat

python aggregated\main.py -c conf/dynava_aggregated.json -d today 

deactivate

cd bin
