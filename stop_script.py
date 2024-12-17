import subprocess
import time
import os
from datetime import datetime

def log_message(message, file):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(file, "a") as f:
        f.write(f"{timestamp} - {message}\n")

LOGFILE = r"C:\Dev\ArchiveXLS\ArchiveXls\stop_script.log"

log_message("Starting stop script...", LOGFILE)
log_message(f"Running as user: {os.getenv('USERNAME')}", LOGFILE)

os.chdir(r"C:\Dev\ArchiveXLS\ArchiveXls")
log_message(f"Changed directory to: {os.getcwd()}", LOGFILE)

def stop_python_script():
    try:
        output = subprocess.check_output(["tasklist", "/FI", "IMAGENAME eq pythonw.exe", "/FI", "WINDOWTITLE eq C:\Dev\ArchiveXLS\ArchiveXls\dynavapy\main.py"], universal_newlines=True)
        if "pythonw.exe" in output:
            log_message("Stopping existing Python script...", LOGFILE)
            subprocess.call(["taskkill", "/F", "/FI", "IMAGENAME eq pythonw.exe", "/FI", "WINDOWTITLE eq C:\Dev\ArchiveXLS\ArchiveXls\dynavapy\main.py"])
            time.sleep(5)  # Vänta på att processen ska avslutas
            log_message("Existing Python script stopped.", LOGFILE)
        else:
            log_message("No existing Python script found to stop.", LOGFILE)
    except subprocess.CalledProcessError:
        log_message("Error checking for existing Python script.", LOGFILE)

if __name__ == "__main__":
    stop_python_script()
    log_message("Stop script completed.", LOGFILE)