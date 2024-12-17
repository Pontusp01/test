import os
import subprocess
from datetime import datetime

# Define log files
LOGFILE = r"C:\Dev\ArchiveXLS\ArchiveXls\service_script.log"
PYTHON_OUTPUT_LOG = r"C:\Dev\ArchiveXLS\ArchiveXls\python_output.log"
PYTHON_ERROR_LOG = r"C:\Dev\ArchiveXLS\ArchiveXls\python_error.log"

def log_message(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOGFILE, "a") as f:
        f.write(f"{timestamp} - {message}\n")
    print(f"{timestamp} - {message}")

def run_bat_file(bat_file_path):
    if not os.path.isfile(bat_file_path):
        log_message(f"BAT file not found: {bat_file_path}")
        return

    log_message(f"Running BAT file: {bat_file_path}")
    try:
        # Kör bat-filen direkt med subprocess.call
        result = subprocess.call([bat_file_path], shell=True)
        
        if result == 0:
            log_message(f"Successfully ran the bat file: {bat_file_path}")
        else:
            log_message(f"BAT file finished with errors, exit code: {result}")
            
    except Exception as e:
        log_message(f"Failed to run the bat file: {e}")

def start_python_script(script_path, config_path):
    log_message("Starting Python script in background...")
    try:
        subprocess.Popen(["pythonw", script_path, "-c", config_path],
                         stdout=open(PYTHON_OUTPUT_LOG, "a"),
                         stderr=open(PYTHON_ERROR_LOG, "a"),
                         creationflags=subprocess.CREATE_NO_WINDOW)
        log_message(f"Python script started successfully.")
    except Exception as e:
        log_message(f"Error starting Python script: {str(e)}")

if __name__ == "__main__":
    log_message("Starting service script...")
    log_message(f"Running as user: {os.getenv('USERNAME')}")
    
    os.chdir(r"C:\Dev\ArchiveXLS\ArchiveXls")
    log_message(f"Changed directory to: {os.getcwd()}")
    
    # Run the BAT file
    bat_file_path = r"C:\Dev\ArchiveXLS\ArchiveXls\disabel_run.bat"
    run_bat_file(bat_file_path)
    
    # Start the Python script again
    script_path = r"C:\Dev\ArchiveXLS\ArchiveXls\dynavapy\main.py"
    config_path = r"C:\Dev\ArchiveXLS\ArchiveXls\conf\testconfig.json"
    start_python_script(script_path, config_path)
    
    log_message("Service script completed.")
