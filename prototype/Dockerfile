FROM node:22-slim
RUN apt-get update && apt-get install -y --no-install-recommends strace python3
COPY traproom.py /opt/traproom.py
RUN useradd -m dev
USER dev
