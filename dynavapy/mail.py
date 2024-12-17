import argparse
import json
import smtplib
from email.mime.text import MIMEText


def send_mail(config, body):

    print("Preparing to mail...")

    server = config['server']
    subject = config['subject']
    sender = config['username']
    recipients = config['recipients'].split(",")
    password = config['password']
    port = config['port']

    msg = MIMEText(body)
    msg['Subject'] = subject
    msg['From'] = sender
    msg['To'] = ", ".join(recipients)
    with smtplib.SMTP_SSL(server, port) as smtp_server:
        smtp_server.login(sender, password)
        smtp_server.sendmail(sender, recipients, msg.as_string())

    print("Mail sent!")


def parse_log_file(f):
    txt = ""

    fp = open(f, 'r')
    lines = fp.readlines()

    for line in lines:
        if line.find('[Report]') != -1:
            txt += line

    return txt


if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.add_argument('-c', "--Config", help="Path to config file")
    parser.add_argument('-username', "--Username")
    parser.add_argument('-password', '--Password')
    parser.add_argument('-recipients', "--Recipients")
    args = parser.parse_args()

    if args.Config:
        print("Parsing config file: ", args.Config, '...')
        f = open(args.Config)
        json = json.load(f)

        mail_config = json['Application']['DailyMail']
        if args.Username:
            mail_config['username'] = args.Username
        if args.Password:
            mail_config['password'] = args.Password
        if args.Recipients:
            mail_config['recipients'] = args.Recipients

        log_file = json['Application']['Logfile']

        t = parse_log_file(log_file)
        print("Body: \r")
        print(t)

        send_mail(mail_config, t)

