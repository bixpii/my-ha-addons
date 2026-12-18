FROM python:3.12-alpine
RUN apk add --no-cache jq
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY db.py dns_server.py web_app.py server.py ./
COPY run.sh /ha-run.sh
RUN chmod a+x /ha-run.sh
ENTRYPOINT ["/ha-run.sh"]
