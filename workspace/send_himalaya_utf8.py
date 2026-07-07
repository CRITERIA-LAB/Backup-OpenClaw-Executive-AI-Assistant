#!/usr/bin/env python3
import argparse
import subprocess
import sys
from email.message import EmailMessage
from email.headerregistry import Address
from email.utils import formatdate, make_msgid

parser = argparse.ArgumentParser()
parser.add_argument("--account", required=True)
parser.add_argument("--from-email", required=True)
parser.add_argument("--from-name", default="")
parser.add_argument("--to", required=True)
parser.add_argument("--subject", required=True)
parser.add_argument("--body-file", required=True)
parser.add_argument("--domain", default="hielooriental.com")
args = parser.parse_args()

with open(args.body_file, "r", encoding="utf-8") as f:
    body = f.read()

msg = EmailMessage()

if args.from_name:
    msg["From"] = Address(args.from_name, addr_spec=args.from_email)
else:
    msg["From"] = args.from_email

msg["To"] = args.to
msg["Subject"] = args.subject
msg["Date"] = formatdate(localtime=True)
msg["Message-ID"] = make_msgid(domain=args.domain)
msg.set_content(body, subtype="plain", charset="utf-8")

raw = bytes(msg)

proc = subprocess.run(
    ["himalaya", "message", "send", "-a", args.account],
    input=raw,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
)

sys.stdout.write(proc.stdout.decode("utf-8", errors="replace"))
sys.stderr.write(proc.stderr.decode("utf-8", errors="replace"))
sys.exit(proc.returncode)
