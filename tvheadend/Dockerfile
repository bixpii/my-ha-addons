FROM lscr.io/linuxserver/tvheadend:latest

ENV PUID=0 \
    PGID=0

COPY run.sh /ha-run.sh
RUN chmod a+x /ha-run.sh

ENTRYPOINT ["/ha-run.sh"]
