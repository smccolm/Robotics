FROM debian:trixie-slim
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends kicad ngspice g++ make && apt-get clean
WORKDIR /work
