FROM golang:1.26-alpine AS builder
RUN apk add --no-cache git
WORKDIR /src
RUN git clone --depth 1 https://github.com/chiraitori/phatnguoicheck-go.git . \
    && CGO_ENABLED=0 go build -ldflags="-s -w" -o /phatnguoicheck .

FROM alpine:3.21
RUN apk add --no-cache tesseract-ocr ca-certificates tzdata jq \
    && update-ca-certificates
WORKDIR /app
COPY --from=builder /phatnguoicheck /app/phatnguoicheck
COPY run.sh /ha-run.sh
RUN chmod a+x /ha-run.sh

ENTRYPOINT ["/ha-run.sh"]
