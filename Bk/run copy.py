
import subprocess
import time
import os
import sys
from datetime import datetime
def log_message(message, file):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(file, "a") as f:
        f.write(f"{timestamp} - {message}\n")
# Definiera loggfiler
LOGFILE = r"C:\Dev\ArchiveXLS\ArchiveXls\run_debug.log"
PYTHON_OUTPUT_LOG = r"C:\Dev\ArchiveXLS\ArchiveXls\python_output.log"
PYTHON_ERROR_LOG = r"C:\Dev\ArchiveXLS\ArchiveXls\python_error.log"
# Starta loggning
log_message("Starting script...", LOGFILE)
log_message(f"Running as user: {os.getenv('USERNAME')}", LOGFILE)
# Sätt miljövariabler
os.environ["PYTHONPATH"] = r"C:\Dev\ArchiveXLS\ArchiveXls"
log_message("Environment variables set", LOGFILE)
# Ändra mapp
os.chdir(r"C:\Dev\ArchiveXLS\ArchiveXls")
log_message(f"Changed directory to: {os.getcwd()}", LOGFILE)
# Kontrollera om Python-skriptet redan körs
try:
    output = subprocess.check_output(["tasklist", "/FI", "IMAGENAME eq pythonw.exe", "/FI", "WINDOWTITLE eq C:\Dev\ArchiveXLS\ArchiveXls\dynavapy\main.py"], universal_newlines=True)
    if "pythonw.exe" in output:
        log_message("Python script is already running.", LOGFILE)
    else:
        raise subprocess.CalledProcessError(0, "tasklist")
except subprocess.CalledProcessError:
    # Starta Python-skriptet i bakgrunden
    log_message("Starting Python script in background...", LOGFILE)
    try:
        subprocess.Popen(["pythonw", r"C:\Dev\ArchiveXLS\ArchiveXls\dynavapy\main.py", "-c", r"C:\Dev\ArchiveXLS\ArchiveXls\conf\testconfig.json"],
                         stdout=open(PYTHON_OUTPUT_LOG, "a"),
                         stderr=open(PYTHON_ERROR_LOG, "a"),
                         creationflags=subprocess.CREATE_NO_WINDOW)

        # Vänta en stund för att låta processen starta
        time.sleep(5)

        # Verifiera om processen startade framgångsrikt
        output = subprocess.check_output(["tasklist", "/FI", "IMAGENAME eq pythonw.exe", "/FI", "WINDOWTITLE eq C:\Dev\ArchiveXLS\ArchiveXls\dynavapy\main.py"], universal_newlines=True)
        if "pythonw.exe" in output:
            log_message("Python script started successfully in background.", LOGFILE)
        else:
            log_message("Failed to start Python script. Check Python error log for details.", LOGFILE)
    except Exception as e:
        log_message(f"Error starting Python script: {str(e)}", LOGFILE)
log_message("Batch script entering continuous loop", LOGFILE)
# Håll skriptet igång
while True:
    time.sleep(300)  # Vänta 5 minuter
    log_message(f"Still running at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", LOGFILE)
