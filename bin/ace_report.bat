cd ..

call .\venv\Scripts\activate.bat

python dynavapy\main.py -c conf/dynava_prod_config.json -r "AceDeb"

deactivate

cd bin
