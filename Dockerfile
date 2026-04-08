FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
      python3 \
      python3-pip \
      python3-venv \
      libreoffice \
      xvfb \
      xdotool \
      scrot \
      imagemagick \
      x11-utils \
      procps \
      ca-certificates && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /opt/mode2

COPY requirements.txt /opt/mode2/requirements.txt
RUN python3 -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir -r /opt/mode2/requirements.txt
ENV PATH="/opt/venv/bin:${PATH}"

COPY mode2/container_tool_runner.py /opt/mode2/container_tool_runner.py
COPY mode2/mode1_entrypoint.sh /opt/mode2/mode1_entrypoint.sh
RUN chmod +x /opt/mode2/mode1_entrypoint.sh

RUN mkdir -p /task

CMD ["/opt/mode2/mode1_entrypoint.sh"]
